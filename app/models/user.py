from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    age = db.Column(db.Integer)
    height_cm = db.Column(db.Float)
    weight_kg = db.Column(db.Float)
    experience = db.Column(db.String(24), default="beginner")
    goal = db.Column(db.String(48), default="general fitness")
    food_preference = db.Column(db.String(24), default="any")
    restrictions = db.Column(db.String(255), default="")
    allergies = db.Column(db.String(255), default="")
    equipment = db.Column(db.String(255), default="bodyweight")
    workout_minutes = db.Column(db.Integer, default=30)
    workout_frequency = db.Column(db.Integer, default=3)
    preferred_categories = db.Column(db.String(255), default="")
    avoid_exercises = db.Column(db.String(500), default="")
    activity_level = db.Column(db.String(24), default="moderate")
    acwr_low = db.Column(db.Float, default=0.8)
    acwr_high = db.Column(db.Float, default=1.3)
    rest_day_required = db.Column(db.Boolean, default=False)
    workout_style = db.Column(db.String(24), default="strength")
    limitations = db.Column(db.String(255), default="")
    weight_unit = db.Column(db.String(8), default="kg")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    workouts = db.relationship("WorkoutLog", backref="user", cascade="all, delete-orphan")
    meals = db.relationship("MealLog", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def age_group(self):
        if self.age is None: return "Not set"
        if self.age < 18: return "Under 18"
        if self.age <= 25: return "18–25"
        if self.age <= 40: return "26–40"
        if self.age <= 60: return "41–60"
        return "Above 60"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
