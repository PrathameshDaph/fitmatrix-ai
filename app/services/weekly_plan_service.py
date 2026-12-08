"""Weekly multi-day discrete-math workout plan, adaptive overload, swap, reschedule & double progression."""

import json
from datetime import datetime, timedelta
from app.extensions import db
from app.models import Exercise, WorkoutPlan, WorkoutLog, WorkoutFeedback
from app.mathematics.knapsack import knapsack_01
from app.mathematics.graph_theory import (
    MUSCLE_GROUPS,
    MUSCLE_CONFLICTS,
    schedule_groups,
    reschedule_sessions,
)
from app.mathematics.logic_engine import (
    is_excluded_by_safety,
    valuation_for,
    excluded_exercise_ids,
)
from app.mathematics.recurrence import (
    overload_closed_form,
    multipliers_from_feedback,
    step_sum,
    adaptive_induction_proof,
    suggest_next_weight,
)
from app.mathematics.relations import swap_options
from app.mathematics.counting import count_weekly_plans
from app.services.exercise_catalog import (
    WARMUP_MOVES,
    COOLDOWN_MOVES,
    WARMUP_SECONDS,
    COOLDOWN_SECONDS,
)
from app.services.workout_service import log_workout


ROUTINE_MINUTES = 5
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
WEEKDAY_PATTERN = {
    1: [0],
    2: [0, 3],
    3: [0, 2, 4],
    4: [0, 1, 3, 4],
    5: [0, 1, 2, 3, 4],
    6: [0, 1, 2, 3, 4, 5],
    7: [0, 1, 2, 3, 4, 5, 6],
}
WEIGHT_STEP = {"kg": 2, "lb": 5}
KG_PER_LB = 0.45359237


def to_kg(value, unit):
    if value is None:
        return None
    return round(value * KG_PER_LB, 2) if unit == "lb" else round(float(value), 2)


def from_kg(kg, unit):
    if kg is None:
        return None
    if unit == "lb":
        return round(float(kg) / KG_PER_LB, 1)
    return round(float(kg), 1)


def monday_of(day_date):
    return day_date - timedelta(days=day_date.weekday())


def current_week_start(today=None):
    d = today or datetime.utcnow().date()
    return monday_of(d).isoformat()


def user_level(user):
    exp = (getattr(user, "experience", None) or "beginner").lower()
    return "beginner" if exp == "beginner" else "some_experience"


def user_limitations(user):
    raw = getattr(user, "limitations", "") or ""
    return [x.strip().lower() for x in raw.split(",") if x.strip()]


def user_style(user):
    style = (getattr(user, "workout_style", None) or "").strip().lower()
    if style in {"gym", "strength", "yoga"}:
        return style
    eq = (getattr(user, "equipment", None) or "").lower()
    if "gym" in eq:
        return "gym"
    if (getattr(user, "goal", None) or "").lower() in {"mobility", "flexibility"}:
        return "yoga"
    return "strength"


def user_equipment_tokens(user):
    raw = (getattr(user, "equipment", None) or "bodyweight").lower()
    tokens = {x.strip() for x in raw.split(",") if x.strip()}
    tokens.add("bodyweight")
    style = user_style(user)
    if style == "yoga":
        return {"bodyweight", "mat", "none"}
    if "gym" in tokens or style == "gym":
        return {"bodyweight", "mat", "none", "dumbbell", "dumbbells", "band", "resistance_band", "pull_up_bar", "barbell", "gym"}
    # Normalize singular/plural synonyms
    if "dumbbells" in tokens:
        tokens.add("dumbbell")
    if "dumbbell" in tokens:
        tokens.add("dumbbells")
    if "resistance_band" in tokens:
        tokens.add("band")
    if "band" in tokens:
        tokens.add("resistance_band")
    tokens.add("none")
    return tokens


def build_safe_routine(moves, level, limitations, target_seconds):
    """Filter warm-up/cool-down moves via propositional logic safety rules."""
    out = []
    total = 0
    for m in moves:
        v = valuation_for(level, limitations, m)
        if is_excluded_by_safety(v):
            continue
        if total + m["seconds"] > target_seconds:
            continue
        out.append(m)
        total += m["seconds"]
    return out


