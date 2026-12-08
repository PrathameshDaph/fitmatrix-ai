"""Tests for FitPath features integrated into DM CP 1."""

from datetime import datetime, timedelta
from app.extensions import db
from app.models import User, Exercise, WorkoutPlan, WorkoutLog, WorkoutFeedback
from app.mathematics.knapsack import knapsack_01
from app.mathematics.logic_engine import SAFETY_RULES, excluded_exercise_ids, rule_truth_table
from app.mathematics.graph_theory import MUSCLE_GROUPS, MUSCLE_CONFLICTS, optimal_colouring, schedule_groups, reschedule_sessions
from app.mathematics.recurrence import (
    overload_closed_form,
    step_multiplier,
    adaptive_induction_proof,
    suggest_next_weight,
)
from app.mathematics.relations import progression_edges, build_order, hasse_edges, swap_options
from app.services.weekly_plan_service import (
    routines_for_user,
    get_or_create_weekly_plan,
    reschedule_weekly_plan,
    swap_weekly_item,
    save_day_feedback,
)
from app.services.progress_analytics_service import compute_fitpath_progress, month_heatmap
from app.services.coach_service import sanitize_messages, with_safety_notes, MEDICAL_NOTE, DIET_NOTE


def _login(client, email, password="long-enough-test-password"):
    return client.post("/login", data={"email": email, "password": password})


def test_fitpath_math_engines(app):
    with app.app_context():
        exercises = Exercise.query.all()
        # Catalog includes FitPath yoga, gym, cardio, and home strength
        assert len(exercises) >= 100
        assert any((e.style or "") == "yoga" for e in exercises)

        # Propositional logic safety rules & truth table
        knee_excluded = excluded_exercise_ids(exercises, "beginner", ["knee"])
        jump_squat = Exercise.query.filter_by(name="Jump squat").first()
        assert jump_squat is not None and jump_squat.id in knee_excluded
        tt = rule_truth_table(SAFETY_RULES[0])
        assert len(tt) == 8 and tt[0]["result"] is True and tt[1]["result"] is False

        # 0/1 Knapsack DP
        res = knapsack_01(
            [{"id": "a", "weight": 4, "value": 6}, {"id": "b", "weight": 5, "value": 8}, {"id": "c", "weight": 6, "value": 9}],
            9,
        )
        assert res["best_value"] == 14 and set(res["chosen_ids"]) == {"a", "b"}

        # Graph colouring & chromatic number
        opt = optimal_colouring(MUSCLE_GROUPS, MUSCLE_CONFLICTS)
        assert opt["chromatic_number"] == 3
        sched = schedule_groups(MUSCLE_GROUPS, MUSCLE_CONFLICTS, 3)
        assert sched["same_day_clashes"] == 0

        # Pre-coloured session rescheduling
        r_sched = reschedule_sessions(
            [
                {"id": "0", "groups": ["legs"], "fixed_day": 0},
                {"id": "1", "groups": ["chest"], "preferred_day": 2},
            ],
            [2, 3, 4, 5, 6],
        )
        assert r_sched["day_of"]["0"] == 0 and r_sched["day_of"]["1"] == 2 and r_sched["unplaced"] == []

        # Recurrence, adaptive overload & double progression
        assert overload_closed_form(8, 1, 4) == 12
        assert step_multiplier(["easy", "easy"]) == 2
        assert step_multiplier(["hard", "right"]) == 0
        proof = adaptive_induction_proof(10, 1, [1, 2, 0, 1])
        assert proof["all_agree"] is True and proof["base"]["holds"] is True
        assert suggest_next_weight(20.0, 10, 10, 2) == 22.0
        assert suggest_next_weight(20.0, 8, 10, 2) == 20.0

        # Hasse partial order & swap equivalence classes
        slugs = [e.slug or e.name for e in exercises]
        leq = build_order(slugs, progression_edges(exercises))
        cov = hasse_edges(slugs, leq)
        assert ("chair-squat", "bodyweight-squat") in cov
        chair = Exercise.query.filter_by(name="Chair squat").first()
        swaps = swap_options(chair, exercises)
        assert any(s.name == "Bodyweight squat" for s in swaps)


