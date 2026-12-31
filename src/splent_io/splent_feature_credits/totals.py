"""What each person has.

A kind of thing says who earns it with the terms of its offer:
``{"credits": {"earned": pairs, "label": _l("Submissions")}}``, where
``pairs(user_id)`` gives ``(user id, item id)`` for the ones that count, of
everybody when it is None.

The owner may also reckon what they are worth while nobody says it, with
``"worth": reckon``, where ``reckon(period_id)`` gives ``{item id: amount}``
for the things of that period.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from flask import current_app
from flask_babel import gettext as _
from splent_framework.db import db
from splent_framework.targets import get_target_kinds

from splent_io.splent_feature_credits.models import (
    OFFER,
    Credit,
    CreditGrant,
    CreditGrantPerson,
    CreditLimit,
)

GRANTS = "grants"


@dataclass
class Source:
    """What somebody has of one kind."""

    key: str
    label: str
    limit: Decimal | None = None
    #: (what it is about: an item id or a CreditGrant, amount, whether it counts)
    entries: list = field(default_factory=list)

    @property
    def earned(self) -> Decimal:
        return sum((amount for _, amount, counts in self.entries if counts), Decimal(0))

    @property
    def total(self) -> Decimal:
        """What counts, up to the limit."""
        if self.limit is None:
            return self.earned
        return min(self.earned, self.limit)


def sources() -> list[tuple[str, str]]:
    """Every kind that gives credits here, with what it is called."""
    kinds = [(k.key, str(k.offers[OFFER].get("label") or k.label)) for k in _kinds()]
    return [*sorted(kinds, key=lambda k: k[1].casefold()), (GRANTS, _("Extra credits"))]


def _kinds() -> list:
    return [k for k in get_target_kinds(OFFER) if (k.offers[OFFER] or {}).get("earned")]


def product_limits() -> dict[str, Decimal]:
    limits = current_app.config.get("CREDITS_LIMITS") or {}
    return {key: Decimal(str(amount)) for key, amount in limits.items()}


def limits_of(period_id: int | None) -> dict[str, Decimal | None]:
    """Those of the period, and of the product for what it does not say."""
    theirs = CreditLimit.query.filter_by(period_id=period_id)
    return product_limits() | {row.kind: row.amount for row in theirs}


def totals(period_id: int | None, user_id: int | None = None) -> dict:
    """``{user id: {source: Source}}`` of a period, of everybody or of one."""
    limits, kinds = limits_of(period_id), sources()
    people = defaultdict(
        lambda: {key: Source(key, label, limits.get(key)) for key, label in kinds}
    )
    for kind in _kinds():
        terms = kind.offers[OFFER]
        reckoned = terms["worth"](period_id) if "worth" in terms else {}
        amounts = {item: (amount, None) for item, amount in reckoned.items()}
        amounts |= {
            item: (amount, once)
            for item, amount, once in db.session.query(
                Credit.target_id, Credit.amount, Credit.once
            ).filter(Credit.target_type == kind.key, Credit.period_id == period_id)
        }
        earned = defaultdict(list)
        for user, item in set(terms["earned"](user_id)):
            if item in amounts:
                earned[user].append((item, *amounts[item]))
        for user, items in earned.items():
            people[user][kind.key].entries = _counted(items)
    given = db.session.query(CreditGrantPerson.user_id, CreditGrant).join(CreditGrant)
    given = given.filter(CreditGrant.period_id == period_id)
    if user_id is not None:
        given = given.filter(CreditGrantPerson.user_id == user_id)
    for user, grant in given.order_by(CreditGrant.id):
        people[user][GRANTS].entries.append((grant, grant.amount, True))
    return dict(people)


def _counted(items) -> list[tuple]:
    """Of those that are earned once, only the largest counts."""
    best = {}
    for item, amount, once in items:
        if once and (once not in best or (amount, -item) > best[once]):
            best[once] = (amount, -item)
    return [
        (item, amount, not once or best[once] == (amount, -item))
        for item, amount, once in sorted(items)
    ]


def total_of(sources: dict) -> Decimal:
    return sum((source.total for source in sources.values()), Decimal(0))
