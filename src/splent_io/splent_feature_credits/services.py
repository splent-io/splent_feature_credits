from flask_babel import gettext as _
from splent_framework.audit import record_event
from splent_framework.db import db
from splent_framework.notices import notify
from splent_framework.periods import current_period, get_periods, is_open
from splent_framework.roles import ADMIN_ROLES

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_credits import claims, totals
from splent_io.splent_feature_credits.amounts import CreditRefused, read_amount
from splent_io.splent_feature_credits.limits import keep_limits
from splent_io.splent_feature_credits.models import CreditGrant, CreditGrantPerson

REASON_LENGTH = 255


class CreditsService:
    CreditRefused = CreditRefused

    claim = staticmethod(claims.claim)

    def of(self, user, period_id: int | None) -> dict:
        """What somebody has in a period, by source."""
        found = totals.totals(period_id, user.id)
        return found.get(user.id) or {
            key: totals.Source(key, label) for key, label in totals.sources()
        }

    def everybody(self, period_id: int | None) -> list[tuple]:
        """``(account, {source: Source}, total)``, by address. Also whoever
        has nothing, except the administrators and the programs."""
        found = totals.totals(period_id)
        accounts = User.query.filter(User.active.is_(True)).order_by(User.email)
        nothing = {key: totals.Source(key, label) for key, label in totals.sources()}
        return [
            (user, found.get(user.id, nothing), totals.total_of(found.get(user.id, {})))
            for user in accounts
            if user.id in found or not user.has_role(*ADMIN_ROLES)
        ]

    # -- what is given ------------------------------------------------------------

    @staticmethod
    def grants(period_id: int | None, user=None) -> list[CreditGrant]:
        """Those of the period, or the ones somebody gave."""
        query = CreditGrant.query.filter_by(period_id=period_id)
        if user is not None:
            query = query.filter_by(given_by_id=user.id)
        return query.order_by(CreditGrant.id.desc()).all()

    def give(self, by, reason: str, amount, emails: str) -> CreditGrant:
        if not is_open("credits.give"):
            raise CreditRefused(_("The time to give them is over."))
        reason = " ".join((reason or "").split())
        if not reason:
            raise CreditRefused(_("Say what they are for."))
        if len(reason) > REASON_LENGTH:
            raise CreditRefused(_("The reason is too long."))
        amount = read_amount(amount)
        people = self._people(emails)
        if by.id in {person.id for person in people} and not by.has_role(*ADMIN_ROLES):
            raise CreditRefused(_("Nobody gives credits to themselves."))
        grant = CreditGrant(
            reason=reason,
            amount=amount,
            period_id=current_period(),
            given_by_id=by.id,
            people=[CreditGrantPerson(user_id=person.id) for person in people],
        )
        db.session.add(grant)
        keep_limits(grant.period_id)
        db.session.flush()
        self._record("given", grant)
        notify(
            "credits.given",
            [person.id for person in people],
            by=by,
            amount=str(amount),
            reason=reason,
        )
        db.session.commit()
        return grant

    def take_back(self, grant: CreditGrant, by) -> None:
        if not (by.id == grant.given_by_id or by.has_role(*ADMIN_ROLES)):
            raise CreditRefused(_("Only whoever gave them takes them back."))
        if not is_open("credits.give", grant):
            raise CreditRefused(_("The time to give them is over."))
        self._record("taken_back", grant)
        db.session.delete(grant)
        db.session.commit()

    @staticmethod
    def _people(emails: str) -> list[User]:
        wanted = str(emails or "").replace(",", " ").replace(";", " ").lower().split()
        wanted = list(dict.fromkeys(wanted))
        if not wanted:
            raise CreditRefused(_("Say who they are for."))
        found = {u.email.lower(): u for u in User.query.filter(User.email.in_(wanted))}
        lost = [email for email in wanted if email not in found]
        if lost:
            raise CreditRefused(
                _("%(emails)s: no account here.", emails=", ".join(lost))
            )
        return list(found.values())

    @staticmethod
    def _record(verb: str, grant: CreditGrant) -> None:
        record_event(
            f"credits.{verb}",
            target_type="credit_grant",
            target_id=grant.id,
            data={
                "reason": grant.reason,
                "amount": str(grant.amount),
                "people": [person.user_id for person in grant.people],
            },
            session=db.session(),
        )

    def export(self, user) -> list[dict]:
        """What somebody has in each period, and from where."""
        found = []
        for period_id, name in get_periods() or [(None, "")]:
            theirs = self.of(user, period_id)
            total = totals.total_of(theirs)
            if total:
                sources = {key: str(s.total) for key, s in theirs.items() if s.total}
                found.append({"period": name, "total": str(total), "from": sources})
        return found
