from datetime import datetime, timedelta
from app.ml_engine.prediction import predict_category
from app.mathematics.tree_algorithms import decision_category_with_path
from app.mathematics.set_theory import analyze_exercise_sets
from app.mathematics.validation_engine import validate_exercises
from app.models import Exercise, FoodItem, WorkoutLog
from app.services.nutrition_service import filter_foods
from app.services.calorie_service import estimate_calories, estimate_daily_calorie_reference


def _allowed_difficulties(experience):
    exp = (experience or "beginner").lower()
    if exp == "beginner":
        return {"beginner"}
    if exp == "intermediate":
        return {"beginner", "intermediate"}
    return {"beginner", "intermediate", "advanced"}


def _parse_csv_set(raw):
    return [x.strip() for x in (raw or "").split(",") if x and x.strip()]


def recommend_foods(user, overrides=None):
    """Filter and rank ALL eligible foods from the local dataset using Set Theory and user profile goals."""
    overrides = overrides or {}
    goal = (overrides.get("goal") or user.goal or "general fitness").strip().lower()
    preference = (overrides.get("food_preference") or user.food_preference or "any").strip().lower()
    allergies = overrides.get("allergies") if overrides.get("allergies") is not None else (user.allergies or "")
    restrictions_raw = overrides.get("restrictions") if overrides.get("restrictions") is not None else (user.restrictions or "")
    is_adult = (user.age or 0) >= 18

    all_foods = FoodItem.query.order_by(FoodItem.name).all()
    pref_and_allergy_ok = filter_foods(query="", preference=preference, allergies=allergies)

    restriction_terms = [t.strip().lower() for t in restrictions_raw.split(",") if t.strip()]
    eligible_foods = []
    excluded_by_restriction = []
    for food in pref_and_allergy_ok:
        haystack = f"{food.name} {food.category} {food.tags} {food.allergens}".lower()
        blocked = False
        for term in restriction_terms:
            clean_term = term.replace("no ", "").replace("avoid ", "").strip()
            if clean_term and clean_term in haystack:
                blocked = True
                break
        if blocked:
            excluded_by_restriction.append(food.name)
        else:
            eligible_foods.append(food)

    def food_score(f):
        if goal in {"strength", "build strength"}:
            return (f.protein_g * 2.5) + (f.carbs_g * 0.4)
        if goal in {"cardio", "endurance"}:
            return (f.carbs_g * 1.4) + (f.protein_g * 1.2)
        if goal in {"mobility", "flexibility"}:
            veg_bonus = 20.0 if f.category in {"Vegetable", "Fruit"} else 0.0
            return veg_bonus + (f.protein_g * 1.2) + (f.carbs_g * 0.5)
        return (f.protein_g * 1.6) + (f.carbs_g * 0.7) + (10.0 if f.category in {"Vegetable", "Fruit", "Legumes"} else 0.0)

    ranked = sorted(eligible_foods, key=food_score, reverse=True)

    def serialize_food(f, idx):
        meal_slots = ["breakfast", "lunch", "dinner", "snack"]
        slot = meal_slots[idx % len(meal_slots)]
        if f.category in {"Fruit", "Nuts"}:
            slot = "snack"
        elif f.name.lower() in {"oats", "egg", "milk", "greek yogurt", "banana"}:
            slot = "breakfast"

        reasons = [f"fits '{preference}' preference"]
        if allergies.strip():
            reasons.append(f"excludes allergies ({allergies.strip()})")
        if goal in {"strength", "build strength"}:
            reasons.append(f"provides {f.protein_g}g protein for strength support")
        elif goal in {"cardio", "endurance"}:
            reasons.append(f"supplies {f.carbs_g}g carbs & {f.protein_g}g protein for endurance energy")
        elif goal in {"mobility", "flexibility"}:
            reasons.append("light whole-food option supporting recovery")
        else:
            reasons.append(f"balanced {f.category.lower()} choice ({f.protein_g}g P / {f.carbs_g}g C / {f.fat_g}g F)")

        return {
            "id": f.id,
            "name": f.name,
            "serving": f.serving,
            "category": f.category,
            "suggested_meal": slot,
            "energy_kcal": f.energy_kcal if is_adult else None,
            "protein_g": f.protein_g,
            "carbs_g": f.carbs_g,
            "fat_g": f.fat_g,
            "explanation": "Selected because it " + ", ".join(reasons) + ".",
        }

    # Top diverse 4-meal picks
    chosen = []
    seen_cats = set()
    for f in ranked:
        if f.category not in seen_cats:
            chosen.append(f)
            seen_cats.add(f.category)
        if len(chosen) >= 4:
            break
    if len(chosen) < 4:
        chosen_ids = {x.id for x in chosen}
        for f in ranked:
            if f.id not in chosen_ids:
                chosen.append(f)
                chosen_ids.add(f.id)
            if len(chosen) >= 4:
                break

    top_picks = [serialize_food(f, i) for i, f in enumerate(chosen)]
    top_ids = {x["id"] for x in top_picks}
    all_eligible_serialized = []
    for i, f in enumerate(ranked):
        item = serialize_food(f, i)
        item["in_top_picks"] = f.id in top_ids
        all_eligible_serialized.append(item)

    return {
        "suggestions": top_picks,
        "all_eligible_foods": all_eligible_serialized,
        "set_summary": {
            "total_dataset_foods": len(all_foods),
            "preference_and_allergy_eligible": len(pref_and_allergy_ok),
            "final_eligible_foods": len(eligible_foods),
            "excluded_by_restrictions": excluded_by_restriction,
            "food_preference": preference,
            "allergies": allergies,
        },
        "disclaimer": (
            "Approximate reference values from local dataset (`datasets/food_nutrition.csv`); not a prescribed meal plan or medical nutrition therapy."
            + ("" if is_adult else " Calorie targets are omitted for accounts under 18.")
        ),
    }


