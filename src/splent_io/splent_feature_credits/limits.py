"""The most that counts of each kind.

A period starts with those of the product, CREDITS_LIMITS, and has its own
from the first thing that is worth something in it: another number in the
product does not change what somebody already has. Whoever administers it
changes the ones of the current period.
"""

from decimal import Decimal

from flask_babel import gettext as _
from sqlalchemy.exc import IntegrityError
from splent_framework.audit import record_event
from splent_framework.db import db
from splent_framework.periods import current_period

from splent_io.splent_feature_credits.amounts import CreditRefused, read_amount
from splent_io.splent_feature_credits.models import CreditLimit
from splent_io.splent_feature_credits.repositories import (
    LimitRepository,
)
from splent_io.splent_feature_credits.totals import product_limits, sources

MOST = Decimal("99999.99")

_limits = LimitRepository()


def write_limits(period_id: int, limits: dict) -> None:
    """``{kind: amount, or None}``. Not committed."""
    kept = {row.kind: row for row in _limits.of_period(period_id)}
    for kind, amount in limits.items():
        row = kept.get(kind) or CreditLimit(period_id=period_id, kind=kind)
        row.amount = amount
        db.session.add(row)
    db.session.flush()


def keep_limits(period_id: int | None) -> None:
    """From now on they are of the period. Not committed."""
    if period_id is None or _limits.of_period(period_id):
        return
    # What was pending is not of the savepoint, nor are its mistakes.
    db.session.flush()
    ours = product_limits()
    try:
        with db.session.begin_nested():
            write_limits(period_id, {key: ours.get(key) for key, _label in sources()})
    except IntegrityError:
        pass  # Somebody else did at the same time, with the same ones.


def save_limits(written: dict) -> None:
    """What an administrator wrote for each kind. Empty: everything counts."""
    limits = {}
    for key, _label in sources():
        text = str(written.get(key) or "").strip()
        limits[key] = read_amount(text, MOST) if text else None
    period_id = current_period()
    if period_id is None:
        raise CreditRefused(_("There is no period to change them in."))
    write_limits(period_id, limits)
    record_event(
        "credits.limits",
        data={key: str(amount) for key, amount in limits.items() if amount is not None},
        session=db.session(),
    )
    db.session.commit()
