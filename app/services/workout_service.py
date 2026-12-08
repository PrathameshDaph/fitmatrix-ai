from datetime import datetime
from app.models import Exercise, WorkoutLog, WorkoutPlan, WorkoutEnergyEstimate
from app.mathematics.set_theory import analyze_exercise_sets
from app.mathematics.validation_engine import validate_exercises
from app.extensions import db
from app.services.calorie_service import estimate_calories


def _allowed_difficulties(experience):
    exp = (experience or "beginner").lower()
    if exp == "beginner":
        return {"beginner"}
    if exp == "intermediate":
        return {"beginner", "intermediate"}
    return {"beginner", "intermediate", "advanced"}


def generate_workout(user, max_minutes_override=None, focus_category=None):
    """Build a constraint-checked, phase-ordered workout within the user's time & equipment limits."""
    equipment = [x.strip().lower() for x in (user.equipment or "bodyweight").split(",") if x.strip()] or ["bodyweight"]
    difficulty = _allowed_difficulties(user.experience)
    avoid_names = [x.strip() for x in (getattr(user, "avoid_exercises", "") or "").split(",") if x.strip()]
    max_minutes = max(5, min(int(max_minutes_override or user.workout_minutes or 30), 180))
    goal = (user.goal or "general fitness").lower()
    rest_day_required = bool(getattr(user, "rest_day_required", False))
    preferred_cats = {c.strip().lower() for c in (getattr(user, "preferred_categories", "") or "").split(",") if c.strip()}

    all_exercises = Exercise.query.order_by(Exercise.id).all()
    set_info = analyze_exercise_sets(
        all_exercises,
        user_equipment=equipment,
        user_goal=goal,
        allowed_difficulties=difficulty,
        avoid_names=avoid_names,
    )
    eligible_names = set(set_info["eligible"])
    candidates = [e for e in all_exercises if e.name in eligible_names]

    if rest_day_required:
        mobility_only = [e for e in candidates if e.category == "Mobility"]
        if mobility_only:
            candidates = mobility_only

    if focus_category:
        cat_norm = focus_category.strip().lower()
        candidates.sort(key=lambda e: (
            0 if e.category.lower() == cat_norm else 1,
            0 if goal in (e.goal_tags or "").lower() else 1,
            e.duration_min,
            e.id,
        ))
    else:
        candidates.sort(key=lambda e: (
            0 if (preferred_cats and e.category.lower() in preferred_cats) else 1,
            0 if goal in (e.goal_tags or "").lower() else 1,
            e.duration_min,
            e.id,
        ))

    chosen = []
    spent = 0
    for ex in candidates:
        if len(chosen) >= 5:
            break
        if spent + ex.duration_min <= max_minutes:
            chosen.append(ex)
            spent += ex.duration_min

    phase_order = {"warmup": 0, "main": 1, "cooldown": 2}
    chosen.sort(key=lambda e: (phase_order.get((e.phase or "main").lower(), 1), e.id))

    validation = validate_exercises(
        chosen,
        equipment=equipment,
        difficulties=difficulty,
        max_minutes=max_minutes,
        avoid_exercises=avoid_names,
        rest_day_required=rest_day_required,
        require_nonempty=bool(candidates),
    )
    return chosen, validation


def log_workout(user, exercise_name, duration, sets=0, reps=0, source="manual", rpe=5, category=None, plan_id=None):
    if duration is None or duration < 1 or duration > 600:
        raise ValueError("Duration must be between 1 and 600 minutes.")
    rpe_val = max(1, min(10, int(rpe or 5)))
    session_load = round(float(duration) * float(rpe_val), 1)

    matched_ex = Exercise.query.filter(Exercise.name.ilike(exercise_name.strip())).first()
    resolved_cat = category or (matched_ex.category if matched_ex else "General")
    met_val = matched_ex.met_value if matched_ex and matched_ex.met_value else 4.0

    log = WorkoutLog(
        user_id=user.id,
        exercise_name=exercise_name[:100],
        category=resolved_cat[:40],
        duration_min=duration,
        sets=max(0, sets or 0),
        reps=max(0, reps or 0),
        rpe=rpe_val,
        session_load=session_load,
        plan_id=plan_id,
        source=source,
    )
    db.session.add(log)
    db.session.flush()

    if (user.age or 0) >= 18 and user.weight_kg:
        kcal = estimate_calories(duration, met=met_val, weight_kg=user.weight_kg)
        db.session.add(
            WorkoutEnergyEstimate(
                workout_id=log.id,
                estimated_kcal=kcal,
                method=f"App estimate: {met_val:.1f} MET activity; approximate",
            )
        )
    db.session.commit()
    return log


