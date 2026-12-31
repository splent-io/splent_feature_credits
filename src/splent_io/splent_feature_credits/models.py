from splent_framework.dates import utcnow
from splent_framework.db import db
from splent_framework.targets import TargetMixin

OFFER = "credits"


class Credit(TargetMixin, db.Model):
    """What one thing is worth."""

    __tablename__ = "credit"
    __table_args__ = (db.UniqueConstraint("target_type", "target_id"),)
    target_offer = OFFER

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Numeric(7, 2), nullable=False)
    #: Of the things with the same one, somebody earns the largest only: two
    #: talks at once, or the same one twice.
    once = db.Column(db.String(64))
    period_id = db.Column(db.Integer, index=True)

    def carried_to(self, item):
        return Credit(
            amount=self.amount, once=self.once, period_id=self.period_id
        ).point_at(item)

    def fingerprint(self):
        return f"{self.amount:.2f}"


class CreditLimit(db.Model):
    """The most that counts of one kind in a period (limits.py)."""

    __tablename__ = "credit_limit"
    __table_args__ = (db.UniqueConstraint("period_id", "kind"),)

    id = db.Column(db.Integer, primary_key=True)
    period_id = db.Column(db.Integer, nullable=False)
    kind = db.Column(db.String(64), nullable=False)
    #: None: everything counts.
    amount = db.Column(db.Numeric(7, 2))


class CreditGrant(db.Model):
    """Credits given to some people for a reason, and for nothing else kept."""

    __tablename__ = "credit_grant"

    id = db.Column(db.Integer, primary_key=True)
    reason = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Numeric(7, 2), nullable=False)
    period_id = db.Column(db.Integer, index=True)
    # An id and not a foreign key: what was given outlives the account.
    given_by_id = db.Column(db.Integer, nullable=False, index=True)
    given_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    people = db.relationship("CreditGrantPerson", cascade="all, delete-orphan")


class CreditGrantPerson(db.Model):
    __tablename__ = "credit_grant_person"
    __table_args__ = (db.UniqueConstraint("grant_id", "user_id"),)

    id = db.Column(db.Integer, primary_key=True)
    grant_id = db.Column(
        db.Integer, db.ForeignKey("credit_grant.id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user = db.relationship("User")
