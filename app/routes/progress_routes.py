from datetime import datetime, timedelta
from flask import render_template, jsonify, request
from flask_login import login_required, current_user
from app.routes import bp
from app.models import WorkoutLog, FitnessProgress, WorkoutPlan
from app.extensions import db
from app.services.training_load_service import compute_training_load
from app.services.progress_analytics_service import (
    compute_fitpath_progress,
    month_heatmap,
    parse_month_param,
)


def _collect_30d_progress(user):
    labels = []
    workouts = []
    durations = []
    steps = []
    calories = []
    is_adult = (user.age or 0) >= 18
    today = datetime.utcnow().date()

    for offset in range(29, -1, -1):
        day = today - timedelta(days=offset)
        labels.append(day.strftime("%b %d"))
        logs = (
            WorkoutLog.query.filter_by(user_id=user.id)
            .filter(db.func.date(WorkoutLog.completed_at) == day)
            .all()
        )
        workouts.append(len(logs))
        durations.append(sum(x.duration_min for x in logs))
        if is_adult:
            kcal = sum(x.energy_estimate.estimated_kcal for x in logs if x.energy_estimate)
            calories.append(round(kcal, 1))
        step_val = (
            db.session.query(db.func.coalesce(db.func.sum(FitnessProgress.steps), 0))
            .filter_by(user_id=user.id)
            .filter(db.func.date(FitnessProgress.recorded_at) == day)
            .scalar()
        )
        steps.append(int(step_val or 0))

    plans = WorkoutPlan.query.filter_by(user_id=user.id).all()
    completion_rate = round(sum(p.progress_pct for p in plans) / len(plans)) if plans else None

    return {
        "labels": labels,
        "workouts": workouts,
        "durations": durations,
        "steps": steps,
        "calories": calories if is_adult else [],
        "is_adult": is_adult,
        "total_workouts": sum(workouts),
        "total_minutes": sum(durations),
        "total_steps": sum(steps),
        "completion_rate": completion_rate,
    }


@bp.route("/progress")
@login_required
def progress():
    data = _collect_30d_progress(current_user)
    load_data = compute_training_load(current_user)
    fp = compute_fitpath_progress(current_user)
    today = datetime.utcnow().date()
    yr, mo = parse_month_param(request.args.get("month"), today=today)
    heatmap = month_heatmap(yr, mo, fp["stats"]["count_by_date"])

    prev_y, prev_m = (yr - 1, 12) if mo == 1 else (yr, mo - 1)
    next_y, next_m = (yr + 1, 1) if mo == 12 else (yr, mo + 1)
    prev_month = f"{prev_y:04d}-{prev_m:02d}" if prev_y >= 2020 else None
    next_month = f"{next_y:04d}-{next_m:02d}" if (next_y, next_m) <= (today.year, today.month) else None

    return render_template(
        "progress.html",
        labels=data["labels"],
        workouts=data["workouts"],
        durations=data["durations"],
        steps=data["steps"],
        calories=data["calories"],
        is_adult=data["is_adult"],
        total=data["total_workouts"],
        total_minutes=data["total_minutes"],
        total_steps=data["total_steps"],
        completion_rate=data["completion_rate"],
        load_data=load_data,
        fp=fp,
        heatmap=heatmap,
        prev_month=prev_month,
        next_month=next_month,
    )


@bp.route("/api/progress")
@login_required
def progress_api():
    data = _collect_30d_progress(current_user)
    return jsonify({
        "user_id": current_user.id,
        "days": 30,
        "total_workouts": data["total_workouts"],
        "total_minutes": data["total_minutes"],
        "total_steps": data["total_steps"],
        "completion_rate": data["completion_rate"],
        "series": {
            "labels": data["labels"],
            "workouts": data["workouts"],
            "durations_min": data["durations"],
            "steps": data["steps"],
            "estimated_kcal": data["calories"],
        },
    })
