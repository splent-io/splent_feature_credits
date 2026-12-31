"""What a period leaves of the credits, and the certificate of a total."""

from decimal import Decimal

from flask_babel import format_date
from flask_babel import gettext as _
from splent_framework.people import Merit, person_names
from splent_framework.periods import current_period, get_periods
from splent_framework.sheets import as_sheet
from splent_framework.site import local_today

from splent_io.splent_feature_credits.amounts import shown
from splent_io.splent_feature_credits.services import CreditsService
from splent_io.splent_feature_credits.totals import sources, total_of, totals


def in_all(period_id) -> Decimal:
    return sum((total_of(theirs) for theirs in totals(period_id).values()), Decimal(0))


def per_person(period_id) -> Decimal | None:
    """The average of those who have any."""
    theirs = [total_of(theirs) for theirs in totals(period_id).values()]
    theirs = [amount for amount in theirs if amount]
    if not theirs:
        return None
    return (sum(theirs) / len(theirs)).quantize(Decimal("0.01"))


def header() -> list[str]:
    labels = [label for _key, label in sources()]
    return [_("Name"), _("Address"), *labels, _("Total")]


def rows_of(everybody, names):
    for user, theirs, total in everybody:
        amounts = (theirs[key].total for key, _label in sources())
        yield [names[user.id], user.email, *amounts, total]


def entries(period_id):
    everybody = CreditsService().everybody(period_id)
    names = person_names(user for user, _s, _t in everybody)
    yield f"{_('Credits')}.csv", as_sheet(header(), rows_of(everybody, names))


def merits(user) -> list[Merit]:
    """What somebody has in each period. While it is open, up to today: with
    more, it is another certificate."""
    found = []
    for period_id, name in get_periods() or [(None, "")]:
        theirs = CreditsService().of(user, period_id)
        total = total_of(theirs)
        if not total:
            continue
        details = [f"{s.label}, {shown(s.total)}" for s in theirs.values() if s.total]
        if period_id == current_period():
            today = format_date(local_today(), "long")
            details.append(_("Up to %(day)s", day=today))
        title = (
            _("%(amount)s, %(period)s", amount=shown(total), period=name)
            if name
            else shown(total)
        )
        ref = f"{period_id or 0}:{total.normalize():f}"
        found.append(Merit(ref, title, "\n".join(details)))
    return found
