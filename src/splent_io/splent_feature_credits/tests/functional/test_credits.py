"""What things are worth, to whom, and what counts of it."""

import json
from decimal import Decimal

import pytest
from flask_login import login_user
from splent_framework.db import db
from splent_framework.helpers.test_helpers_auth import login
from splent_framework.notices import get_notice
from splent_framework.roles import register_role_holders
from splent_framework.targets import (
    carry_targets,
    facts_of,
    fingerprints,
    get_target_kind,
    what_is_missing,
)

from splent_io.splent_feature_auth.account_data import export_account
from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits import kept
from splent_io.splent_feature_credits.amounts import shown
from splent_io.splent_feature_credits.hooks import person_credits, place_credits
from splent_io.splent_feature_credits.models import Credit, CreditGrant
from splent_io.splent_feature_credits.services import CreditsService
from splent_io.splent_feature_credits.tests.things import CrTask
from splent_io.splent_feature_credits.totals import limits_of, total_of


def _as(client, name):
    client.get("/logout")
    login(client, f"{name}@us.es", "test1234")


def _tasks(client, ids, *worth, owner="ana"):
    """Done tasks of somebody, each worth ``amount`` or ``(amount, once)``."""
    with client.application.app_context():
        for amount in worth:
            amount, once = amount if isinstance(amount, tuple) else (amount, None)
            task = CrTask(title=f"Worth {amount}", owner_id=ids[owner], done=True)
            db.session.add(task)
            db.session.flush()
            db.session.add(Credit(amount=amount, once=once).point_at(task))
        db.session.commit()


def _total(client, ids, name="ana"):
    with client.application.app_context():
        return float(
            total_of(CreditsService().of(db.session.get(User, ids[name]), None))
        )


@pytest.mark.parametrize(
    "worth, total",
    [
        ([2.5, 3], 5.5),
        ([8, 7], 10),
        ([(3, "talks"), (2, "talks"), 1], 4),
        ([(3, "a"), (3, "a")], 3),
        ([], 0),
    ],
)
def test_what_counts(test_client, ids, worth, total):
    _tasks(test_client, ids, *worth)
    assert _total(test_client, ids) == total


def test_whoever_edits_says_how_much(test_client, ids):
    app = test_client.application
    with app.app_context():
        task = CrTask(title="T", owner_id=ids["ana"])
        db.session.add(task)
        db.session.commit()
        assert what_is_missing(task) == ["Say how much it is worth."]

    def say(amount, **more):
        data = {"amount": amount, **more}
        path = "/credits/of/test_work/1"
        return test_client.post(path, data=data, follow_redirects=True)

    _as(test_client, "bea")
    assert say("3").status_code == 404
    _as(test_client, "ana")
    for wrong in ("", "x", "-1", "101", "1.234", "NaN", "Infinity", "1e400"):
        say(wrong)
    with app.app_context():
        assert Credit.query.count() == 0
    say("2,5", once=" Talks ")
    say("3")
    assert _total(test_client, ids) == 0
    with app.app_context():
        credit, task = Credit.query.one(), db.session.get(CrTask, 1)
        assert float(credit.amount) == 3 and what_is_missing(task) == []
        task.done = True
        db.session.commit()
    assert "no longer be changed" in say("9").get_data(as_text=True)
    assert _total(test_client, ids) == 3


def test_how_an_amount_is_said(test_client, product):
    app = test_client.application
    with app.test_request_context():
        product.setitem(app.config, "CREDITS_UNIT_ONE", "hour")
        said = [shown(Decimal(n)) for n in ("1.00", "2.50", "0")]
        assert said == ["1 hour", "2.5 hours", "0 hours"]
        product.setitem(app.config, "CREDITS_UNIT_ONE", "")
        assert shown(1) == "1 hours"
        product.setitem(app.config, "CREDITS_UNIT", "")
        assert shown(1) == "1 credit" and shown(2) == "2 credits"


def test_a_new_version_is_worth_the_same(test_client, ids):
    _tasks(test_client, ids, 2.5)
    with test_client.application.app_context():
        old, new = db.session.get(CrTask, 1), CrTask(title="v2")
        db.session.add(new)
        db.session.flush()
        carry_targets(old, new)
        db.session.commit()
        assert fingerprints(new) == fingerprints(old) == ["credit:2.50"]


