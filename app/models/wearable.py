from datetime import datetime
from app.extensions import db


class WearableDevice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    provider = db.Column(db.String(40), default="manual")
    mode = db.Column(db.String(20), default="manual")
    connected = db.Column(db.Boolean, default=False)
    last_synced_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class WearableActivity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey("wearable_device.id"), nullable=False)
    steps = db.Column(db.Integer, default=0)
    heart_rate = db.Column(db.Integer)
    hrv_ms = db.Column(db.Float)
    active_minutes = db.Column(db.Integer, default=0)
    sleep_minutes = db.Column(db.Integer)
    estimated_kcal = db.Column(db.Float)
    source_label = db.Column(db.String(40), default="manual")
    is_demo = db.Column(db.Boolean, default=False)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)
    device = db.relationship("WearableDevice")
