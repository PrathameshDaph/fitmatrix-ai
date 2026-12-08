"""Idempotent seeder for synthetic demonstration profiles in FITMATRIX AI.

All seeded records belong exclusively to clearly labeled `demo.*@fitmatrix.local`
accounts and are never mixed into real user accounts.
"""
from datetime import datetime, timedelta
from app import create_app
from app.extensions import db
from app.models import (
    User,
    Exercise,
    FoodItem,
    WorkoutLog,
    WorkoutEnergyEstimate,
    WorkoutPlan,
    WorkoutFeedback,
    MealLog,
    BodyMeasurement,
    WearableDevice,
    WearableActivity,
    FitnessProgress,
    BanditFeedbackLog,
    Roadmap,
    AIRecommendation,
    MathematicalValidationLog,
    UserFavorite,
)
from app.services.calorie_service import estimate_calories
from app.services.roadmap_service import create_roadmap

DEMO_PASSWORD = "DemoPassword123!"


def _build_pattern(days_list, cycle_items):
    """Expand a sequence of day offsets into 60-day workout logs with optional weights/reps."""
    out = []
    for idx, days_ago in enumerate(days_list):
        item = cycle_items[idx % len(cycle_items)]
        ex_name, cat, dur, rpe, met = item[:5]
        weight_kg = item[5] if len(item) > 5 else None
        amount_done = item[6] if len(item) > 6 else 10
        # Gentle progressive weight bump across the 2 months
        if weight_kg is not None:
            prog = (len(days_list) - 1 - idx) // 6  # older -> lighter, newer -> heavier
            adj_weight = round(max(4.0, weight_kg - prog * 1.5), 1)
        else:
            adj_weight = None
        out.append((days_ago, ex_name, cat, dur, rpe, met, adj_weight, amount_done))
    return out


def _build_wearable_series(days_list, base_steps, step_amp, base_min, base_hr, base_hrv, base_sleep, kcal_factor):
    series = []
    for idx, days_ago in enumerate(days_list):
        wave = ((idx * 3) % 7) - 3
        steps = max(2500, base_steps + wave * step_amp)
        act_min = max(15, base_min + wave * 4)
        hr = base_hr + (idx % 5) - 2
        hrv = round(base_hrv + ((idx % 4) - 1.5) * 1.8, 1)
        sleep_m = base_sleep + ((idx % 5) - 2) * 15
        kcal = round(steps * kcal_factor + act_min * 3.2) if kcal_factor else None
        series.append((days_ago, steps, act_min, hr, hrv, sleep_m, kcal))
    return series


# 60-day (~2-month) cadence day offsets (newest 0 to oldest 58)
_DAYS_4X_WEEK = [
    58, 56, 54, 52, 50, 48, 46, 44, 42, 40, 38, 36, 34, 32, 30,
    28, 26, 24, 22, 20, 18, 16, 14, 12, 10, 8, 6, 4, 2, 1, 0,
]
_DAYS_5X_WEEK = [
    59, 58, 56, 55, 53, 51, 50, 48, 46, 45, 43, 42, 40, 38, 37, 35, 33, 32, 30,
    29, 27, 25, 24, 22, 20, 19, 17, 15, 14, 12, 10, 9, 7, 5, 3, 1, 0,
]
_DAYS_3X_WEEK = [
    56, 53, 51, 49, 46, 44, 42, 39, 37, 35, 32, 30, 28, 25, 23, 21, 18, 16, 14, 11, 9, 7, 4, 2, 0,
]
_DAYS_WEARABLE = list(range(58, -1, -2)) + [1]  # ~30-31 entries over 2 months

