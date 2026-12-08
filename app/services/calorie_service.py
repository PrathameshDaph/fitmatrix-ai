def estimate_calories(duration_minutes, met=4.0, weight_kg=None):
    """Rough MET estimate; values vary by person and activity and are not measurements."""
    if duration_minutes < 0 or met <= 0 or (weight_kg is not None and weight_kg <= 0):
        raise ValueError("Inputs must be positive.")
    if weight_kg is None:
        return None
    return round(met * 3.5 * weight_kg / 200 * duration_minutes, 1)


def estimate_daily_calorie_reference(user, goal_override=None):
    """Approximate Mifflin-St Jeor daily energy reference for adults (18+) with height and weight set."""
    if (user.age or 0) < 18 or not user.weight_kg or not user.height_cm:
        return None

    # Neutral Mifflin-St Jeor BMR range without assuming sex:
    # Female constant = -161, Male constant = +5; midpoint = -78
    base = 10.0 * float(user.weight_kg) + 6.25 * float(user.height_cm) - 5.0 * float(user.age)
    bmr_low = round(base - 161.0)
    bmr_high = round(base + 5.0)
    bmr_mid = round(base - 78.0)

    activity_map = {"light": 1.375, "moderate": 1.55, "high": 1.725}
    act_level = (getattr(user, "activity_level", None) or "moderate").lower()
    multiplier = activity_map.get(act_level, 1.55)

    maint_low = round(bmr_low * multiplier)
    maint_high = round(bmr_high * multiplier)
    maint_mid = round(bmr_mid * multiplier)

    goal = (goal_override or user.goal or "general fitness").lower()
    # Gentle illustrative adjustment by stated goal (non-clinical)
    goal_offset = 150 if goal in {"strength", "build strength"} else 0
    target_low = maint_low + goal_offset
    target_high = maint_high + goal_offset
    target_mid = maint_mid + goal_offset

    # Approximate macro distribution reference (grams) around midpoint
    protein_g = round((0.25 * target_mid) / 4.0)
    carbs_g = round((0.48 * target_mid) / 4.0)
    fat_g = round((0.27 * target_mid) / 9.0)

    return {
        "bmr_range": [bmr_low, bmr_high],
        "bmr_midpoint": bmr_mid,
        "activity_level": act_level,
        "activity_multiplier": multiplier,
        "goal": goal,
        "goal_offset_kcal": goal_offset,
        "suggested_kcal_range": [target_low, target_high],
        "suggested_kcal_midpoint": target_mid,
        "macro_reference_g": {
            "protein_g": protein_g,
            "carbs_g": carbs_g,
            "fat_g": fat_g,
        },
        "formula": (
            f"Mifflin-St Jeor neutral range (10×{user.weight_kg} + 6.25×{user.height_cm} − 5×{user.age} + [-161, +5]) "
            f"× {multiplier} ({act_level} activity)" + (f" + {goal_offset} kcal ({goal})" if goal_offset else "")
        ),
        "disclaimer": (
            "Approximate educational energy estimate only; individual needs vary widely. "
            "Not a medical prescription or clinical nutrition target."
        ),
    }