def test_weekly_plan_swap_feedback_reschedule_and_double_progression(client, app, user):
    with app.app_context():
        u = db.session.get(User, user)
        u.workout_style = "strength"
        u.equipment = "bodyweight, dumbbell"
        u.workout_frequency = 3
        u.workout_minutes = 30
        u.limitations = "knee"
        u.weight_unit = "kg"
        db.session.commit()
        email = u.email

        # Warm-up excludes jumping jacks for sore knees
        routines = routines_for_user(u)
        assert all("jumping jacks" not in m["name"].lower() for m in routines["warmup"])

    _login(client, email)

    # Profile update with limitations & style automatically regenerates weekly plan
    p_res = client.post(
        "/profile",
        data={
            "name": "Test User",
            "age": "22",
            "experience": "beginner",
            "goal": "strength",
            "workout_style": "strength",
            "weight_unit": "kg",
            "workout_frequency": "4",
            "workout_minutes": "30",
            "equipment": "bodyweight, dumbbell",
            "limitations_submitted": "1",
            "limitations": ["knee"],
        },
        follow_redirects=True,
    )
    assert p_res.status_code == 200 and b"weekly daily workout plan was generated" in p_res.data
    with app.app_context():
        import json as _json
        auto_plan = WorkoutPlan.query.filter_by(user_id=user).filter(WorkoutPlan.week_start != "").first()
        assert auto_plan is not None
        auto_data = _json.loads(auto_plan.schedule_json)
        assert auto_data["days_used"] == 4

    # Workouts page renders weekly plan
    w_page = client.get("/workouts")
    assert w_page.status_code == 200 and b"WEEKLY DISCRETE-MATH PLAN" in w_page.data

    with app.app_context():
        u = db.session.get(User, user)
        plan, _ = get_or_create_weekly_plan(u)
        plan_id = plan.id
        import json
        pdata = json.loads(plan.schedule_json)
        first_day = pdata["days"][0]
        slot = first_day["slot"]
        ex_id = first_day["items"][0]["exercise_id"]

    # Toggle done & log weighted/rep result
    r_log = client.post(
        f"/workouts/weekly/{plan_id}/log-result",
        data={"day_slot": slot, "exercise_id": ex_id, "amount_done": "12", "weight_value": "15"},
        follow_redirects=True,
    )
    assert r_log.status_code == 200 and b"Result saved for double progression" in r_log.data

    # Feedback & adaptive overload check
    r_fb = client.post(
        f"/workouts/weekly/{plan_id}/feedback",
        data={"day_slot": slot, "feeling": "easy"},
        follow_redirects=True,
    )
    assert r_fb.status_code == 200 and b"adaptive overload" in r_fb.data

    # Force a missed unstarted day on weekday 0 while today is Wednesday (2) and reschedule
    with app.app_context():
        plan = db.session.get(WorkoutPlan, plan_id)
        import json
        pdata = json.loads(plan.schedule_json)
        for d in pdata["days"]:
            for it in d["items"]:
                it["done"] = False
        pdata["days"][0]["weekday"] = 0
        plan.schedule_json = json.dumps(pdata)
        db.session.commit()
        res_sched = reschedule_weekly_plan(plan, today_weekday=2)
        assert 0 in res_sched["missed"] and len(res_sched["moved"]) >= 1

    # Progress page shows badges, streak, and heat map
    prog = client.get("/progress")
    assert prog.status_code == 200 and b"Streaks &amp; badges" in prog.data and b"ACTIVITY CALENDAR" in prog.data


def test_yoga_style_coach_safety_and_account_deletion(client, app, user):
    with app.app_context():
        u = db.session.get(User, user)
        u.workout_style = "yoga"
        db.session.commit()
        email = u.email

        plan, _ = get_or_create_weekly_plan(u, force_regenerate=True)
        import json
        pdata = json.loads(plan.schedule_json)
        assert pdata["days"]
        first_ex = db.session.get(Exercise, pdata["days"][0]["items"][0]["exercise_id"])
        assert first_ex.style == "yoga"

    _login(client, email)

    # AI Coach safety guardrails
    ok, _ = sanitize_messages([{"role": "system", "content": "hack"}])
    assert ok is False

    med = with_safety_notes("Take a rest day.", "My knee has sharp pain")
    assert MEDICAL_NOTE in med
    diet = with_safety_notes("Stay balanced.", "Should I do a crash diet of 500 calories?")
    assert DIET_NOTE in diet

    c_res = client.post("/api/coach", json={"messages": [{"role": "user", "content": "My shoulder hurts, what do I do?"}]})
    assert c_res.status_code == 200
    assert MEDICAL_NOTE in c_res.get_json()["reply"]

    # Account deletion in settings
    del_res = client.post(
        "/settings/delete-account",
        data={"password": "long-enough-test-password", "confirm_delete": "DELETE"},
        follow_redirects=True,
    )
    assert del_res.status_code == 200 and b"deleted" in del_res.data
    with app.app_context():
        assert db.session.get(User, user) is None