DEMO_SPECS = [
    {
        "name": "Demo — Aarav Strength",
        "email": "demo.strength@fitmatrix.local",
        "age": 24,
        "height_cm": 176.0,
        "weight_kg": 74.8,
        "experience": "intermediate",
        "goal": "strength",
        "workout_style": "strength",
        "weight_unit": "kg",
        "limitations": "",
        "food_preference": "vegetarian",
        "allergies": "peanuts",
        "restrictions": "",
        "equipment": "bodyweight, mat, dumbbell, band",
        "workout_minutes": 40,
        "workout_frequency": 4,
        "preferred_categories": "Strength, Bodyweight",
        "avoid_exercises": "Barbell deadlift",
        "activity_level": "high",
        "weights_trend": [72.6, 72.9, 73.1, 73.4, 73.8, 74.1, 74.4, 74.6, 74.8],
        "workout_pattern": _build_pattern(
            _DAYS_4X_WEEK,
            [
                ("Dumbbell row", "Strength", 25, 6, 4.5, 22.0, 10),
                ("Goblet squat", "Strength", 30, 7, 5.2, 24.0, 10),
                ("Push-ups", "Bodyweight", 20, 6, 5.0, None, 12),
                ("Dumbbell overhead press", "Strength", 25, 6, 4.5, 16.0, 10),
                ("Dumbbell floor press", "Strength", 25, 7, 4.8, 20.0, 10),
                ("Resistance band press", "Strength", 20, 5, 3.8, None, 12),
                ("Dumbbell bicep curl", "Strength", 20, 6, 4.2, 12.0, 12),
                ("Forearm plank", "Bodyweight", 15, 5, 3.5, None, 40),
            ],
        ),
        "feedback_feelings": [(28, 0, "easy"), (21, 0, "right"), (14, 0, "easy"), (7, 0, "right")],
        "meals": [("Oats", "breakfast", 1.5), ("Paneer", "lunch", 1.0), ("Dal", "dinner", 1.5), ("Almonds", "snack", 1.0)],
        "wearable": _build_wearable_series(_DAYS_WEARABLE, 8200, 650, 44, 67, 54.0, 455, 0.032),
        "bandit": [("Strength", "completed_liked", 1.0), ("Bodyweight", "completed", 0.8), ("Cardio", "neutral", 0.5), ("Mobility", "completed", 0.8)],
    },
    {
        "name": "Demo — Maya Endurance",
        "email": "demo.cardio@fitmatrix.local",
        "age": 29,
        "height_cm": 166.0,
        "weight_kg": 57.4,
        "experience": "advanced",
        "goal": "endurance",
        "workout_style": "gym",
        "weight_unit": "kg",
        "limitations": "",
        "food_preference": "any",
        "allergies": "milk",
        "restrictions": "",
        "equipment": "none, bodyweight, mat, gym",
        "workout_minutes": 45,
        "workout_frequency": 5,
        "preferred_categories": "Cardio",
        "avoid_exercises": "",
        "activity_level": "high",
        "weights_trend": [59.1, 58.9, 58.6, 58.4, 58.2, 58.0, 57.8, 57.6, 57.4],
        "workout_pattern": _build_pattern(
            _DAYS_5X_WEEK,
            [
                ("Brisk walk", "Cardio", 30, 5, 3.8, None, 30),
                ("Easy cycling", "Cardio", 35, 6, 4.5, None, 35),
                ("Tempo running intervals", "Cardio", 40, 8, 7.0, None, 40),
                ("Leg press machine", "Strength", 25, 7, 5.0, 80.0, 10),
                ("Rowing machine", "Cardio", 30, 7, 6.2, None, 30),
                ("Stationary bike", "Cardio", 40, 6, 5.2, None, 40),
            ],
        ),
        "feedback_feelings": [(28, 0, "right"), (21, 0, "easy"), (14, 0, "right"), (7, 0, "right")],
        "meals": [("Banana", "breakfast", 1.0), ("Chicken breast", "lunch", 1.5), ("Quinoa", "dinner", 1.0), ("Apple", "snack", 1.0)],
        "wearable": _build_wearable_series(_DAYS_WEARABLE, 11400, 900, 58, 62, 60.0, 465, 0.036),
        "bandit": [("Cardio", "completed_liked", 1.0), ("Bodyweight", "completed", 0.8), ("Strength", "too_hard", 0.0)],
    },
    {
        "name": "Demo — Kabir Mobility",
        "email": "demo.mobility@fitmatrix.local",
        "age": 42,
        "height_cm": 172.0,
        "weight_kg": 79.2,
        "experience": "beginner",
        "goal": "mobility",
        "workout_style": "yoga",
        "weight_unit": "kg",
        "limitations": "lower_back",
        "food_preference": "vegan",
        "allergies": "soy, tree nuts",
        "restrictions": "",
        "equipment": "mat, bodyweight",
        "workout_minutes": 25,
        "workout_frequency": 3,
        "preferred_categories": "Mobility",
        "avoid_exercises": "Push-ups",
        "activity_level": "light",
        "weights_trend": [81.4, 81.1, 80.8, 80.6, 80.3, 80.0, 79.8, 79.5, 79.2],
        "workout_pattern": _build_pattern(
            _DAYS_3X_WEEK,
            [
                ("Gentle mobility flow", "Mobility", 18, 3, 2.5, None, 45),
                ("Mountain pose", "Mobility", 12, 2, 2.2, None, 50),
                ("Bridge pose", "Mobility", 15, 3, 2.5, None, 55),
                ("Cat-cow", "Mobility", 15, 3, 2.3, None, 45),
                ("Warrior II", "Mobility", 16, 4, 2.8, None, 60),
                ("Guided breathing cooldown", "Mobility", 15, 2, 1.8, None, 60),
            ],
        ),
        "feedback_feelings": [(28, 0, "right"), (21, 0, "right"), (14, 0, "hard"), (7, 0, "right")],
        "meals": [("Oats", "breakfast", 1.0), ("Chickpeas", "lunch", 1.0), ("Spinach", "dinner", 1.5), ("Banana", "snack", 1.0)],
        "wearable": _build_wearable_series(_DAYS_WEARABLE, 5200, 450, 28, 72, 44.0, 435, 0.028),
        "bandit": [("Mobility", "completed_liked", 1.0), ("Bodyweight", "neutral", 0.5)],
    },
    {
        "name": "Demo — Riya Teen (16)",
        "email": "demo.teen@fitmatrix.local",
        "age": 16,
        "height_cm": None,
        "weight_kg": None,
        "experience": "beginner",
        "goal": "general fitness",
        "workout_style": "strength",
        "weight_unit": "kg",
        "limitations": "",
        "food_preference": "vegetarian",
        "allergies": "",
        "restrictions": "",
        "equipment": "bodyweight, mat",
        "workout_minutes": 25,
        "workout_frequency": 3,
        "preferred_categories": "Bodyweight, Mobility",
        "avoid_exercises": "",
        "activity_level": "moderate",
        "weights_trend": [],
        "workout_pattern": _build_pattern(
            _DAYS_3X_WEEK,
            [
                ("Bodyweight sit-to-stand", "Bodyweight", 15, 4, 3.5, None, 10),
                ("Gentle mobility flow", "Mobility", 15, 3, 2.5, None, 30),
                ("Brisk walk", "Cardio", 20, 4, 3.8, None, 20),
                ("Standing stretch", "Mobility", 12, 3, 2.2, None, 30),
                ("Wall push-up", "Bodyweight", 15, 4, 3.2, None, 12),
            ],
        ),
        "feedback_feelings": [(21, 0, "right"), (14, 0, "easy"), (7, 0, "right")],
        "meals": [("Oats", "breakfast", 1.0), ("Roti", "lunch", 2.0), ("Dal", "dinner", 1.0), ("Apple", "snack", 1.0)],
        "wearable": _build_wearable_series(_DAYS_WEARABLE, 7200, 550, 34, 74, 61.0, 495, None),
        "bandit": [("Bodyweight", "completed_liked", 1.0), ("Mobility", "completed", 0.8)],
    },
]