def update_plan_state(plan, action, exercise_id=None, elapsed_seconds=None, rpe=5, user=None):
    """Handle interactive workout execution actions and dynamic progress percentage."""
    ids = plan.id_list
    completed = plan.completed_list
    skipped = plan.skipped_list

    if elapsed_seconds is not None and elapsed_seconds >= 0:
        plan.elapsed_seconds = int(elapsed_seconds)

    if action == "reset":
        plan.status = "planned"
        plan.current_index = 0
        plan.completed_ids = ""
        plan.skipped_ids = ""
        plan.elapsed_seconds = 0
        plan.started_at = None
        plan.finished_at = None
    elif action == "start":
        if plan.status == "completed":
            # Restart cleanly from 0 if the user starts an already-completed plan
            plan.current_index = 0
            plan.completed_ids = ""
            plan.skipped_ids = ""
            plan.elapsed_seconds = 0
            plan.finished_at = None
            plan.started_at = datetime.utcnow()
        elif not plan.started_at:
            plan.started_at = datetime.utcnow()
        plan.status = "in_progress"
    elif action == "pause":
        plan.status = "paused"
    elif action == "resume":
        plan.status = "in_progress"
        if not plan.started_at:
            plan.started_at = datetime.utcnow()
    elif action == "complete_exercise" and exercise_id in ids:
        newly_completed = exercise_id not in completed
        if newly_completed:
            completed.append(exercise_id)
        if exercise_id in skipped:
            skipped.remove(exercise_id)
        plan.completed_ids = ",".join(str(x) for x in completed)
        plan.skipped_ids = ",".join(str(x) for x in skipped)
        plan.status = "in_progress"
        if not plan.started_at:
            plan.started_at = datetime.utcnow()

        done_set = set(completed) | set(skipped)
        next_idx = len(ids)
        for i, eid in enumerate(ids):
            if eid not in done_set:
                next_idx = i
                break
        plan.current_index = next_idx

        if newly_completed:
            ex = db.session.get(Exercise, exercise_id)
            if ex and user:
                log_workout(
                    user,
                    ex.name,
                    ex.duration_min,
                    sets=ex.default_sets or 3,
                    reps=0,
                    source="guided_plan",
                    rpe=rpe,
                    category=ex.category,
                    plan_id=plan.id,
                )
        if len(done_set) >= len(ids) and ids:
            plan.status = "completed"
            plan.finished_at = datetime.utcnow()
    elif action == "skip_exercise" and exercise_id in ids:
        if exercise_id not in skipped and exercise_id not in completed:
            skipped.append(exercise_id)
        plan.skipped_ids = ",".join(str(x) for x in skipped)
        plan.status = "in_progress"
        done_set = set(completed) | set(skipped)
        next_idx = len(ids)
        for i, eid in enumerate(ids):
            if eid not in done_set:
                next_idx = i
                break
        plan.current_index = next_idx
        if len(done_set) >= len(ids) and ids:
            plan.status = "completed"
            plan.finished_at = datetime.utcnow()
    elif action == "finish":
        plan.status = "completed"
        plan.finished_at = datetime.utcnow()
    else:
        raise ValueError("Unsupported workout plan action.")

    db.session.commit()
    return {
        "plan_id": plan.id,
        "status": plan.status,
        "progress_pct": plan.progress_pct,
        "current_index": plan.current_index,
        "completed_ids": plan.completed_list,
        "skipped_ids": plan.skipped_list,
        "elapsed_seconds": plan.elapsed_seconds or 0,
    }
