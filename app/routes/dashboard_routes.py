from datetime import datetime, timedelta
from flask import render_template
from flask_login import current_user, login_required
from app.routes import bp
from app.extensions import db
from app.models import WorkoutLog, WorkoutPlan, MealLog, FitnessProgress, Roadmap, BodyMeasurement
from app.services.recommendation_service import recommend
from app.services.training_load_service import compute_training_load
from app.services.weekly_plan_service import get_or_create_weekly_plan, hydrate_weekly_plan


@bp.route("/")
def landing():
    return render_template("landing.html")


@bp.route("/dashboard")
@login_required
def dashboard():
    today = datetime.utcnow().date()
    workouts_today = (
        WorkoutLog.query.filter_by(user_id=current_user.id)
        .filter(db.func.date(WorkoutLog.completed_at) == today)
        .all()
    )
    meals_today = (
        MealLog.query.filter_by(user_id=current_user.id)
        .filter(db.func.date(MealLog.logged_at) == today)
        .all()
    )

    total_workouts = WorkoutLog.query.filter_by(user_id=current_user.id).count()

    # 7-day breakdown
    week = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        logs = (
            WorkoutLog.query.filter_by(user_id=current_user.id)
            .filter(db.func.date(WorkoutLog.completed_at) == day)
            .all()
        )
        kcal = sum(log.energy_estimate.estimated_kcal for log in logs if log.energy_estimate)
        steps_day = (
            db.session.query(db.func.coalesce(db.func.sum(FitnessProgress.steps), 0))
            .filter_by(user_id=current_user.id)
            .filter(db.func.date(FitnessProgress.recorded_at) == day)
            .scalar()
        )
        week.append({
            "label": day.strftime("%a"),
            "value": len(logs),
            "minutes": sum(log.duration_min for log in logs),
            "kcal": round(kcal, 1),
            "steps": int(steps_day or 0),
        })

    weekly_minutes = sum(d["minutes"] for d in week)
    weekly_kcal = round(sum(d["kcal"] for d in week), 1)
    today_steps = week[-1]["steps"] if week else 0

    # 30-day monthly summary
    month_start = today - timedelta(days=29)
    month_logs = (
        WorkoutLog.query.filter_by(user_id=current_user.id)
        .filter(db.func.date(WorkoutLog.completed_at) >= month_start)
        .all()
    )
    monthly_workouts = len(month_logs)
    monthly_minutes = sum(l.duration_min for l in month_logs)

    # Workout completion rate from saved WorkoutPlans
    user_plans = WorkoutPlan.query.filter_by(user_id=current_user.id).all()
    if user_plans:
        completion_rate = round(sum(p.progress_pct for p in user_plans) / len(user_plans))
    else:
        completion_rate = None

    show_weight_chart = (current_user.age or 0) >= 18
    measurements = (
        BodyMeasurement.query.filter_by(user_id=current_user.id)
        .order_by(BodyMeasurement.recorded_at.desc())
        .limit(12)
        .all()
        if show_weight_chart
        else []
    )
    measurements.reverse()

    diet_labels = ["Breakfast", "Lunch", "Dinner", "Snacks"]
    diet_values = [sum(1 for meal in meals_today if meal.meal == kind.lower()) for kind in ["breakfast", "lunch", "dinner", "snack"]]
    nutrition_summary = {
        k: round(sum(getattr(m.food, k) * m.servings for m in meals_today), 1)
        for k in ["energy_kcal", "protein_g", "carbs_g", "fat_g"]
    }

    recent = (
        WorkoutLog.query.filter_by(user_id=current_user.id)
        .order_by(WorkoutLog.completed_at.desc())
        .limit(6)
        .all()
    )
    roads = Roadmap.query.filter_by(user_id=current_user.id).order_by(Roadmap.created_at.desc()).all()
    suggestion = recommend(current_user)
    training_load = compute_training_load(current_user)
    weekly_plan, overload_state = get_or_create_weekly_plan(current_user)
    weekly_data = hydrate_weekly_plan(weekly_plan, current_user)
    today_wd = today.weekday()
    today_session = next((d for d in weekly_data.get("days", []) if d.get("weekday") == today_wd), None)

    has_weight_history = any(m.weight_kg is not None for m in measurements)
    has_weekly_activity = any(day["value"] or day["minutes"] for day in week)
    has_calorie_week = any(day["kcal"] for day in week)

    return render_template(
        "dashboard.html",
        workouts=workouts_today,
        meals=meals_today,
        week=week,
        roads=roads,
        recent=recent,
        today=today,
        measurements=measurements,
        diet_labels=diet_labels,
        diet_values=diet_values,
        nutrition_summary=nutrition_summary,
        suggestion=suggestion,
        training_load=training_load,
        weekly_plan=weekly_plan,
        weekly_data=weekly_data,
        overload_state=overload_state,
        today_session=today_session,
        today_wd=today_wd,
        total_workouts=total_workouts,
        weekly_minutes=weekly_minutes,
        weekly_kcal=weekly_kcal,
        today_steps=today_steps,
        monthly_workouts=monthly_workouts,
        monthly_minutes=monthly_minutes,
        completion_rate=completion_rate,
        show_weight_chart=show_weight_chart,
        show_calorie_chart=show_weight_chart and has_calorie_week,
        has_weight_history=has_weight_history,
        has_weekly_activity=has_weekly_activity,
    )
