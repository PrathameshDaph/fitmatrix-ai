from datetime import datetime
from app.extensions import db


class BanditFeedbackLog(db.Model):
    """Records experimental UCB multi-armed bandit category selections and user feedback."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    round_num = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    ucb_score = db.Column(db.Float, nullable=False)
    estimated_reward = db.Column(db.Float, nullable=False)
    reward = db.Column(db.Float, nullable=False)
    feedback_label = db.Column(db.String(32), default="completed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
