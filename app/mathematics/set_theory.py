from itertools import chain, combinations


def union(a, b):
    return set(a) | set(b)


def intersection(a, b):
    return set(a) & set(b)


def difference(a, b):
    return set(a) - set(b)


def symmetric_difference(a, b):
    return set(a) ^ set(b)


def cardinality(items):
    return len(set(items))


def power_set(items):
    values = list(items)
    if len(values) > 20:
        raise ValueError("Power set is limited to 20 items.")
    return [set(c) for c in chain.from_iterable(combinations(values, r) for r in range(len(values) + 1))]


def inclusion_exclusion(a, b):
    return len(set(a)) + len(set(b)) - len(set(a) & set(b))


def classify_user(user):
    return {
        "age_group": user.age_group,
        "experience": user.experience or "beginner",
        "goal": user.goal or "general fitness",
    }


def exercise_eligibility(exercises, equipment, goal=None):
    equipment_set = {x.strip().lower() for x in equipment if x and x.strip()}
    goal_norm = (goal or "").strip().lower()
    return [
        e for e in exercises
        if (e.equipment.lower() in equipment_set or e.equipment.lower() == "none")
        and (not goal_norm or goal_norm in (e.goal_tags or "").lower())
    ]


def analyze_exercise_sets(
    exercises,
    user_equipment,
    user_goal="",
    allowed_difficulties=None,
    avoid_names=None,
    plan_a_names=None,
    plan_b_names=None,
):
    """Compute real fitness set-theory operations and human-readable eligibility explanations."""
    equipment_set = {x.strip().lower() for x in (user_equipment or []) if x and x.strip()}
    if not equipment_set:
        equipment_set = {"bodyweight"}
    diff_set = {d.strip().lower() for d in (allowed_difficulties or {"beginner", "intermediate", "advanced"})}
    avoid_set = {a.strip().lower() for a in (avoid_names or []) if a and a.strip()}
    goal_norm = (user_goal or "").strip().lower()

    all_names = {e.name for e in exercises}
    equip_ok = {e.name for e in exercises if e.equipment.lower() in equipment_set or e.equipment.lower() == "none"}
    diff_ok = {e.name for e in exercises if e.difficulty.lower() in diff_set}
    goal_ok = {e.name for e in exercises if not goal_norm or goal_norm in (e.goal_tags or "").lower()}
    avoid_matched = {e.name for e in exercises if e.name.lower() in avoid_set}

    # Core intersection: (Equipment ∩ Difficulty ∩ Goal) \ Avoid
    strict_eligible = (equip_ok & diff_ok & goal_ok) - avoid_matched
    broad_eligible = (equip_ok & diff_ok) - avoid_matched
    eligible = strict_eligible if strict_eligible else broad_eligible
    used_goal_fallback = not strict_eligible and bool(broad_eligible)

    excluded_by_equipment = sorted(all_names - equip_ok)
    excluded_by_difficulty = sorted((equip_ok) - diff_ok)
    excluded_by_avoid = sorted(avoid_matched)

    explanations = []
    for e in sorted(exercises, key=lambda x: x.name):
        if e.name in eligible:
            why = f"equipment '{e.equipment}' is available and difficulty '{e.difficulty}' is allowed"
            if e.name in goal_ok and goal_norm:
                why += f", and goal '{goal_norm}' matches [{e.goal_tags}]"
            explanations.append({"exercise": e.name, "eligible": True, "reason": why})
        else:
            reasons = []
            if e.name not in equip_ok:
                reasons.append(f"requires '{e.equipment}' (not in your equipment set)")
            if e.name not in diff_ok:
                reasons.append(f"difficulty '{e.difficulty}' outside {sorted(diff_set)}")
            if e.name in avoid_matched:
                reasons.append("listed in your avoided exercises")
            if goal_norm and e.name not in goal_ok and not used_goal_fallback:
                reasons.append(f"goal tags '{e.goal_tags}' do not match '{goal_norm}'")
            explanations.append({"exercise": e.name, "eligible": False, "reason": "; ".join(reasons)})

    plan_a = set(plan_a_names or [])
    plan_b = set(plan_b_names or [])

    return {
        "universe": sorted(all_names),
        "equipment_compatible": sorted(equip_ok),
        "goal_matching": sorted(goal_ok),
        "difficulty_matching": sorted(diff_ok),
        "avoided": sorted(avoid_matched),
        "eligible": sorted(eligible),
        "used_goal_fallback": used_goal_fallback,
        "union_equip_or_goal": sorted(equip_ok | goal_ok),
        "intersection_equip_and_goal": sorted(equip_ok & goal_ok),
        "difference_excluded_equipment": excluded_by_equipment,
        "difference_excluded_difficulty": excluded_by_difficulty,
        "difference_excluded_avoid": excluded_by_avoid,
        "subset_eligible_in_equipment": eligible.issubset(equip_ok),
        "subset_eligible_in_difficulty": eligible.issubset(diff_ok),
        "cardinalities": {
            "universe": len(all_names),
            "equipment_compatible": len(equip_ok),
            "goal_matching": len(goal_ok),
            "difficulty_matching": len(diff_ok),
            "avoided": len(avoid_matched),
            "eligible": len(eligible),
            "inclusion_exclusion_equip_or_goal": inclusion_exclusion(equip_ok, goal_ok),
        },
        "plan_comparison": {
            "plan_a": sorted(plan_a),
            "plan_b": sorted(plan_b),
            "common_exercises": sorted(plan_a & plan_b),
            "combined_exercises": sorted(plan_a | plan_b),
            "only_in_plan_a": sorted(plan_a - plan_b),
            "only_in_plan_b": sorted(plan_b - plan_a),
        },
        "explanations": explanations,
    }