def routines_for_user(user):
    lvl = user_level(user)
    lims = user_limitations(user)
    return {
        "warmup": build_safe_routine(WARMUP_MOVES, lvl, lims, WARMUP_SECONDS),
        "cooldown": build_safe_routine(COOLDOWN_MOVES, lvl, lims, COOLDOWN_SECONDS),
        "warmup_seconds": WARMUP_SECONDS,
        "cooldown_seconds": COOLDOWN_SECONDS,
    }


def fits_style(ex, style):
    ex_style = (getattr(ex, "style", None) or "strength").lower()
    if style == "yoga":
        return ex_style == "yoga"
    return ex_style != "yoga"


def usable_for_user(user, all_exercises=None):
    """Set theory (equipment ∩ requirements) minus logic-excluded safety/avoided exercises."""
    all_ex = all_exercises if all_exercises is not None else Exercise.query.order_by(Exercise.id).all()
    style = user_style(user)
    eq_set = user_equipment_tokens(user)
    lvl = user_level(user)
    lims = user_limitations(user)
    avoid = {a.strip().lower() for a in (getattr(user, "avoid_exercises", "") or "").split(",") if a.strip()}
    rest_req = bool(getattr(user, "rest_day_required", False))

    in_style = [e for e in all_ex if fits_style(e, style)]
    if rest_req:
        mob = [e for e in in_style if e.category == "Mobility"]
        if mob:
            in_style = mob

    excluded_ids = excluded_exercise_ids(in_style, lvl, lims)
    usable = []
    for e in in_style:
        if e.id in excluded_ids:
            continue
        if e.name.lower() in avoid:
            continue
        req = {t.strip().lower() for t in (e.equipment or "bodyweight").split(",") if t.strip()}
        if not req or req.issubset(eq_set):
            usable.append(e)
    return usable


