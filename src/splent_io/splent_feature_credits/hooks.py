"""What a thing is worth, in its page."""

from flask import render_template
from flask_login import current_user
from splent_framework.hooks.template_hooks import register_template_hook
from splent_framework.targets import target_of

from splent_io.splent_feature_credits.amounts import unit
from splent_io.splent_feature_credits.claims import OFFER, credit_of, worth_of
from splent_io.splent_feature_credits.forms import ActionForm


def credits_panel(item):
    target = target_of(item)
    if not target.offers(OFFER) or not target.allows("view", current_user):
        return ""
    credit = credit_of(item)
    editable = target.allows("edit", current_user)
    worth = worth_of(target)
    if worth is None and not editable:
        return ""
    return render_template(
        "credits/_panel.html",
        target=target,
        credit=credit,
        editable=editable,
        # Only the ones somebody attends or repeats need it.
        asks_once=bool(target.terms(OFFER).get("once")),
        worth=worth,
        unit=unit(),
        form=ActionForm(),
    )


register_template_hook("target.page", credits_panel, order=40)
