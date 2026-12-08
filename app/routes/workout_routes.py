import json
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Exercise, WorkoutPlan, WorkoutLog, UserFavorite, MathematicalValidationLog
from app.services.workout_service import generate_workout, log_workout, update_plan_state
from app.services.weekly_plan_service import (
    get_or_create_weekly_plan,
    hydrate_weekly_plan,
    toggle_weekly_item,
    log_weekly_result,
    swap_weekly_item,
    save_day_feedback,
    reschedule_weekly_plan,
    current_week_start,
)
from app.routes import bp


@bp.route("/workouts", methods=["GET", "POST"])
@login_required
def workouts():
    if request.method == "POST" and request.form.get("action") == "generate":
        focus_cat = request.form.get("focus_category", "").strip() or None
        custom_min = request.form.get("max_minutes", type=int)
        title = request.form.get("title", "").strip()[:120] or (
            f"{focus_cat} session" if focus_cat else "Personalized session"
        )
        chosen, result = generate_workout(current_user, max_minutes_override=custom_min, focus_category=focus_cat)
        db.session.add(
            MathematicalValidationLog(
                user_id=current_user.id,
                subject="workout generation",
                result_json=json.dumps(result),
            )
        )
        if chosen and result["is_valid"]:
            db.session.add(
                WorkoutPlan(
                    user_id=current_user.id,
                    title=title,
                    goal=current_user.goal or "general fitness",
                    exercise_ids=",".join(str(x.id) for x in chosen),
                    planned_minutes=sum(x.duration_min for x in chosen),
                    status="planned",
                )
            )
        db.session.commit()
        flash(
            "A constraint-checked session is ready."
            if chosen and result["is_valid"]
            else "No matching routine found. Update your equipment or time preferences.",
            "success" if (chosen and result["is_valid"]) else "error",
        )
        return redirect(url_for("main.workouts"))

    q = Exercise.query
    category = request.args.get("category", "")
    search = request.args.get("q", "")
    difficulty = request.args.get("difficulty", "")
    if category:
        q = q.filter_by(category=category)
    if difficulty:
        q = q.filter_by(difficulty=difficulty)
    if search:
        q = q.filter(Exercise.name.ilike(f"%{search}%"))
    items = q.order_by(Exercise.category, Exercise.name).all()

    logs = (
        WorkoutLog.query.filter_by(user_id=current_user.id)
        .order_by(WorkoutLog.completed_at.desc())
        .limit(15)
        .all()
    )
    plans = (
        WorkoutPlan.query.filter(
            WorkoutPlan.user_id == current_user.id,
            db.or_(WorkoutPlan.week_start == "", WorkoutPlan.week_start.is_(None)),
        )
        .order_by(WorkoutPlan.created_at.desc())
        .limit(5)
        .all()
    )

    all_ex_map = {e.id: e for e in Exercise.query.all()}
    plan_details = []
    for plan in plans:
        exercises_in_plan = [all_ex_map[eid] for eid in plan.id_list if eid in all_ex_map]
        plan_details.append({
            "plan": plan,
            "exercises": exercises_in_plan,
            "completed_set": set(plan.completed_list),
            "skipped_set": set(plan.skipped_list),
        })

    weekly_plan, overload_state = get_or_create_weekly_plan(current_user)
    weekly_data = hydrate_weekly_plan(weekly_plan, current_user)

    favorite_ids = {f.exercise_id for f in UserFavorite.query.filter_by(user_id=current_user.id).all()}
    return render_template(
        "workouts.html",
        exercises=items,
        logs=logs,
        plans=plans,
        plan_details=plan_details,
        weekly_plan=weekly_plan,
        weekly_data=weekly_data,
        overload_state=overload_state,
        favorite_ids=favorite_ids,
    )