def test_credits_given(test_client, ids):
    def give(**data):
        given = {"reason": "Extra", "amount": "2", "people": "ana@us.es", **data}
        answer = test_client.post("/credits/given", data=given, follow_redirects=True)
        return answer.status_code, answer.get_data(as_text=True)

    _as(test_client, "ana")
    assert give()[0] == 403
    _as(test_client, "sec")
    assert "no@us.es: no account" in give(people="ana@us.es no@us.es")[1]
    assert "to themselves" in give(people="sec@us.es")[1]
    assert give(reason=" ")[0] == give(amount="x")[0] == give(people="")[0] == 400
    assert give(people="ana@us.es, BEA@us.es ana@us.es")[0] == 200
    assert _total(test_client, ids) == _total(test_client, ids, "bea") == 2
    _as(test_client, "teo")
    assert test_client.post("/credits/given/1/delete").status_code == 403
    _as(test_client, "sec")
    test_client.post("/credits/given/1/delete")
    with test_client.application.app_context():
        assert CreditGrant.query.count() == 0
    assert _total(test_client, ids) == 0


def test_everybody_and_the_sheet(test_client, ids):
    _tasks(test_client, ids, 8, 7)
    _as(test_client, "ana")
    page = test_client.get("/credits").get_data(as_text=True)
    assert "10 hours" in page and "15 hours" in page and "Worth 7" in page
    assert test_client.get("/credits/all").status_code == 403
    assert test_client.get(f"/credits/{ids['bea']}").status_code == 403
    _as(test_client, "teo")
    page = test_client.get("/credits/all").get_data(as_text=True)
    assert "ana@us.es" in page and "bea@us.es" in page and "root@us.es" not in page
    assert test_client.get(f"/credits/{ids['ana']}").status_code == 200
    lines = test_client.get("/credits/all?format=csv").get_data(as_text=True)
    assert lines.startswith("\ufeffName;Address;Tasks;Extra credits;Total")
    assert "ana@us.es;ana@us.es;10;0;10" in lines


def test_what_its_owner_reckons_until_somebody_says(test_client, ids):
    terms = get_target_kind("test_work").offers["credits"]
    terms["worth"] = lambda period_id: {1: Decimal("1.5"), 2: Decimal(4)}
    _tasks(test_client, ids, 3)
    with test_client.application.app_context():
        db.session.add(CrTask(title="Two", owner_id=ids["ana"], done=True))
        db.session.commit()
    assert _total(test_client, ids) == 7
    with test_client.application.test_request_context():
        CrTask.period_id = None
        assert facts_of(db.session.get(CrTask, 1)) == ["3 hours"]
        assert facts_of(db.session.get(CrTask, 2)) == ["4 hours"]
        del CrTask.period_id


def test_whoever_gets_them_is_told(test_client, ids, monkeypatch):
    app, told = test_client.application, []
    monkeypatch.setitem(
        app.extensions, "splent_notices", lambda *said: told.append(said)
    )
    with app.test_request_context():
        root, ana = (db.session.get(User, ids[name]) for name in ("root", "ana"))
        CreditsService().give(root, "The stand", "2.5", ana.email)
        ((key, whose, data, _once),) = told
        assert whose == {ana.id}
        said = get_notice(key).text(data)
        assert said.startswith("You have 2.5 ") and said.endswith(" more. The stand")


def test_what_a_period_keeps_and_what_may_be_certified(test_client, ids, product):
    _tasks(test_client, ids, 2.5, 3)
    _tasks(test_client, ids, 1, owner="bea")
    with test_client.application.test_request_context():
        ana, sec = (db.session.get(User, ids[name]) for name in ("ana", "sec"))
        assert kept.in_all(None) == Decimal("6.5")
        assert kept.per_person(None) == Decimal("3.25")
        assert (kept.in_all(4), kept.per_person(4)) == (0, None)
        ((_name, sheet),) = kept.entries(None)
        assert "ana@us.es;ana@us.es;5.5" in sheet
        (merit,) = kept.merits(ana)
        assert (merit.ref, merit.title) == ("0:5.5", "5.5 hours")
        assert "Tasks, 5.5 hours" in merit.details and "Up to" in merit.details
        assert kept.merits(sec) == []
        product.setattr(kept, "get_periods", lambda: [(2, "2027"), (1, "2026")])
        product.setattr(kept, "current_period", lambda: 2)
        assert kept.merits(ana) == []


