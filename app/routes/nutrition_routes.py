from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.routes import bp
from app.extensions import db
from app.models import FoodItem, MealLog
from app.services.nutrition_service import filter_foods


@bp.route("/nutrition", methods=["GET", "POST"])
@login_required
def nutrition():
    if request.method == "POST":
        food_id = request.form.get("food_id", type=int)
        food = db.session.get(FoodItem, food_id) if food_id else None
        servings = request.form.get("servings", 1, type=float)
        meal = request.form.get("meal", "snack")
        if food and servings and 0 < servings <= 20 and meal in {"breakfast", "lunch", "dinner", "snack"}:
            db.session.add(MealLog(user_id=current_user.id, food_id=food.id, servings=servings, meal=meal))
            db.session.commit()
            flash(f"Added {servings:g}× {food.name} to {meal}.", "success")
        else:
            flash("Choose a food and a valid serving amount (0.25 to 20).", "error")
        return redirect(url_for("main.nutrition"))

    foods = filter_foods(
        request.args.get("q", ""),
        current_user.food_preference or "any",
        current_user.allergies or "",
    )
    logs = (
        MealLog.query.filter_by(user_id=current_user.id)
        .order_by(MealLog.logged_at.desc())
        .limit(40)
        .all()
    )
    today_date = datetime.utcnow().date()
    today_logs = [x for x in logs if x.logged_at.date() == today_date]

    totals = {
        k: round(sum(getattr(x.food, k) * x.servings for x in today_logs), 1)
        for k in ["energy_kcal", "protein_g", "carbs_g", "fat_g"]
    }

    diary = {}
    meal_totals = {}
    for meal_name in ["breakfast", "lunch", "dinner", "snack"]:
        items = [x for x in today_logs if x.meal == meal_name]
        diary[meal_name] = items
        meal_totals[meal_name] = {
            k: round(sum(getattr(x.food, k) * x.servings for x in items), 1)
            for k in ["energy_kcal", "protein_g", "carbs_g", "fat_g"]
        }

    return render_template(
        "nutrition.html",
        foods=foods,
        logs=logs,
        today_logs=today_logs,
        diary=diary,
        meal_totals=meal_totals,
        totals=totals,
    )


@bp.route("/nutrition/delete/<int:log_id>", methods=["POST"])
@login_required
def delete_meal_log(log_id):
    entry = MealLog.query.filter_by(id=log_id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    flash("Meal entry removed from your diary.", "success")
    return redirect(url_for("main.nutrition"))