def _populate_demo_user(spec, now, foods, exercises):
    is_adult = spec["age"] >= 18
    user = User(
        name=spec["name"],
        email=spec["email"],
        age=spec["age"],
        height_cm=spec["height_cm"] if is_adult else None,
        weight_kg=spec["weight_kg"] if is_adult else None,
        experience=spec["experience"],
        goal=spec["goal"],
        workout_style=spec.get("workout_style", "strength"),
        weight_unit=spec.get("weight_unit", "kg"),
        limitations=spec.get("limitations", ""),
        food_preference=spec["food_preference"],
        allergies=spec["allergies"],
        restrictions=spec["restrictions"],
        equipment=spec["equipment"],
        workout_minutes=spec["workout_minutes"],
        workout_frequency=spec["workout_frequency"],
        preferred_categories=spec["preferred_categories"],
        avoid_exercises=spec["avoid_exercises"],
        activity_level=spec["activity_level"],
    )
    user.set_password(DEMO_PASSWORD)
    db.session.add(user)
    db.session.flush()

    # Body measurements across ~2 months (adults 18+ only)
    if is_adult and spec["weights_trend"]:
        n_pts = len(spec["weights_trend"])
        for idx, w in enumerate(spec["weights_trend"]):
            db.session.add(
                BodyMeasurement(
                    user_id=user.id,
                    height_cm=spec["height_cm"],
                    weight_kg=w,
                    recorded_at=now - timedelta(days=(n_pts - 1 - idx) * 7),
                )
            )

    # 60-day workout logs + MET energy estimates (adults only) + weight/reps for Best Lifts
    for days_ago, ex_name, cat, dur, rpe, met, weight_kg, amount_done in spec["workout_pattern"]:
        log = WorkoutLog(
            user_id=user.id,
            exercise_name=ex_name,
            category=cat,
            duration_min=dur,
            sets=3,
            reps=amount_done or 10,
            weight_kg=weight_kg,
            amount_done=amount_done,
            target_amount=10,
            rpe=rpe,
            session_load=round(float(dur * rpe), 1),
            source="synthetic_demo",
            completed_at=now - timedelta(days=days_ago),
        )
        db.session.add(log)
        db.session.flush()
        if is_adult and spec["weight_kg"]:
            kcal = estimate_calories(dur, met=met, weight_kg=spec["weight_kg"])
            db.session.add(
                WorkoutEnergyEstimate(
                    workout_id=log.id,
                    estimated_kcal=kcal,
                    method=f"App estimate: {met:.1f} MET synthetic demo",
                )
            )

    # Adaptive overload feedback across past weeks
    for days_ago, day_slot, feeling in spec.get("feedback_feelings", []):
        d = (now - timedelta(days=days_ago)).date()
        ws = (d - timedelta(days=d.weekday())).isoformat()
        if not WorkoutFeedback.query.filter_by(user_id=user.id, week_start=ws, day_slot=day_slot).first():
            db.session.add(
                WorkoutFeedback(
                    user_id=user.id,
                    week_start=ws,
                    day_slot=day_slot,
                    feeling=feeling,
                    created_at=now - timedelta(days=days_ago),
                )
            )

    # Sample saved workout plans
    equip_set = {x.strip().lower() for x in spec["equipment"].split(",")}
    compat = [e for e in exercises.values() if e.equipment.lower() in equip_set or e.equipment == "none"]
    if len(compat) >= 3:
        p1_ids = [compat[0].id, compat[1].id, compat[2].id]
        db.session.add(
            WorkoutPlan(
                user_id=user.id,
                title=f"{spec['goal'].title()} Starter Plan",
                goal=spec["goal"],
                exercise_ids=",".join(str(i) for i in p1_ids),
                planned_minutes=sum(exercises[name].duration_min for name in [compat[0].name, compat[1].name, compat[2].name]),
                status="completed",
                current_index=3,
                completed_ids=",".join(str(i) for i in p1_ids),
                elapsed_seconds=900,
                started_at=now - timedelta(days=14),
                finished_at=now - timedelta(days=14),
            )
        )
        if len(compat) >= 4:
            p2_ids = [compat[1].id, compat[2].id, compat[3].id]
            db.session.add(
                WorkoutPlan(
                    user_id=user.id,
                    title=f"{spec['goal'].title()} Alternate Plan",
                    goal=spec["goal"],
                    exercise_ids=",".join(str(i) for i in p2_ids),
                    planned_minutes=sum(exercises[name].duration_min for name in [compat[1].name, compat[2].name, compat[3].name]),
                    status="in_progress",
                    current_index=1,
                    completed_ids=str(p2_ids[0]),
                    elapsed_seconds=320,
                    started_at=now,
                )
            )

    # Meals across today and recent days
    for day_offset in (0, 1, 2, 4, 6):
        for food_name, meal_slot, servings in spec["meals"]:
            food = foods.get(food_name)
            if food:
                db.session.add(
                    MealLog(
                        user_id=user.id,
                        food_id=food.id,
                        meal=meal_slot,
                        servings=servings,
                        logged_at=now - timedelta(days=day_offset),
                    )
                )

    # Wearable / manual entries across ~2 months
    dev = WearableDevice(
        user_id=user.id,
        name="Synthetic Demo CSV",
        provider="synthetic_demo",
        mode="csv_import",
        connected=False,
        last_synced_at=now,
    )
    db.session.add(dev)
    db.session.flush()
    for days_ago, steps, act_min, hr, hrv, sleep_m, kcal in spec["wearable"]:
        ts = now - timedelta(days=days_ago)
        db.session.add(
            WearableActivity(
                device_id=dev.id,
                steps=steps,
                active_minutes=act_min,
                heart_rate=hr,
                hrv_ms=hrv,
                sleep_minutes=sleep_m,
                estimated_kcal=kcal if is_adult else None,
                source_label="synthetic_demo",
                is_demo=True,
                recorded_at=ts,
            )
        )
        db.session.add(
            FitnessProgress(
                user_id=user.id,
                steps=steps,
                active_minutes=act_min,
                estimated_kcal=(kcal or 0.0) if is_adult else 0.0,
                source="synthetic_demo",
                recorded_at=ts,
            )
        )

    # UCB Bandit feedback rounds
    for round_idx, (cat, label, reward) in enumerate(spec["bandit"], start=1):
        db.session.add(
            BanditFeedbackLog(
                user_id=user.id,
                round_num=round_idx,
                category=cat,
                ucb_score=round(reward + 0.5, 3),
                estimated_reward=reward,
                reward=reward,
                feedback_label=label,
            )
        )

    db.session.commit()
    create_roadmap(user, f"{spec['goal'].title()} Roadmap", spec["goal"])


