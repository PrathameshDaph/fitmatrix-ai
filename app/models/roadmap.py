from datetime import datetime
from app.extensions import db


class Roadmap(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    goal = db.Column(db.String(48), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    milestones = db.relationship("RoadmapMilestone", backref="roadmap", cascade="all, delete-orphan", order_by="RoadmapMilestone.position")

    @property
    def completion(self):
        if not self.milestones: return 0
        return round(100 * sum(m.completed for m in self.milestones) / len(self.milestones))


class RoadmapMilestone(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    roadmap_id = db.Column(db.Integer, db.ForeignKey("roadmap.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(255), default="")
    position = db.Column(db.Integer, nullable=False)
    completed = db.Column(db.Boolean, default=False)
    prerequisite_id = db.Column(db.Integer, db.ForeignKey("roadmap_milestone.id"))
