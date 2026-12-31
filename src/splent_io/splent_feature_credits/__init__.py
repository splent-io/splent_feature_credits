"""credits: what things are worth, and to whom.

An hour of work, a point, an ECTS: the product says the unit. A thing that
offers ``credits`` (``register_target``) says who earns it, whoever may edit
it says how much, and here it is added up, with the limits of the product.
Some people may also give credits for something that is nowhere else.
"""

from decimal import Decimal

from flask import url_for
from flask_babel import gettext as _
from flask_babel import lazy_gettext as _l
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.decorators.decorators import register_access_policy
from splent_framework.nav.menu_registry import register_menu_item
from splent_framework.notices import register_notice
from splent_framework.optional import optional_module
from splent_framework.people import register_merits
from splent_framework.periods import (
    register_deadline,
    register_period_content,
    register_period_figure,
)
from splent_framework.services.service_locator import register_service
from splent_framework.starts import register_start_taker
from splent_framework.targets import register_fact, register_missing

from splent_io.splent_feature_credits import kept, records
from splent_io.splent_feature_credits.access import can_give, can_limit, can_read_all
from splent_io.splent_feature_credits.amounts import shown
from splent_io.splent_feature_credits.claims import (
    credit_fact,
    missing_amount,
    take_minutes,
)
from splent_io.splent_feature_credits.services import CreditsService

credits_bp = create_blueprint(__name__)


def init_feature(app):
    register_service(app, "CreditsService", CreditsService)
    records.register(app)
    register_missing(missing_amount)
    register_fact(credit_fact)
    register_start_taker(take_minutes)
    register_notice(
        "credits.given",
        _l("Somebody gives me extra credits"),
        text=lambda data: _(
            "You have %(amount)s more. %(reason)s",
            amount=shown(Decimal(data["amount"])),
            reason=data["reason"],
        ),
        url=lambda data: url_for("credits.mine"),
        order=40,
    )
    register_merits("credits.total", kept.merits)
    register_period_content("credits", _l("Credits"), kept.entries, order=10)
    register_period_figure("credits", _l("Credits"), kept.in_all, order=40)
    register_period_figure(
        "credits_each", _l("Credits of each person"), kept.per_person, order=41
    )
    register_deadline("credits.give", _l("Giving extra credits"), order=60)
    register_access_policy("credits.everybody", lambda user, *_: can_read_all(user))
    register_access_policy("credits.grants", lambda user, *_: can_give(user))
    register_access_policy("credits.limits", lambda user, *_: can_limit(user))
    register_menu_item(
        "credits_limits",
        _l("Limits of credits"),
        endpoint="credits.limits",
        icon="bar-chart",
        section="admin",
        order=31,
    )
    register_menu_item(
        "credits_mine",
        _l("My credits"),
        endpoint="credits.mine",
        icon="award",
        order=60,
    )
    register_menu_item(
        "credits_everybody",
        _l("Everybody's credits"),
        endpoint="credits.everybody",
        icon="bar-chart-2",
        order=70,
    )
    register_menu_item(
        "credits_grants",
        _l("Extra credits"),
        endpoint="credits.grants",
        icon="gift",
        order=65,
    )
    account_data = optional_module("splent_io.splent_feature_auth.account_data")
    if account_data is not None:
        account_data.register_account_exporter("credits", CreditsService().export)


def inject_context_vars(app):
    return {}