def test_in_the_page_of_a_person_and_of_a_place(test_client, ids):
    _tasks(test_client, ids, 2.5)
    register_role_holders("test_work", lambda t: [(ids["ana"], "member")])
    with test_client.application.test_request_context():
        ana, task = db.session.get(User, ids["ana"]), db.session.get(CrTask, 1)
        login_user(db.session.get(User, ids["root"]))
        assert "2.5 hours" in person_credits(ana)
        assert "ana@us.es" in place_credits(task) and "2.5" in place_credits(task)
        login_user(ana)
        assert person_credits(ana) == "" == place_credits(task)


def _export(client, email):
    """What the account of ``email`` downloads, once it is JSON."""
    with client.application.app_context():
        user = User.query.filter_by(email=email).one()
        return json.loads(json.dumps(export_account(user)))


def test_the_export_has_the_total_and_where_it_is_from(test_client, ids):
    _tasks(test_client, ids, 2.5, 3)
    [found] = _export(test_client, "ana@us.es")["credits"]
    assert float(found["total"]) == 5.5 and found["from"]
    assert _export(test_client, "bea@us.es")["credits"] == []


def test_each_period_has_its_limits(test_client, ids, product):
    app, now = test_client.application, {"id": 1}

    class Keeper:
        current_id = staticmethod(lambda: now["id"])
        closes_at = staticmethod(lambda key: None)
        names = staticmethod(lambda: [(2, "Two"), (1, "One")])

    product.setitem(app.extensions, "splent_periods", Keeper())
    page = "/admin/credits"
    _as(test_client, "ana")
    assert test_client.get(page).status_code == 403
    _as(test_client, "root")
    assert 'value="10"' in test_client.get(page).text
    for wrong in ("many", "-1"):
        assert test_client.post(page, data={"test_work": wrong}).status_code == 400

    def limit(period):
        with app.app_context():
            return limits_of(period).get("test_work")

    # The first thing given makes them of the period, whatever comes after.
    given = {"reason": "Help", "amount": "2", "people": "ana@us.es"}
    test_client.post("/credits/given", data=given)
    product.setitem(app.config, "CREDITS_LIMITS", {"test_work": 5})
    assert (limit(1), limit(2)) == (10, 5)
    # And an administrator changes the ones of the current one.
    now["id"] = 2
    with app.app_context():
        ana = db.session.get(User, ids["ana"])
        task = CrTask(owner_id=ana.id, title="Two", done=False)
        db.session.add(task)
        db.session.commit()
        CreditsService().claim("test_work", task.id, ana, "3")
    product.setitem(app.config, "CREDITS_LIMITS", {"test_work": 1})
    assert limit(2) == 5
    test_client.post(page, data={"test_work": "7,5", "grants": "3"})
    assert (limit(1), limit(2)) == (10, Decimal("7.5"))
    test_client.post(page, data={"test_work": ""})
    assert (limit(1), limit(2)) == (10, None)


def test_measured_time_is_what_it_is_worth(test_client, ids, monkeypatch):
    from splent_io.splent_feature_credits.claims import credit_of, take_minutes

    app = test_client.application
    with app.test_request_context():
        for minutes, amount in ((95, "1.58"), (99999, "100.00"), (0, None)):
            task = CrTask(title="x", owner_id=ids["ana"])
            db.session.add(task)
            db.session.flush()
            take_minutes(task, {"minutes": minutes}, None)
            db.session.commit()
            credit = credit_of(task)
            assert (str(credit.amount) if credit else None) == amount
        monkeypatch.setitem(app.config, "CREDITS_FROM_MINUTES", False)
        task = CrTask(title="x", owner_id=ids["ana"])
        db.session.add(task)
        db.session.flush()
        take_minutes(task, {"minutes": 60}, None)
        assert credit_of(task) is None
