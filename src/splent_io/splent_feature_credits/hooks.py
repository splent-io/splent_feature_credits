"""What a thing is worth, in its page, and what people have, in theirs and in
the one of a place."""

from flask import render_template
from flask_login import current_user
from splent_framework.hooks.template_hooks import register_template_hook
from splent_framework.people import person_names
from splent_framework.periods import period_shown
from splent_framework.roles import role_pairs
from splent_framework.targets import target_of
from splent_io.splent_feature_credits.repositories import AccountRepository

from splent_io.splent_feature_credits.access import can_read_all
from splent_io.splent_feature_credits.amounts import unit
from splent_io.splent_feature_credits.claims import OFFER, credit_of, worth_of
from splent_io.splent_feature_credits.forms import ActionForm
from splent_io.splent_feature_credits.services import CreditsService
from splent_io.splent_feature_credits.totals import total_of, totals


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


def person_credits(user):
    if not can_read_all(current_user):
        return ""
    theirs = CreditsService().of(user, period_shown())
    return render_template(
        "credits/_person.html",
        user=user,
        sources=[s for s in theirs.values() if s.entries],
        total=total_of(theirs),
    )


def place_credits(item):
    """What each of its people has, wherever they earned it."""
    if not can_read_all(current_user):
        return ""
    ids = {user_id for user_id, _role in role_pairs([item])[0]}
    if not ids:
        return ""
    accounts, found = AccountRepository().some(ids), totals(period_shown())
    names = person_names(accounts)
    return render_template(
        "credits/_place.html",
        rows=sorted(
            ((names[u.id], u, total_of(found.get(u.id, {}))) for u in accounts),
            key=lambda row: row[0].casefold(),
        ),
    )


register_template_hook("target.page", credits_panel, order=40)
register_template_hook("person.page", person_credits, order=30)
register_template_hook("place.page", place_credits, order=40)
