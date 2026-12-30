"""What one thing is worth, said by whoever may edit it."""

from flask_babel import gettext as _
from splent_framework.db import db
from splent_framework.periods import current_period
from splent_framework.targets import changing, target_of

from splent_io.splent_feature_credits.access import setting_list
from splent_io.splent_feature_credits.amounts import CreditRefused, read_amount
from splent_io.splent_feature_credits.models import Credit

OFFER = "credits"


def credit_of(item) -> Credit | None:
    return Credit.query.filter(Credit.about(item)).first()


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
        db.session.commit()


def missing_amount(item) -> str | None:
    """For whoever sends it, when the product asks for it."""
    if target_of(item).key not in setting_list("CREDITS_REQUIRED"):
        return None
    credit = credit_of(item)
    return None if credit and credit.amount else _("Say how much it is worth.")