@bp.route("/workouts/plan/<int:plan_id>/action", methods=["POST"])
@login_required
def workout_plan_action(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    payload = request.get_json(silent=True) if request.is_json else request.form
    action = (payload.get("action") or "").strip()
    ex_id_raw = payload.get("exercise_id")
    ex_id = int(ex_id_raw) if ex_id_raw is not None and str(ex_id_raw).isdigit() else None
    elapsed_raw = payload.get("elapsed_seconds")
    elapsed = int(elapsed_raw) if elapsed_raw is not None and str(elapsed_raw).isdigit() else None
    rpe_raw = payload.get("rpe", 5)
    try:
        rpe = max(1, min(10, int(rpe_raw)))
    except (TypeError, ValueError):
        rpe = 5

    try:
        state = update_plan_state(
            plan,
            action=action,
            exercise_id=ex_id,
            elapsed_seconds=elapsed,
            rpe=rpe,
            user=current_user,
        )
    except ValueError as exc:
        if request.is_json:
            return jsonify({"error": str(exc)}), 400
        flash(str(exc), "error")
        return redirect(url_for("main.workouts"))

    if request.is_json:
        return jsonify(state)
    flash(f"Workout updated ({state['status'].replace('_', ' ')}, {state['progress_pct']}% complete).", "success")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/log", methods=["POST"])
@login_required
def workout_log():
    try:
        log_workout(
            current_user,
            request.form.get("exercise_name", "Activity"),
            request.form.get("duration", type=int),
            request.form.get("sets", 0, type=int),
            request.form.get("reps", 0, type=int),
            rpe=request.form.get("rpe", 5, type=int) or 5,
            category=request.form.get("category") or None,
        )
    except (ValueError, TypeError):
        flash("Enter a duration from 1 to 600 minutes.", "error")
    else:
        flash("Workout saved. Calorie values are approximate estimates only.", "success")
    return redirect(url_for("main.workouts"))


@bp.route("/favorites/<int:exercise_id>", methods=["POST"])
@login_required
def favorite(exercise_id):
    exercise = Exercise.query.filter_by(id=exercise_id).first_or_404()
    row = UserFavorite.query.filter_by(user_id=current_user.id, exercise_id=exercise.id).first()
    if row:
        db.session.delete(row)
        flash("Removed from favorites.")
    else:
        db.session.add(UserFavorite(user_id=current_user.id, exercise_id=exercise.id))
        flash("Saved to favorites.")
    db.session.commit()
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/generate", methods=["POST"])
@login_required
def weekly_generate():
    get_or_create_weekly_plan(current_user, force_regenerate=True)
    flash("Weekly discrete-math plan regenerated for your profile.", "success")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/<int:plan_id>/toggle", methods=["POST"])
@login_required
def weekly_toggle(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    day_slot = request.form.get("day_slot", type=int)
    exercise_id = request.form.get("exercise_id", type=int)
    try:
        toggle_weekly_item(plan, day_slot, exercise_id, current_user)
        flash("Exercise status updated.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/<int:plan_id>/log-result", methods=["POST"])
@login_required
def weekly_log_result(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    day_slot = request.form.get("day_slot", type=int)
    exercise_id = request.form.get("exercise_id", type=int)
    amt_raw = (request.form.get("amount_done") or "").strip()
    wt_raw = (request.form.get("weight_value") or "").strip().replace(",", ".")
    amount = int(amt_raw) if amt_raw.isdigit() else None
    weight_val = None
    if wt_raw:
        try:
            weight_val = float(wt_raw)
        except ValueError:
            flash("Enter a valid numeric weight.", "error")
            return redirect(url_for("main.workouts"))
    try:
        log_weekly_result(plan, day_slot, exercise_id, current_user, amount_done=amount, weight_value=weight_val)
        flash("Result saved for double progression.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/<int:plan_id>/swap", methods=["POST"])
@login_required
def weekly_swap(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    day_slot = request.form.get("day_slot", type=int)
    exercise_id = request.form.get("exercise_id", type=int)
    try:
        new_name = swap_weekly_item(plan, day_slot, exercise_id, current_user)
        flash(f"Swapped exercise to {new_name} (same equivalence class).", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/<int:plan_id>/feedback", methods=["POST"])
@login_required
def weekly_feedback(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    day_slot = request.form.get("day_slot", type=int)
    feeling = (request.form.get("feeling") or "").strip().lower()
    ws = plan.week_start or current_week_start()
    try:
        save_day_feedback(current_user, ws, day_slot, feeling)
        flash("Feedback recorded for next week's adaptive overload.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("main.workouts"))


@bp.route("/workouts/weekly/<int:plan_id>/reschedule", methods=["POST"])
@login_required
def weekly_reschedule(plan_id):
    plan = WorkoutPlan.query.filter_by(id=plan_id, user_id=current_user.id).first_or_404()
    res = reschedule_weekly_plan(plan)
    flash(res["message"], "success")
    return redirect(url_for("main.workouts"))
