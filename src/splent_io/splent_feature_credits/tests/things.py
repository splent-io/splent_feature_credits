from splent_framework.db import db


class CrTask(db.Model):
    """What another feature gives credits for."""

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(50))
    owner_id = db.Column(db.Integer)
    done = db.Column(db.Boolean, default=False)
