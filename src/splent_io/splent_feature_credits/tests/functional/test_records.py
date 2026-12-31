"""What other programs read of what each one has and was given."""

import pytest
from splent_framework.db import db
from splent_framework.helpers.test_helpers_records import records_read_by

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits.models import CreditGrant, CreditGrantPerson


@pytest.fixture
def given(test_client, ids):
    """Two hours more for ana, given by sec."""
    with test_client.application.app_context():
        grant = CreditGrant(reason="Help", amount=2, given_by_id=ids["sec"])
        grant.people = [CreditGrantPerson(user_id=ids["ana"])]
        db.session.add(grant)
        db.session.commit()
    return ids


@pytest.mark.parametrize(
    ("name", "people", "grants"),
    [
        ("ana", {"ana": 2}, 0),
        ("bea", {"bea": 0}, 0),
        ("sec", {"sec": 0}, 1),
        ("teo", {"ana": 2, "bea": 0, "sec": 0, "teo": 0, "root": 0}, 0),
        ("root", {"ana": 2, "bea": 0, "sec": 0, "teo": 0, "root": 0}, 1),
    ],
)
def test_what_each_one_reads(test_client, given, name, people, grants):
    app = test_client.application
    with app.test_request_context():
        user = db.session.get(User, given[name])
        totals = records_read_by(app, "credits", user)
        extra = records_read_by(app, "extra_credits", user)
    assert {row["email"].split("@")[0]: row["total"] for row in totals} == people
    assert len(extra) == grants
    assert all(row["user_ids"] == [given["ana"]] for row in extra)
