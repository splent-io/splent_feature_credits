"""What other programs read of what each person has and was given."""

from flask_babel import lazy_gettext as _l
from splent_framework.people import person_names
from splent_framework.records import register_records

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits import totals
from splent_io.splent_feature_credits.models import CreditGrant
from splent_io.splent_feature_credits.services import CreditsService


def _credit_rows(users, period_id):
    one = users[0].id if len(users) == 1 else None
    found, names = totals.totals(period_id, one), person_names(users)
    return [
        {
            "user_id": user.id,
            "person": names[user.id],
            "email": user.email,
            "total": totals.total_of(found.get(user.id, {})),
            "by_source": {
                key: float(source.total)
                for key, source in found.get(user.id, {}).items()
            },
        }
        for user in users
    ]


def _grant_rows(grants, period_id):
    return [
        {
            "id": grant.id,
            "reason": grant.reason,
            "amount": grant.amount,
            "given_at": grant.given_at,
            "given_by_id": grant.given_by_id,
            "user_ids": [person.user_id for person in grant.people],
        }
        for grant in grants
    ]


def register(app) -> None:
    register_records(
        app,
        "credits",
        _l("Credits"),
        query=lambda user, period_id: CreditsService.people_read_by(user),
        rows=_credit_rows,
        key=User.id,
        fields={
            "user_id": "integer",
            "person": "string",
            "email": "string",
            "total": "number",
            "by_source": {
                "type": "object",
                "additionalProperties": {"type": "number"},
            },
        },
    )
    register_records(
        app,
        "extra_credits",
        _l("Extra credits"),
        query=CreditsService.grants_read_by,
        rows=_grant_rows,
        key=CreditGrant.id,
        fields={
            "id": "integer",
            "reason": "string",
            "amount": "number",
            "given_at": "date-time",
            "given_by_id": "integer",
            "user_ids": {"type": "array", "items": {"type": "integer"}},
        },
    )
