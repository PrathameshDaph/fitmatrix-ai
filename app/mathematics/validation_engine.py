from datetime import datetime, timezone
from app.mathematics.logic_engine import eligible


def validate_exercises(
    exercises,
    equipment,
    difficulties=None,
    max_minutes=None,
    avoid_exercises=None,
    rest_day_required=False,
    require_nonempty=False,
):
    """Central deterministic logic validator producing PASS/FAIL checks with explanations."""
    difficulties_set = {d.strip().lower() for d in (difficulties or {"beginner", "intermediate", "advanced"})}
    equipment_set = {e.strip().lower() for e in (equipment or []) if e and e.strip()}
    avoid_set = {a.strip().lower() for a in (avoid_exercises or []) if a and a.strip()}

    passed = []
    failed = []
    checks = []
    total = 0

    # 1. Plan completeness
    if require_nonempty and not exercises:
        msg = "Workout plan is empty: no exercises selected."
        failed.append(msg)
        checks.append({"rule": "Plan completeness", "status": "FAIL", "detail": msg})
    else:
        msg = f"Plan contains {len(exercises)} exercise(s)."
        passed.append(msg)
        checks.append({"rule": "Plan completeness", "status": "PASS", "detail": msg})

    # 2. Equipment, difficulty, and avoid-list eligibility per exercise
    equip_ok = True
    diff_ok = True
    avoid_ok = True
    for exercise in exercises:
        total += exercise.duration_min or 0
        ex_equip = (exercise.equipment or "none").lower()
        ex_diff = (exercise.difficulty or "beginner").lower()
        if ex_equip not in equipment_set and ex_equip != "none":
            equip_ok = False
            msg = f"{exercise.name}: requires '{ex_equip}' which is not in available equipment"
            failed.append(msg)
        if ex_diff not in difficulties_set:
            diff_ok = False
            msg = f"{exercise.name}: difficulty '{ex_diff}' exceeds allowed levels {sorted(difficulties_set)}"
            failed.append(msg)
        if exercise.name.lower() in avoid_set:
            avoid_ok = False
            msg = f"{exercise.name}: appears in your avoided exercises list"
            failed.append(msg)
        if eligible(exercise, equipment_set, difficulties_set) and exercise.name.lower() not in avoid_set:
            passed.append(f"{exercise.name}: equipment and difficulty constraints satisfied")

    checks.append({
        "rule": "Equipment compatibility",
        "status": "PASS" if equip_ok else "FAIL",
        "detail": "All exercises match available equipment." if equip_ok else "One or more exercises require unavailable equipment.",
    })
    checks.append({
        "rule": "Difficulty level",
        "status": "PASS" if diff_ok else "FAIL",
        "detail": f"All exercises match allowed levels ({', '.join(sorted(difficulties_set))})." if diff_ok else "One or more exercises exceed selected difficulty.",
    })
    checks.append({
        "rule": "Avoided exercises exclusion",
        "status": "PASS" if avoid_ok else "FAIL",
        "detail": "No avoided exercises are included." if avoid_ok else "Plan includes an exercise marked to avoid.",
    })

    # 3. Available workout duration
    if max_minutes is not None and total > max_minutes:
        msg = f"Planned duration ({total} min) exceeds available time ({max_minutes} min)"
        failed.append(msg)
        checks.append({"rule": "Duration limit", "status": "FAIL", "detail": msg})
    else:
        msg = f"Planned duration ({total} min) is within the selected limit" + (f" ({max_minutes} min)." if max_minutes is not None else ".")
        passed.append(msg)
        checks.append({"rule": "Duration limit", "status": "PASS", "detail": msg})

    # 4. Recovery & rest-day constraint
    has_only_recovery = all((e.category == "Mobility") for e in exercises) if exercises else True
    if rest_day_required and exercises and not has_only_recovery:
        msg = "Rest-day flag is active: high-load or non-mobility sessions are blocked in favor of rest/mobility."
        failed.append(msg)
        checks.append({"rule": "Recovery & rest-day constraint", "status": "FAIL", "detail": msg})
    else:
        msg = "Recovery / rest-day constraint satisfied."
        passed.append(msg)
        checks.append({"rule": "Recovery & rest-day constraint", "status": "PASS", "detail": msg})

    is_valid = not failed
    return {
        "is_valid": is_valid,
        "failed_conditions": failed,
        "passed_conditions": passed,
        "checks": checks,
        "total_minutes": total,
        "explanation": (
            "All deterministic eligibility checks passed."
            if is_valid
            else "The recommendation was rejected because one or more constraints failed."
        ),
        "validation_timestamp": datetime.now(timezone.utc).isoformat(),
    }


def validate_milestone_change(milestone, complete):
    if complete and milestone.prerequisite_id:
        from app.extensions import db
        from app.models.roadmap import RoadmapMilestone
        prerequisite = db.session.get(RoadmapMilestone, milestone.prerequisite_id)
        if prerequisite and not prerequisite.completed:
            return {
                "is_valid": False,
                "failed_conditions": ["Complete the prerequisite milestone first."],
                "passed_conditions": [],
                "checks": [{"rule": "Roadmap prerequisite order", "status": "FAIL", "detail": "Complete the prerequisite milestone first."}],
                "explanation": "Roadmap order is enforced.",
                "validation_timestamp": datetime.now(timezone.utc).isoformat(),
            }
    return {
        "is_valid": True,
        "failed_conditions": [],
        "passed_conditions": ["Roadmap prerequisite constraints satisfied."],
        "checks": [{"rule": "Roadmap prerequisite order", "status": "PASS", "detail": "Prerequisite constraints satisfied."}],
        "explanation": "Change accepted.",
        "validation_timestamp": datetime.now(timezone.utc).isoformat(),
    }
