from app.extensions import db
from app.models import User, Exercise, WorkoutPlan, MealLog, FoodItem
from app.mathematics import set_theory, relations, counting, modular_arithmetic
from app.mathematics.graph_theory import build_fitness_dependency_graph
from app.mathematics.tree_algorithms import decision_category_with_path, build_workout_progression_bst
from app.mathematics.validation_engine import validate_exercises


def test_integrated_discrete_math_functions(app, user):
    with app.app_context():
        u = db.session.get(User, user)
        exercises = Exercise.query.all()
        sets_res = set_theory.analyze_exercise_sets(
            exercises,
            user_equipment=["bodyweight", "mat"],
            user_goal="general fitness",
            allowed_difficulties={"beginner"},
            avoid_names=["Wall push-up"],
        )
        assert "Wall push-up" not in sets_res["eligible"]
        assert sets_res["subset_eligible_in_equipment"] is True

        rel_res = relations.analyze_fitness_relations(exercises, plans=[], user=u)
        assert rel_res["equivalence_relation"]["is_equivalence"] is True
        assert rel_res["partial_order"]["is_partial_order"] is True
        assert rel_res["functions"]["bijective_example"]["properties"]["bijective"] is True

        graph_res = build_fitness_dependency_graph(exercises)
        assert len(graph_res["nodes"]) >= 4
        assert graph_res["shortest_path"] is not None
        assert len(graph_res["graph_coloring"]) == len(graph_res["nodes"])

        tree_res = decision_category_with_path("strength", "beginner", ["dumbbell"])
        assert tree_res["category"] == "Strength" and len(tree_res["decision_path"]) == 2
        bst_res = build_workout_progression_bst(exercises, search_duration=10)
        assert bst_res["search_found"] is True

        comb_res = counting.analyze_workout_combinatorics(exercises[:8], select_k=3, weekly_sessions=5)
        assert comb_res["combinations_C_n_k"] == 56

        mod_res = modular_arithmetic.analyze_training_cycle_schedule(3, 4, 1, 2, 14)
        assert mod_res["gcd"] == 1 and mod_res["crt"]["consistent"] is True

        # Validation engine rest-day constraint check
        strength_ex = [e for e in exercises if e.category != "Mobility"][:1]
        val_fail = validate_exercises(strength_ex, ["bodyweight", "mat", "dumbbell", "band", "barbell"], rest_day_required=True)
        assert val_fail["is_valid"] is False
        assert any(c["rule"] == "Recovery & rest-day constraint" and c["status"] == "FAIL" for c in val_fail["checks"])


def test_workout_runner_and_user_isolation_and_nutrition_delete(client, app, user):
    with app.app_context():
        email1 = db.session.get(User, user).email
        other = User(name="Other User", email="other@example.com", age=25, equipment="bodyweight")
        other.set_password("another-secure-password")
        db.session.add(other)
        db.session.commit()
        other_id = other.id
        food_id = FoodItem.query.filter_by(name="Roti").first().id

    # User 1 logs in, generates a plan, runs it, logs & deletes a meal
    client.post("/login", data={"email": email1, "password": "long-enough-test-password"})
    client.post("/workouts", data={"action": "generate"})

    with app.app_context():
        plan = WorkoutPlan.query.filter_by(user_id=user).first()
        assert plan is not None
        plan_id = plan.id
        first_ex = plan.id_list[0]

    r_start = client.post(f"/workouts/plan/{plan_id}/action", json={"action": "start"})
    assert r_start.status_code == 200 and r_start.get_json()["status"] == "in_progress"

    r_comp = client.post(f"/workouts/plan/{plan_id}/action", json={"action": "complete_exercise", "exercise_id": first_ex, "rpe": 6})
    assert r_comp.status_code == 200 and r_comp.get_json()["progress_pct"] > 0

    r_pause = client.post(f"/workouts/plan/{plan_id}/action", json={"action": "pause", "elapsed_seconds": 95})
    assert r_pause.status_code == 200 and r_pause.get_json()["status"] == "paused"

    r_finish = client.post(f"/workouts/plan/{plan_id}/action", json={"action": "finish"})
    assert r_finish.status_code == 200 and r_finish.get_json()["status"] == "completed"

    # Re-completing same exercise should not duplicate WorkoutLog, and reset should clear progress
    from app.models import WorkoutLog
    with app.app_context():
        before_count = WorkoutLog.query.filter_by(user_id=user, plan_id=plan_id).count()
    client.post(f"/workouts/plan/{plan_id}/action", json={"action": "complete_exercise", "exercise_id": first_ex, "rpe": 6})
    with app.app_context():
        assert WorkoutLog.query.filter_by(user_id=user, plan_id=plan_id).count() == before_count
    r_reset = client.post(f"/workouts/plan/{plan_id}/action", json={"action": "reset"})
    assert r_reset.status_code == 200 and r_reset.get_json()["status"] == "planned" and r_reset.get_json()["progress_pct"] == 0

    # Nutrition add & delete
    client.post("/nutrition", data={"food_id": food_id, "servings": "2", "meal": "breakfast"})
    with app.app_context():
        meal = MealLog.query.filter_by(user_id=user).first()
        assert meal is not None
        meal_id = meal.id

    # API progress check
    prog = client.get("/api/progress")
    assert prog.status_code == 200 and prog.get_json()["user_id"] == user and prog.get_json()["total_workouts"] >= 1

    # Switch to User 2 and verify isolation (cannot touch User 1's plan or meal!)
    client.post("/logout")
    client.post("/login", data={"email": "other@example.com", "password": "another-secure-password"})
    assert client.post(f"/workouts/plan/{plan_id}/action", json={"action": "start"}).status_code == 404
    assert client.post(f"/nutrition/delete/{meal_id}").status_code == 404
    assert client.get("/api/progress").get_json()["user_id"] == other_id

    # User 1 deletes own meal
    client.post("/logout")
    client.post("/login", data={"email": email1, "password": "long-enough-test-password"})
    assert client.post(f"/nutrition/delete/{meal_id}", follow_redirects=True).status_code == 200
    with app.app_context():
        assert db.session.get(MealLog, meal_id) is None


def test_synthetic_demo_profiles_seeder_is_idempotent(app):
    from database.seed_demo_profiles import seed_demo_profiles
    from app.models import WorkoutEnergyEstimate, WorkoutLog
    res1 = seed_demo_profiles(app=app)
    assert len(res1["created"]) == 4 and res1["skipped"] == []
    res2 = seed_demo_profiles(app=app)
    assert res2["created"] == [] and len(res2["skipped"]) == 4
    with app.app_context():
        teen = User.query.filter_by(email="demo.teen@fitmatrix.local").first()
        assert teen is not None and teen.weight_kg is None
        assert WorkoutEnergyEstimate.query.join(WorkoutLog).filter(WorkoutLog.user_id == teen.id).count() == 0