def seed_demo_profiles(app=None):
    """Create synthetic demo profiles and 2-month sample logs idempotently."""
    owns_app = app is None
    if owns_app:
        app = create_app()

    created = []
    skipped = []
    with app.app_context():
        now = datetime.utcnow()
        foods = {f.name: f for f in FoodItem.query.all()}
        exercises = {e.name: e for e in Exercise.query.all()}

        for spec in DEMO_SPECS:
            existing = User.query.filter_by(email=spec["email"]).first()
            if existing:
                skipped.append(spec["email"])
                continue
            _populate_demo_user(spec, now, foods, exercises)
            created.append(spec["email"])

    return {"created": created, "skipped": skipped}


def refresh_demo_profiles(app=None):
    """Replace ONLY synthetic `demo.*@fitmatrix.local` accounts with fresh 60-day history."""
    owns_app = app is None
    if owns_app:
        app = create_app()

    refreshed = []
    with app.app_context():
        now = datetime.utcnow()
        foods = {f.name: f for f in FoodItem.query.all()}
        exercises = {e.name: e for e in Exercise.query.all()}

        for spec in DEMO_SPECS:
            existing = User.query.filter_by(email=spec["email"]).first()
            if existing:
                uid = existing.id
                device_ids = [d.id for d in WearableDevice.query.filter_by(user_id=uid).all()]
                if device_ids:
                    WearableActivity.query.filter(WearableActivity.device_id.in_(device_ids)).delete(synchronize_session=False)
                for road in Roadmap.query.filter_by(user_id=uid).all():
                    db.session.delete(road)
                for model in (
                    WorkoutFeedback,
                    WorkoutPlan,
                    FitnessProgress,
                    BodyMeasurement,
                    AIRecommendation,
                    MathematicalValidationLog,
                    UserFavorite,
                    WearableDevice,
                    BanditFeedbackLog,
                ):
                    model.query.filter_by(user_id=uid).delete()
                db.session.delete(existing)
                db.session.commit()

            _populate_demo_user(spec, now, foods, exercises)
            refreshed.append(spec["email"])

    return {"refreshed": refreshed}


if __name__ == "__main__":
    import json
    import sys
    if "--refresh" in sys.argv:
        print(json.dumps(refresh_demo_profiles(), indent=2))
    else:
        print(json.dumps(seed_demo_profiles(), indent=2))