def get_overload_state(user, week_start=None):
    """Compute adaptive overload multipliers and S(n) from past WorkoutFeedback."""
    ws = week_start or current_week_start()
    ws_date = datetime.strptime(ws, "%Y-%m-%d").date()

    first_plan = (
        WorkoutPlan.query.filter(
            WorkoutPlan.user_id == user.id,
            WorkoutPlan.week_start != "",
            WorkoutPlan.week_start.isnot(None),
        )
        .order_by(WorkoutPlan.week_start.asc())
        .first()
    )
    first_ws = first_plan.week_start if first_plan and first_plan.week_start else ws
    first_date = datetime.strptime(first_ws, "%Y-%m-%d").date()
    week_index = max(0, (ws_date - first_date).days // 7)

    fb_rows = (
        WorkoutFeedback.query.filter(
            WorkoutFeedback.user_id == user.id,
            WorkoutFeedback.week_start < ws,
        )
        .all()
    )
    feelings_by_week = [[] for _ in range(max(1, week_index))]
    for r in fb_rows:
        try:
            r_date = datetime.strptime(r.week_start, "%Y-%m-%d").date()
        except ValueError:
            continue
        idx = (r_date - first_date).days // 7
        if 0 <= idx < len(feelings_by_week):
            feelings_by_week[idx].append(r.feeling)

    mults = multipliers_from_feedback(feelings_by_week, week_index)
    steps = step_sum(mults)
    return {
        "week_index": week_index,
        "multipliers": mults,
        "steps": steps,
        "proof": adaptive_induction_proof(10, 1, mults),
    }


def target_for_exercise(ex, user, steps):
    """Recurrence W(n) = W(0) + d·S(n) tailored to exercise unit and workout style."""
    lvl = user_level(user)
    goal = (getattr(user, "goal", None) or "general fitness").lower()
    unit = getattr(ex, "unit", None) or ("minutes" if ex.category == "Cardio" else "reps")
    ex_style = getattr(ex, "style", None) or "strength"

    if unit == "minutes":
        return {"sets": 1, "reps": ex.duration_min or 5, "unit": "minutes"}
    if ex_style == "yoga":
        w0 = 30 if lvl == "beginner" else 45
        return {"sets": 1, "reps": min(overload_closed_form(w0, 5, steps), 90), "unit": "seconds"}
    sets = 2 if lvl == "beginner" else 3
    if unit == "seconds":
        w0 = 20 if lvl == "beginner" else 30
        return {"sets": sets, "reps": min(overload_closed_form(w0, 5, steps), 60), "unit": "seconds"}
    w0 = 12 if goal in {"lose_weight", "cardio", "endurance"} else (8 if goal in {"build_strength", "strength"} else 10)
    return {"sets": sets, "reps": min(overload_closed_form(w0, 1, steps), w0 + 6), "unit": "reps"}


def describe_target(sets, reps, unit):
    if unit == "minutes":
        return f"{reps} min"
    if unit == "seconds":
        return f"Hold {reps}s" if sets == 1 else f"{sets} × {reps}s"
    return f"{sets} × {reps} reps"


def _best_of(exercises):
    return sorted(
        exercises,
        key=lambda e: (-(getattr(e, "benefit", 5) or 5), e.duration_min or 5, e.name),
    )[0]


def generate_weekly_schedule(user, steps=0, all_exercises=None):
    """Wire Set Theory + Logic + Graph Colouring + 0/1 Knapsack + Recurrence into a multi-day weekly plan."""
    usable = usable_for_user(user, all_exercises=all_exercises)
    style = user_style(user)
    groups = [g for g in MUSCLE_GROUPS if any(e.muscle_group.lower() == g for e in usable)]
    if not groups and usable:
        groups = sorted({e.muscle_group.lower() for e in usable})

    requested_days = max(1, min(7, int(getattr(user, "workout_frequency", None) or 3)))
    days_used = min(requested_days, len(groups))
    if days_used == 0:
        return {"days": [], "days_used": 0, "weekly_plan_combinations": 0, "clashes": {"same_day": 0, "consecutive": 0}}

    conflicts = [] if style == "yoga" else [(a, b) for a, b in MUSCLE_CONFLICTS if a in groups and b in groups]
    sched = schedule_groups(groups, conflicts, days_used)

    minutes = max(10, min(180, int(getattr(user, "workout_minutes", None) or 30)))
    capacity = max(4, minutes - ROUTINE_MINUTES)
    pattern = WEEKDAY_PATTERN.get(days_used, WEEKDAY_PATTERN[7])

    days = []
    day_pools = []
    for slot, day_groups in enumerate(sched["groups"]):
        candidates = [e for e in usable if e.muscle_group.lower() in day_groups]
        if not candidates:
            continue
        reserved = []
        for g in day_groups:
            g_cands = [e for e in candidates if e.muscle_group.lower() == g]
            if g_cands:
                reserved.append(_best_of(g_cands))
        reserved_ids = {e.id for e in reserved}
        reserved_min = sum(e.duration_min or 5 for e in reserved)

        def to_item(e):
            return {"id": e.id, "weight": int(e.duration_min or 5), "value": int(getattr(e, "benefit", 5) or 5)}

        if reserved_min <= capacity:
            rest_cands = [e for e in candidates if e.id not in reserved_ids]
            extra = knapsack_01([to_item(e) for e in rest_cands], capacity - reserved_min)
            chosen_ids = [e.id for e in reserved] + extra["chosen_ids"]
        else:
            chosen_ids = knapsack_01([to_item(e) for e in reserved], capacity)["chosen_ids"]

        by_id = {e.id: e for e in candidates}
        chosen = sorted(
            [by_id[eid] for eid in chosen_ids if eid in by_id],
            key=lambda e: (-(getattr(e, "benefit", 5) or 5), e.name),
        )
        day_pools.append({"available": len(candidates), "picks": len(chosen)})
        items = []
        for e in chosen:
            tgt = target_for_exercise(e, user, steps)
            items.append({
                "exercise_id": e.id,
                "name": e.name,
                "muscle_group": e.muscle_group,
                "equipment": e.equipment,
                "duration_min": e.duration_min or 5,
                "benefit": getattr(e, "benefit", 5) or 5,
                "sets": tgt["sets"],
                "reps": tgt["reps"],
                "unit": tgt["unit"],
                "target_text": describe_target(tgt["sets"], tgt["reps"], tgt["unit"]),
                "done": False,
            })
        days.append({
            "slot": slot,
            "weekday": pattern[slot] if slot < len(pattern) else slot % 7,
            "groups": list(day_groups),
            "items": items,
            "total_min": sum(e.duration_min or 5 for e in chosen),
            "benefit": sum(getattr(e, "benefit", 5) or 5 for e in chosen),
        })

    # Fill spare time from non-conflicting muscle groups
    def has_conflict(a, b):
        return any((x == a and y == b) or (x == b and y == a) for x, y in conflicts)

    for day in days:
        spare = capacity - day["total_min"]
        if spare <= 0:
            continue
        near_groups = {
            g
            for d in days
            if abs(d["slot"] - day["slot"]) <= 1
            for g in d["groups"]
        }
        eligible = [
            e for e in usable
            if e.muscle_group.lower() not in near_groups
            and not any(has_conflict(g, e.muscle_group.lower()) for g in near_groups)
        ]
        if not eligible:
            continue
        group_val = {}
        for e in eligible:
            g = e.muscle_group.lower()
            group_val[g] = group_val.get(g, 0) + (getattr(e, "benefit", 5) or 5)
        taken_groups = []
        for g in sorted(group_val.keys(), key=lambda x: (-group_val[x], x)):
            if not any(has_conflict(t, g) for t in taken_groups):
                taken_groups.append(g)
        extras = [e for e in eligible if e.muscle_group.lower() in taken_groups]
        pick = knapsack_01(
            [{"id": e.id, "weight": int(e.duration_min or 5), "value": int(getattr(e, "benefit", 5) or 5)} for e in extras],
            spare,
        )
        if not pick["chosen_ids"]:
            continue
        by_id = {e.id: e for e in extras}
        for eid in pick["chosen_ids"]:
            e = by_id.get(eid)
            if not e:
                continue
            tgt = target_for_exercise(e, user, steps)
            day["items"].append({
                "exercise_id": e.id,
                "name": e.name,
                "muscle_group": e.muscle_group,
                "equipment": e.equipment,
                "duration_min": e.duration_min or 5,
                "benefit": getattr(e, "benefit", 5) or 5,
                "sets": tgt["sets"],
                "reps": tgt["reps"],
                "unit": tgt["unit"],
                "target_text": describe_target(tgt["sets"], tgt["reps"], tgt["unit"]),
                "done": False,
            })
            if e.muscle_group.lower() not in day["groups"]:
                day["groups"].append(e.muscle_group.lower())
        day["total_min"] = sum(it["duration_min"] for it in day["items"])
        day["benefit"] = sum(it["benefit"] for it in day["items"])

    return {
        "days": days,
        "days_used": len(days),
        "weekly_plan_combinations": count_weekly_plans(day_pools) if day_pools else 0,
        "clashes": {
            "same_day": sched["same_day_clashes"],
            "consecutive": sched["consecutive_clashes"],
        },
    }


def get_or_create_weekly_plan(user, force_regenerate=False):
    """Return the current week's WorkoutPlan (creating/generating if absent or forced)."""
    ws = current_week_start()
    plan = (
        WorkoutPlan.query.filter_by(user_id=user.id, week_start=ws)
        .order_by(WorkoutPlan.id.desc())
        .first()
    )
    overload = get_overload_state(user, ws)

    if plan is None or force_regenerate or not plan.schedule_json:
        gen = generate_weekly_schedule(user, steps=overload["steps"])
        all_ids = [str(it["exercise_id"]) for d in gen["days"] for it in d["items"]]
        total_min = sum(d["total_min"] for d in gen["days"])
        style = user_style(user).title()
        title = f"{style} Weekly Plan ({ws})"
        if plan is None:
            plan = WorkoutPlan(
                user_id=user.id,
                week_start=ws,
                title=title,
                goal=user.goal or "general fitness",
                exercise_ids=",".join(all_ids),
                planned_minutes=total_min or (user.workout_minutes or 30),
                status="planned",
                schedule_json=json.dumps(gen),
            )
            db.session.add(plan)
        else:
            plan.title = title
            plan.goal = user.goal or "general fitness"
            plan.exercise_ids = ",".join(all_ids)
            plan.planned_minutes = total_min or (user.workout_minutes or 30)
            plan.schedule_json = json.dumps(gen)
            plan.completed_ids = ""
            plan.skipped_ids = ""
            plan.status = "planned"
        db.session.commit()

    return plan, overload


def hydrate_weekly_plan(plan, user):
    """Attach feedback, personal-best weight suggestions, routines, and weekday names to schedule."""
    data = json.loads(plan.schedule_json or '{"days": []}')
    days = data.get("days", [])
    ws = plan.week_start or current_week_start()
    fb_map = {
        f.day_slot: f.feeling
        for f in WorkoutFeedback.query.filter_by(user_id=user.id, week_start=ws).all()
    }
    units = getattr(user, "weight_unit", None) or "kg"
    ex_map = {e.id: e for e in Exercise.query.all()}

    # Preload recent logged results per exercise name for double-progression suggestions
    recent_logs = (
        WorkoutLog.query.filter_by(user_id=user.id)
        .order_by(WorkoutLog.completed_at.desc())
        .limit(300)
        .all()
    )
    last_weighted = {}
    for lg in recent_logs:
        key = lg.exercise_name.lower()
        if key not in last_weighted and lg.weight_kg is not None:
            last_weighted[key] = lg

    for d in days:
        wd = d.get("weekday", d["slot"] % 7)
        d["weekday_name"] = WEEKDAYS[wd] if 0 <= wd < 7 else f"Day {d['slot'] + 1}"
        d["feeling"] = fb_map.get(d["slot"])
        d["all_done"] = bool(d["items"]) and all(it.get("done") for it in d["items"])
        for it in d["items"]:
            ex = ex_map.get(it["exercise_id"])
            eq = (it.get("equipment") or "").lower()
            is_weighted = (it.get("unit") == "reps") and any(tok in eq for tok in ("dumbbell", "gym", "barbell"))
            it["is_weighted"] = is_weighted
            it["how_to"] = ex.instructions if ex else ""
            it["suggested_weight"] = None
            if is_weighted:
                prev = last_weighted.get(it["name"].lower())
                if prev and prev.weight_kg is not None:
                    lw = from_kg(prev.weight_kg, units)
                    it["suggested_weight"] = suggest_next_weight(
                        lw,
                        prev.amount_done,
                        prev.target_amount or it.get("reps"),
                        WEIGHT_STEP.get(units, 2),
                    )
    days.sort(key=lambda d: (d.get("weekday", 0), d["slot"]))
    data["days"] = days
    data["units"] = units
    data["routines"] = routines_for_user(user)
    data["style"] = user_style(user)
    data["rest_seconds"] = 60 if user_level(user) == "beginner" else 90
    return data


def toggle_weekly_item(plan, day_slot, exercise_id, user, amount_done=None, weight_value=None):
    """Toggle completion of an exercise in a weekly plan day and record/remove WorkoutLog."""
    data = json.loads(plan.schedule_json or '{"days": []}')
    target_item = None
    for d in data.get("days", []):
        if d["slot"] == day_slot:
            for it in d["items"]:
                if it["exercise_id"] == exercise_id:
                    target_item = it
                    break
    if not target_item:
        raise ValueError("Exercise not found in that training day.")

    now_done = not bool(target_item.get("done"))
    target_item["done"] = now_done

    units = getattr(user, "weight_unit", None) or "kg"
    if now_done:
        if amount_done is not None:
            target_item["amount_done"] = int(amount_done)
        if weight_value is not None:
            target_item["weight_display"] = round(float(weight_value), 1)
        log = log_workout(
            user,
            target_item["name"],
            int(target_item.get("duration_min") or 5),
            sets=int(target_item.get("sets") or 1),
            reps=int(amount_done if amount_done is not None else (target_item.get("reps") or 0)),
            source="weekly_plan",
            rpe=5,
            plan_id=plan.id,
        )
        log.amount_done = int(amount_done) if amount_done is not None else None
        log.target_amount = int(target_item.get("reps") or 0) or None
        log.weight_kg = to_kg(weight_value, units) if weight_value is not None else None
        db.session.commit()
    else:
        existing_log = (
            WorkoutLog.query.filter_by(user_id=user.id, plan_id=plan.id, exercise_name=target_item["name"])
            .order_by(WorkoutLog.id.desc())
            .first()
        )
        if existing_log:
            db.session.delete(existing_log)

    completed = [str(it["exercise_id"]) for d in data["days"] for it in d["items"] if it.get("done")]
    plan.completed_ids = ",".join(completed)
    total_items = sum(len(d["items"]) for d in data["days"])
    if total_items and len(completed) >= total_items:
        plan.status = "completed"
        plan.finished_at = datetime.utcnow()
    elif completed:
        plan.status = "in_progress"
    else:
        plan.status = "planned"

    plan.schedule_json = json.dumps(data)
    db.session.commit()
    return data


def log_weekly_result(plan, day_slot, exercise_id, user, amount_done=None, weight_value=None):
    """Save or update actual reps/seconds/minutes and lifted weight on a weekly plan item."""
    if amount_done is not None and (amount_done < 1 or amount_done > 1000):
        raise ValueError("Enter a whole number from 1 to 1000.")
    if weight_value is not None and (weight_value <= 0 or weight_value > 500):
        raise ValueError("Enter a weight above 0 and at most 500.")

    data = json.loads(plan.schedule_json or '{"days": []}')
    target_item = None
    for d in data.get("days", []):
        if d["slot"] == day_slot:
            for it in d["items"]:
                if it["exercise_id"] == exercise_id:
                    target_item = it
                    break
    if not target_item:
        raise ValueError("Exercise not found in that training day.")

    units = getattr(user, "weight_unit", None) or "kg"
    if not target_item.get("done"):
        return toggle_weekly_item(plan, day_slot, exercise_id, user, amount_done=amount_done, weight_value=weight_value)

    if amount_done is not None:
        target_item["amount_done"] = int(amount_done)
    if weight_value is not None:
        target_item["weight_display"] = round(float(weight_value), 1)
    plan.schedule_json = json.dumps(data)

    log = (
        WorkoutLog.query.filter_by(user_id=user.id, plan_id=plan.id, exercise_name=target_item["name"])
        .order_by(WorkoutLog.id.desc())
        .first()
    )
    if log:
        if amount_done is not None:
            log.amount_done = int(amount_done)
            log.reps = int(amount_done)
        if weight_value is not None:
            log.weight_kg = to_kg(weight_value, units)
    db.session.commit()
    return data


def swap_weekly_item(plan, day_slot, exercise_id, user):
    """Swap an unfinished exercise with an equivalent usable exercise fitting the time limit."""
    data = json.loads(plan.schedule_json or '{"days": []}')
    target_day = next((d for d in data.get("days", []) if d["slot"] == day_slot), None)
    if not target_day:
        raise ValueError("Training day not found.")
    idx = next((i for i, it in enumerate(target_day["items"]) if it["exercise_id"] == exercise_id), None)
    if idx is None:
        raise ValueError("Exercise not found.")
    if target_day["items"][idx].get("done"):
        raise ValueError("Undo completion before swapping this exercise.")

    current_ex = db.session.get(Exercise, exercise_id)
    if not current_ex:
        raise ValueError("Exercise not found in library.")

    usable = usable_for_user(user)
    today_ids = {it["exercise_id"] for it in target_day["items"]}
    today_min = sum(it["duration_min"] for it in target_day["items"])
    capacity = max(4, (user.workout_minutes or 30) - ROUTINE_MINUTES)

    candidates = [
        o for o in swap_options(current_ex, usable)
        if o.id not in today_ids
        and (today_min - (current_ex.duration_min or 5) + (o.duration_min or 5)) <= capacity
    ]
    if not candidates:
        raise ValueError("No similar exercise fits your equipment, safety limits, and time.")

    replacement = sorted(candidates, key=lambda o: (-(getattr(o, "benefit", 5) or 5), o.name))[0]
    overload = get_overload_state(user, plan.week_start or current_week_start())
    tgt = target_for_exercise(replacement, user, overload["steps"])

    target_day["items"][idx] = {
        "exercise_id": replacement.id,
        "name": replacement.name,
        "muscle_group": replacement.muscle_group,
        "equipment": replacement.equipment,
        "duration_min": replacement.duration_min or 5,
        "benefit": getattr(replacement, "benefit", 5) or 5,
        "sets": tgt["sets"],
        "reps": tgt["reps"],
        "unit": tgt["unit"],
        "target_text": describe_target(tgt["sets"], tgt["reps"], tgt["unit"]),
        "done": False,
    }
    target_day["total_min"] = sum(it["duration_min"] for it in target_day["items"])
    target_day["benefit"] = sum(it["benefit"] for it in target_day["items"])
    plan.exercise_ids = ",".join(str(it["exercise_id"]) for d in data["days"] for it in d["items"])
    plan.planned_minutes = sum(d["total_min"] for d in data["days"])
    plan.schedule_json = json.dumps(data)
    db.session.commit()
    return replacement.name


def save_day_feedback(user, week_start, day_slot, feeling):
    if feeling not in {"easy", "right", "hard"}:
        raise ValueError("Feeling must be easy, right, or hard.")
    row = WorkoutFeedback.query.filter_by(user_id=user.id, week_start=week_start, day_slot=day_slot).first()
    if row:
        row.feeling = feeling
    else:
        db.session.add(WorkoutFeedback(user_id=user.id, week_start=week_start, day_slot=day_slot, feeling=feeling))
    db.session.commit()


def reschedule_weekly_plan(plan, today_weekday=None):
    """Use pre-coloured graph colouring to reschedule missed unstarted days onto remaining weekdays."""
    data = json.loads(plan.schedule_json or '{"days": []}')
    days = data.get("days", [])
    if today_weekday is None:
        today_weekday = datetime.utcnow().weekday()

    missed = [d["slot"] for d in days if not any(it.get("done") for it in d["items"]) and d["weekday"] < today_weekday]
    if not missed:
        return {"missed": [], "moved": [], "no_room": [], "consecutive_clashes": 0, "message": "Nothing was missed, so your plan stays as it is."}

    sessions = []
    for d in days:
        started = any(it.get("done") for it in d["items"])
        sessions.append({
            "id": str(d["slot"]),
            "groups": list({g.lower() for g in d.get("groups", [])}),
            "fixed_day": d["weekday"] if started else None,
            "preferred_day": today_weekday if d["slot"] in missed else d["weekday"],
            "keep_weight": 1 if d["slot"] in missed else 2,
        })

    available = list(range(today_weekday, 7))
    res = reschedule_sessions(sessions, available)
    moved = []
    no_room = []
    for d in days:
        new_wd = res["day_of"].get(str(d["slot"]))
        if new_wd is None:
            no_room.append(d["slot"])
        else:
            if new_wd != d["weekday"]:
                moved.append(d["slot"])
                d["weekday"] = new_wd

    plan.schedule_json = json.dumps(data)
    db.session.commit()

    placed = len(missed) - len(no_room)
    if not no_room:
        msg = f"Rescheduled {placed} missed session(s) into the rest of this week."
    else:
        msg = f"Moved {placed} missed session(s); no free day remained for {len(no_room)} session(s)."
    return {
        "missed": missed,
        "moved": moved,
        "no_room": no_room,
        "consecutive_clashes": res["consecutive_clashes"],
        "message": msg,
    }
