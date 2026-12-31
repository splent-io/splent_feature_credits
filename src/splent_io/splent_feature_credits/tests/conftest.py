import pytest
from splent_framework.db import db
from splent_framework.fixtures.fixtures import *  # noqa: F401,F403
from splent_framework.roles import register_role_holders
from splent_framework.roles.scoped import _holders, _theirs
from splent_framework.targets import register_target
from splent_framework.targets.registry import _kinds

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits.tests.things import CrTask


def _earned(user_id):
    tasks = CrTask.query.filter_by(done=True)
    if user_id is not None:
        tasks = tasks.filter_by(owner_id=user_id)
    return [(task.owner_id, task.id) for task in tasks]


@pytest.fixture(autouse=True)
def product(test_app, monkeypatch):
    settings = {
        "BABEL_SUPPORTED_LOCALES": ["en"],
        "BABEL_DEFAULT_LOCALE": "en",
        "CREDITS_UNIT": "hours",
        "CREDITS_MAX": 100,
        "CREDITS_FROM_MINUTES": True,
        "CREDITS_LIMITS": {"test_work": 10},
        "CREDITS_REQUIRED": ["test_work"],
        "CREDITS_READERS": ["teacher"],
        "CREDITS_GIVERS": ["secretary"],
    }
    for name, value in settings.items():
        monkeypatch.setitem(test_app.config, name, value)
    saved = [(kept, dict(kept)) for kept in (_kinds, _holders, _theirs)]
    register_target(
        "test_work",
        CrTask,
        label="Task",
        title=lambda t: t.title,
        allows={
            "view": lambda t, user: t.owner_id == user.id,
            "edit": lambda t, user: t.owner_id == user.id and not t.done,
        },
        offers={"credits": {"earned": _earned, "label": "Tasks", "once": True}},
    )
    yield monkeypatch
    for kept, before in saved:
        kept.clear()
        kept.update(before)


@pytest.fixture
def ids(test_client):
    with test_client.application.app_context():
        found = {}
        for name in ("ana", "bea", "sec", "teo", "root"):
            role = "admin" if name == "root" else "user"
            user = User(email=f"{name}@us.es", active=True, role=role)
            user.set_password("test1234")
            db.session.add(user)
            db.session.flush()
            found[name] = user.id
        db.session.commit()
    has = {found["sec"]: ["secretary"], found["teo"]: ["teacher"]}
    register_role_holders("test_work", lambda t: [], of=lambda id: has.get(id, []))
    return found
