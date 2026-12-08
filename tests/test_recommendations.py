def test_recommendation_endpoint(client, user):
    from app.extensions import db
    from app.models import User
    with client.application.app_context():
        u = db.session.get(User, user)
        u.food_preference = "vegetarian"
        u.allergies = "milk"
        u.goal = "strength"
        u.height_cm = 175.0
        u.weight_kg = 70.0
        db.session.commit()
        email = u.email
    client.post("/login", data={"email": email, "password": "long-enough-test-password"})
    response = client.get("/api/recommendation")
    data = response.get_json()
    assert response.status_code == 200 and "validation" in data
    assert "food_recommendations" in data and len(data["food_recommendations"]) > 0
    assert "all_eligible_foods" in data and len(data["all_eligible_foods"]) >= len(data["food_recommendations"])
    assert "all_eligible_recommendations" in data and len(data["all_eligible_recommendations"]) >= len(data["recommendations"])
    assert data["calorie_summary"]["daily_reference"]["suggested_kcal_midpoint"] > 1000
    assert data["calorie_summary"]["suggested_workout_kcal"] is not None
    # Milk allergy must exclude Paneer, Milk, Curd, Greek yogurt
    food_names = {f["name"] for f in data["all_eligible_foods"]}
    assert not (food_names & {"Paneer", "Milk", "Curd", "Greek yogurt"})

    page = client.get("/assistant")
    assert page.status_code == 200 and b"SUGGESTED DAILY CALORIES" in page.data and b"Every exercise matching your constraints" in page.data

    prog = client.get("/progress")
    assert prog.status_code == 200 and b"Progress analytics" in prog.data

    # What-If Simulator overrides must change workout category, foods, and calorie offset
    sim = client.post(
        "/assistant",
        data={
            "goal": "mobility",
            "experience": "beginner",
            "equipment": "mat, bodyweight",
            "workout_minutes": "20",
            "food_preference": "vegan",
            "allergies": "soy",
        },
    )
    assert sim.status_code == 200
    assert b"What-If Simulation Active" in sim.data
    assert b"Mobility Mobility Session" in sim.data
    assert b"Tofu" not in sim.data and b"Chicken breast" not in sim.data

    sim_str = client.post(
        "/assistant",
        data={
            "goal": "strength",
            "experience": "intermediate",
            "equipment": "dumbbell, bodyweight",
            "workout_minutes": "35",
            "food_preference": "any",
            "allergies": "",
        },
    )
    assert sim_str.status_code == 200 and b"Strength Strength Session" in sim_str.data