def recommend(user, overrides=None):
    """7-step AI + deterministic recommendation pipeline for both workouts and nutrition."""
    overrides = overrides or {}
    is_adult = (user.age or 0) >= 18

    # Step 1: Validate & normalize user inputs
    is_simulation = bool(overrides)
    goal = (overrides.get("goal") or user.goal or "general fitness").strip().lower()
    experience = (overrides.get("experience") or user.experience or "beginner").strip().lower()
    equipment = [x.lower() for x in _parse_csv_set(overrides.get("equipment") or user.equipment or "bodyweight")] or ["bodyweight"]
    max_minutes = int(overrides.get("workout_minutes") or user.workout_minutes or 30)
    max_minutes = max(5, min(max_minutes, 180))
    frequency = int(overrides.get("workout_frequency") or getattr(user, "workout_frequency", None) or 3)
    # In What-If Simulation, do not let saved preferred_categories override the simulated goal
    if is_simulation and overrides.get("preferred_categories") is None:
        preferred_cats = []
    else:
        preferred_cats = [c.strip().lower() for c in _parse_csv_set(overrides.get("preferred_categories") or getattr(user, "preferred_categories", ""))]
    avoid_names = _parse_csv_set(overrides.get("avoid_exercises") or getattr(user, "avoid_exercises", ""))
    rest_day_required = bool(getattr(user, "rest_day_required", False))
    allowed_diff = _allowed_difficulties(experience)

    # Recent activity history context (real DB records only)
    since = datetime.utcnow() - timedelta(days=7)
    recent_logs = (
        WorkoutLog.query.filter_by(user_id=user.id)
        .filter(WorkoutLog.completed_at >= since)
        .order_by(WorkoutLog.completed_at.desc())
        .all()
    )
    recent_minutes = sum(log.duration_min for log in recent_logs)
    activity_feature = "active" if len(recent_logs) >= 3 or (user.activity_level or "") == "high" else "mixed"

    # Step 2: Retrieve eligible exercises via Set Theory
    all_exercises = Exercise.query.order_by(Exercise.id).all()
    set_analysis = analyze_exercise_sets(
        all_exercises,
        user_equipment=equipment,
        user_goal=goal,
        allowed_difficulties=allowed_diff,
        avoid_names=avoid_names,
    )
    eligible_names = set(set_analysis["eligible"])
    eligible_pool = [e for e in all_exercises if e.name in eligible_names]

    # Step 3: Extract ML features (pick primary equipment token matching training vocabulary)
    equip_priority = ["barbell", "dumbbell", "band", "mat", "bodyweight", "none"]
    primary_equip = next((eq for eq in equip_priority if eq in equipment), equipment[0])
    values = {
        "goal": goal,
        "experience": experience,
        "equipment": primary_equip,
        "activity": activity_feature,
        "duration": str(max_minutes),
    }

    # Step 4: Run trained ML model with rule-based Decision Tree alignment
    prediction = predict_category(values)
    rule_tree = decision_category_with_path(goal, experience, equipment)
    model_used = "trained_decision_tree_model" if prediction.get("available") and prediction.get("category") else "rule_based_fallback"
    predicted_cat = (prediction.get("category") or rule_tree["category"]).title()

    # Deterministic goal alignment when explicit goal category exists in eligible pool
    effective_cat = predicted_cat
    rule_cat = rule_tree["category"].title()
    if goal in {"strength", "build strength", "cardio", "endurance", "mobility", "flexibility"}:
        if any(e.category == rule_cat for e in eligible_pool):
            effective_cat = rule_cat
    if preferred_cats:
        pref_titles = [c.title() for c in preferred_cats]
        if effective_cat not in pref_titles:
            for cand_cat in pref_titles:
                if any(e.category == cand_cat for e in eligible_pool):
                    effective_cat = cand_cat
                    break

    # Step 5: Generate constraint-respecting exercise recommendations
    cat_matches = [e for e in eligible_pool if e.category == effective_cat]
    other_eligible = [e for e in eligible_pool if e.category != effective_cat]

    phase_rank = {"warmup": 0, "main": 1, "cooldown": 2}
    def sort_key(e):
        return (
            0 if goal in (e.goal_tags or "").lower() else 1,
            phase_rank.get((e.phase or "main").lower(), 1),
            e.duration_min,
            e.id,
        )

    cat_matches.sort(key=sort_key)
    other_eligible.sort(key=sort_key)

    selected = []
    spent = 0
    for ex in cat_matches + other_eligible:
        if rest_day_required and ex.category != "Mobility":
            continue
        if spent + (ex.duration_min or 5) <= max_minutes:
            selected.append(ex)
            spent += ex.duration_min or 5
        if len(selected) >= 5:
            break

    # Step 6: Apply deterministic logic validation engine
    checked = validate_exercises(
        selected,
        equipment=equipment,
        difficulties=allowed_diff,
        max_minutes=max_minutes,
        avoid_exercises=avoid_names,
        rest_day_required=rest_day_required,
        require_nonempty=False,
    )

    # Step 7: Build structured workout & food recommendations
    workout_name = f"{effective_cat} {goal.title()} Session"

    def serialize_exercise(ex, in_primary=False):
        reason_parts = [
            f"matches '{ex.category}' focus" if ex.category == effective_cat else f"compatible '{ex.category}' option",
            f"uses available equipment '{ex.equipment}'",
            f"fits '{ex.difficulty}' level",
        ]
        if goal in (ex.goal_tags or "").lower():
            reason_parts.append(f"aligns with '{goal}' goal")
        est_kcal = None
        if is_adult and user.weight_kg:
            est_kcal = estimate_calories(ex.duration_min or 5, met=ex.met_value or 4.0, weight_kg=user.weight_kg)
        return {
            "id": ex.id,
            "workout_name": workout_name,
            "exercise_name": ex.name,
            "category": ex.category,
            "muscle_group": ex.muscle_group,
            "sets": ex.default_sets or 3,
            "reps": ex.default_reps or "10-12",
            "rest_seconds": ex.rest_seconds or 45,
            "duration_min": ex.duration_min,
            "difficulty": ex.difficulty,
            "equipment": ex.equipment,
            "goal": goal,
            "phase": ex.phase or "main",
            "met_value": ex.met_value or 4.0,
            "estimated_kcal": est_kcal,
            "in_primary_session": in_primary,
            "explanation": "Selected because it " + ", ".join(reason_parts) + ".",
        }

    primary_exercises = selected if checked["is_valid"] else []
    primary_ids = {e.id for e in primary_exercises}
    items = [serialize_exercise(ex, in_primary=True) for ex in primary_exercises]
    all_eligible_items = [serialize_exercise(ex, in_primary=(ex.id in primary_ids)) for ex in (cat_matches + other_eligible)]

    food_rec = recommend_foods(user, overrides=overrides)

    # Calorie & Energy Summary (Adults 18+ only; strictly omitted under 18)
    daily_ref = estimate_daily_calorie_reference(user, goal_override=goal)
    workout_kcal_total = (
        round(sum(it["estimated_kcal"] for it in items if it["estimated_kcal"] is not None), 1)
        if (is_adult and user.weight_kg and items)
        else None
    )
    meals_kcal_total = (
        round(sum(f["energy_kcal"] for f in food_rec["suggestions"] if f["energy_kcal"] is not None), 1)
        if is_adult
        else None
    )
    calorie_summary = {
        "is_adult": is_adult,
        "has_measurements": bool(user.weight_kg and user.height_cm),
        "suggested_workout_kcal": workout_kcal_total,
        "suggested_meals_kcal": meals_kcal_total,
        "daily_reference": daily_ref,
    }

    model_label = (
        "trained synthetic-data DecisionTreeClassifier"
        if model_used == "trained_decision_tree_model"
        else "local rule-based Decision Tree fallback"
    )
    explanation = (
        f"Suggested {effective_cat} focus from your stated goal ({goal}), "
        f"experience ({experience}), {frequency}x/week cadence, and {len(recent_logs)} recent log(s) ({recent_minutes} min in last 7 days). "
        f"Showing {len(items)} primary session exercises ({len(all_eligible_items)} total eligible) and {len(food_rec['all_eligible_foods'])} eligible foods for '{food_rec['set_summary']['food_preference']}' preference. "
        f"Category source: {model_label}. "
        f"Synthetic demo training data is not clinical validation; this is general activity guidance, not medical advice."
    )

    pipeline_steps = [
        {"step": "1. Validate input", "detail": f"Goal={goal}, level={experience}, time≤{max_minutes}m, diet={food_rec['set_summary']['food_preference']}"},
        {"step": "2. Set-theory eligibility", "detail": f"{len(eligible_pool)}/{len(all_exercises)} exercises & {food_rec['set_summary']['final_eligible_foods']}/{food_rec['set_summary']['total_dataset_foods']} foods pass filters"},
        {"step": "3. Feature extraction", "detail": f"Features: {values}"},
        {"step": "4. ML / Decision Tree", "detail": f"{model_label} -> {predicted_cat} (active focus: {effective_cat})"},
        {"step": "5. Workout & food plan", "detail": f"Primary: {len(items)} exercises ({spent}m), All eligible: {len(all_eligible_items)} exercises & {len(food_rec['all_eligible_foods'])} foods"},
        {"step": "6. Deterministic validation", "detail": "PASS" if checked["is_valid"] else "FAIL"},
    ]

    return {
        "category": effective_cat,
        "predicted_category": predicted_cat,
        "workout_name": workout_name,
        "exercises": primary_exercises,
        "recommendations": items,
        "all_eligible_recommendations": all_eligible_items,
        "food_recommendations": food_rec["suggestions"],
        "all_eligible_foods": food_rec["all_eligible_foods"],
        "food_set_summary": food_rec["set_summary"],
        "food_disclaimer": food_rec["disclaimer"],
        "calorie_summary": calorie_summary,
        "total_minutes": spent,
        "explanation": explanation,
        "validation": checked,
        "model": prediction,
        "model_source": model_used,
        "rule_decision_tree": rule_tree,
        "set_analysis": set_analysis,
        "pipeline_steps": pipeline_steps,
        "recent_activity": {"sessions_7d": len(recent_logs), "minutes_7d": recent_minutes},
    }
