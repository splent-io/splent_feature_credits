from __future__ import annotations

from splent_framework.db import db
from splent_framework.repositories.BaseRepository import BaseRepository

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits.models import (
    Credit,
    CreditGrant,
    CreditGrantPerson,
    CreditLimit,
)


class CreditRepository(BaseRepository):
    def __init__(self):
        super().__init__(Credit)

    def of(self, item) -> Credit | None:
        return Credit.query.filter(Credit.about(item)).first()

    def said(self, key: str, period_id: int | None):
        """``(item, amount, once)`` of a kind in a period."""
        return db.session.query(Credit.target_id, Credit.amount, Credit.once).filter(
            Credit.target_type == key, Credit.period_id == period_id
        )


class GrantRepository(BaseRepository):
    def __init__(self):
        super().__init__(CreditGrant)

    def in_period(self, period_id: int | None, given_by_id: int | None = None):
        """The query of those of a period, the latest first."""
        query = CreditGrant.query.filter_by(period_id=period_id)
        if given_by_id is not None:
            query = query.filter_by(given_by_id=given_by_id)
        return query.order_by(CreditGrant.id.desc())

    def with_people(self, period_id: int | None, user_id: int | None = None):
        """``(account, grant)``, in the order they were given."""
        given = db.session.query(CreditGrantPerson.user_id, CreditGrant)
        given = given.join(CreditGrant).filter(CreditGrant.period_id == period_id)
        if user_id is not None:
            given = given.filter(CreditGrantPerson.user_id == user_id)
        return given.order_by(CreditGrant.id)


class LimitRepository(BaseRepository):
    def __init__(self):
        super().__init__(CreditLimit)

    def of_period(self, period_id: int | None) -> list[CreditLimit]:
        return CreditLimit.query.filter_by(period_id=period_id).all()


class AccountRepository(BaseRepository):
    def __init__(self):
        super().__init__(User)

    def active(self):
        """The query of those in use, by address."""
        return User.query.filter(User.active.is_(True)).order_by(User.email)

    def only(self, user_id: int):
        return User.query.filter_by(id=user_id)

    def some(self, ids) -> list[User]:
        return User.query.filter(User.id.in_(ids)).all()

    def at(self, emails) -> list[User]:
        return User.query.filter(User.email.in_(emails)).all()
