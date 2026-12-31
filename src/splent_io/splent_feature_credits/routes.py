from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_babel import gettext as _
from flask_login import current_user, login_required
from splent_framework.db import db
from splent_framework.people import person_names
from splent_framework.periods import current_period, is_open, period_shown
from splent_framework.roles import ADMIN_ROLES
from splent_framework.services.service_locator import service_proxy
from splent_framework.sheets import send_sheet
from splent_framework.targets import resolve_target, resolve_targets
from splent_io.splent_feature_auth.models import User

from splent_io.splent_feature_credits import credits_bp, kept
from splent_io.splent_feature_credits.access import can_give, can_limit, can_read_all
from splent_io.splent_feature_credits.amounts import CreditRefused, number, shown, unit
from splent_io.splent_feature_credits.forms import ActionForm
from splent_io.splent_feature_credits.limits import save_limits
from splent_io.splent_feature_credits.models import CreditGrant
from splent_io.splent_feature_credits.totals import (
    GRANTS,
    limits_of,
    sources,
    total_of,
)

credits = service_proxy("CreditsService")


@credits_bp.app_template_global()
def credits_shown(amount) -> str:
    return shown(amount)


@credits_bp.app_template_global()
def credits_number(amount) -> str:
    return number(amount)


@credits_bp.route("/credits", methods=["GET"])
@login_required
def mine():
    return _sheet(current_user._get_current_object())


@credits_bp.route("/credits/<int:user_id>", methods=["GET"])
@login_required
def person(user_id):
    if not can_read_all(current_user):
        abort(403)
    return _sheet(db.session.get(User, user_id) or abort(404))


def _sheet(user):
    theirs = credits.of(user, period_shown())
    targets = resolve_targets(
        (source.key, entry[0])
        for source in theirs.values()
        if source.key != GRANTS
        for entry in source.entries
    )
    return render_template(
        "credits/sheet.html",
        user=user,
        mine=user.id == current_user.id,
        sources=[s for s in theirs.values() if s.entries],
        targets=targets,
        total=total_of(theirs),
    )


@credits_bp.route("/credits/all", methods=["GET"])
@login_required
def everybody():
    if not can_read_all(current_user):
        abort(403)
    rows = credits.everybody(period_shown())
    names = person_names(user for user, _s, _t in rows)
    if request.args.get("format") == "csv":
        return send_sheet("credits.csv", kept.header(), kept.rows_of(rows, names))
    return render_template(
        "credits/everybody.html", rows=rows, names=names, sources=sources(), unit=unit()
    )


@credits_bp.route("/credits/of/<key>/<int:item_id>", methods=["POST"])
@login_required
def claim(key, item_id):
    if not ActionForm().validate_on_submit():
        abort(400)
    target = resolve_target(key, item_id)
    if target is None or not target.allows("view", current_user):
        abort(404)
    try:
        amount, once = request.form.get("amount"), request.form.get("once")
        credits.claim(key, item_id, current_user, amount, once)
        flash(_("Saved."), "success")
    except CreditRefused as refused:
        flash(str(refused), "danger")
    return redirect(target.url or url_for("credits.mine"))


@credits_bp.route("/admin/credits", methods=["GET", "POST"])
@login_required
def limits():
    if not can_limit(current_user):
        abort(403)
    now = limits_of(current_period())
    values = {
        key: "" if now.get(key) is None else number(now[key]) for key, _l in sources()
    }
    status = 200
    if request.method == "POST":
        if not ActionForm().validate_on_submit():
            abort(400)
        values = {key: request.form.get(key, "") for key in values}
        try:
            save_limits(values)
            flash(_("Saved."), "success")
            return redirect(url_for("credits.limits"))
        except CreditRefused as refused:
            flash(str(refused), "danger")
            status = 400
    page = render_template(
        "credits/limits.html",
        sources=sources(),
        values=values,
        unit=unit(),
        form=ActionForm(),
    )
    return page, status


@credits_bp.route("/credits/given", methods=["GET", "POST"])
@login_required
def grants():
    if not can_give(current_user):
        abort(403)
    values, status = dict.fromkeys(("reason", "amount", "people"), ""), 200
    if request.method == "POST":
        if not ActionForm().validate_on_submit():
            abort(400)
        values = {name: request.form.get(name, "") for name in values}
        try:
            credits.give(current_user, **_given(values))
            flash(_("Given."), "success")
            return redirect(url_for("credits.grants"))
        except CreditRefused as refused:
            flash(str(refused), "danger")
            status = 400
    everything = current_user.has_role(*ADMIN_ROLES)
    given = credits.grants(period_shown(), None if everything else current_user)
    people = [person.user for grant in given for person in grant.people]
    return (
        render_template(
            "credits/grants.html",
            values=values,
            grants=given,
            names=person_names(people),
            open=is_open("credits.give") and period_shown() == current_period(),
            unit=unit(),
            form=ActionForm(),
        ),
        status,
    )


def _given(values: dict) -> dict:
    return {
        "reason": values["reason"],
        "amount": values["amount"],
        "emails": values["people"],
    }


@credits_bp.route("/credits/given/<int:id>/delete", methods=["POST"])
@login_required
def take_back(id):
    if not can_give(current_user):
        abort(403)
    if not ActionForm().validate_on_submit():
        abort(400)
    grant = db.session.get(CreditGrant, id) or abort(404)
    try:
        credits.take_back(grant, current_user)
        flash(_("Taken back."), "success")
    except CreditRefused as refused:
        flash(str(refused), "danger")
    return redirect(url_for("credits.grants"))
