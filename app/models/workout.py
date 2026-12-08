from datetime import datetime
from app.extensions import db


class WorkoutPlan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    goal = db.Column(db.String(48), default="general fitness")
    exercise_ids = db.Column(db.Text, nullable=False)
    planned_minutes = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(24), default="planned")
    current_index = db.Column(db.Integer, default=0)
    completed_ids = db.Column(db.Text, default="")
    skipped_ids = db.Column(db.Text, default="")
    elapsed_seconds = db.Column(db.Integer, default=0)
    started_at = db.Column(db.DateTime)
    finished_at = db.Column(db.DateTime)
    week_start = db.Column(db.String(20), default="")
    schedule_json = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def id_list(self):
        return [int(x) for x in (self.exercise_ids or "").split(",") if x.strip().isdigit()]

    @property
    def completed_list(self):
        return [int(x) for x in (self.completed_ids or "").split(",") if x.strip().isdigit()]

    @property
    def skipped_list(self):
        return [int(x) for x in (self.skipped_ids or "").split(",") if x.strip().isdigit()]

    @property
    def progress_pct(self):
        total = len(self.id_list)
        if total == 0:
            return 0
        done = len(set(self.completed_list) | set(self.skipped_list))
        return min(100, round(100 * done / total))


class WorkoutLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    exercise_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(40), default="General")
    duration_min = db.Column(db.Integer, nullable=False)
    sets = db.Column(db.Integer, default=0)
    reps = db.Column(db.Integer, default=0)
    weight_kg = db.Column(db.Float)
    amount_done = db.Column(db.Integer)
    target_amount = db.Column(db.Integer)
    rpe = db.Column(db.Integer, default=5)
    session_load = db.Column(db.Float, default=0.0)
    plan_id = db.Column(db.Integer, db.ForeignKey("workout_plan.id"))
    source = db.Column(db.String(30), default="manual")
    completed_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    energy_estimate = db.relationship("WorkoutEnergyEstimate", backref="workout", uselist=False, cascade="all, delete-orphan")


class WorkoutFeedback(db.Model):
    """Per-session difficulty feeling ('easy', 'right', 'hard') for adaptive overload."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    week_start = db.Column(db.String(20), nullable=False, index=True)
    day_slot = db.Column(db.Integer, nullable=False)
    feeling = db.Column(db.String(16), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "week_start", "day_slot", name="uq_feedback_user_week_day"),)


class WorkoutEnergyEstimate(db.Model):
    """Optional app estimate captured at log time; omitted for teen accounts."""
    workout_id = db.Column(db.Integer, db.ForeignKey("workout_log.id"), primary_key=True)
    estimated_kcal = db.Column(db.Float, nullable=False)
    method = db.Column(db.String(100), nullable=False, default="MET estimate")
