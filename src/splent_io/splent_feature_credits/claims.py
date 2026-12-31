"""What one thing is worth, said by whoever may edit it."""

from decimal import ROUND_HALF_UP, Decimal

from flask import current_app
from flask_babel import gettext as _
from splent_framework.db import db
from splent_framework.periods import current_period
from splent_framework.targets import changing, target_of

from splent_io.splent_feature_credits.access import setting_list
from splent_io.splent_feature_credits.amounts import CreditRefused, read_amount, shown
from splent_io.splent_feature_credits.limits import keep_limits
from splent_io.splent_feature_credits.models import OFFER, Credit
from splent_io.splent_feature_credits.repositories import (
    CreditRepository,
)


def credit_of(item) -> Credit | None:
    return CreditRepository().of(item)


def worth_of(target):
    """What it is worth: what somebody said, or what its owner reckons."""
    credit = credit_of(target.item)
    if credit:
        return credit.amount
    reckon = target.terms(OFFER).get("worth")
    if reckon is None:
        return None
    return reckon(target.item.period_id).get(target.id)


def credit_fact(item) -> str | None:
    target = target_of(item)
    amount = worth_of(target) if target.offers(OFFER) else None
    return shown(amount) if amount else None


def claim(key: str, id: int, user, text, once: str | None = None) -> None:
    amount = read_amount(text)
    with changing(key, id) as target:
        if (
            target is None
            or not target.offers(OFFER)
            or not target.allows("edit", user)
        ):
            db.session.rollback()
            raise CreditRefused(_("It can no longer be changed."))
        credit = credit_of(target.item)
        if credit is None:
            credit = Credit(period_id=current_period()).point_at(target.item)
            db.session.add(credit)
        credit.amount = amount
        credit.once = " ".join((once or "").split())[:64] or None
        keep_limits(credit.period_id)
        db.session.commit()


def take_minutes(made, values: dict, user) -> None:
    """What something is worth when it starts from measured time, if it counts
    in hours. Its author may still change it."""
    minutes = values.get("minutes")
    target = target_of(made)
    if not (minutes and target.offers(OFFER)):
        return
    if not current_app.config["CREDITS_FROM_MINUTES"]:
        return
    amount = (Decimal(minutes) / 60).quantize(Decimal("0.01"), ROUND_HALF_UP)
    most = Decimal(str(current_app.config["CREDITS_MAX"]))
    credit = Credit(period_id=current_period(), amount=min(amount, most))
    db.session.add(credit.point_at(made))
    keep_limits(credit.period_id)


def missing_amount(item) -> str | None:
    """For whoever sends it, when the product asks for it."""
    target = target_of(item)
    if target.key not in setting_list("CREDITS_REQUIRED"):
        return None
    return None if worth_of(target) else _("Say how much it is worth.")
