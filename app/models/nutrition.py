from datetime import datetime
from app.extensions import db


class FoodItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    serving = db.Column(db.String(80), nullable=False)
    energy_kcal = db.Column(db.Float, nullable=False)
    protein_g = db.Column(db.Float, nullable=False)
    carbs_g = db.Column(db.Float, nullable=False)
    fat_g = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    tags = db.Column(db.String(255), default="")
    allergens = db.Column(db.String(255), default="")


class MealLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    food_id = db.Column(db.Integer, db.ForeignKey("food_item.id"), nullable=False)
    meal = db.Column(db.String(20), nullable=False)
    servings = db.Column(db.Float, nullable=False, default=1)
    logged_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    food = db.relationship("FoodItem")
