from datetime import datetime
from app.extensions import db


class FitnessProgress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    steps = db.Column(db.Integer, default=0)
    distance_km = db.Column(db.Float, default=0)
    active_minutes = db.Column(db.Integer, default=0)
    estimated_kcal = db.Column(db.Float, default=0)
    source = db.Column(db.String(30), default="manual")
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class BodyMeasurement(db.Model):
    """A user-entered profile snapshot; it is not a measured medical record."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    height_cm = db.Column(db.Float)
    weight_kg = db.Column(db.Float)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
