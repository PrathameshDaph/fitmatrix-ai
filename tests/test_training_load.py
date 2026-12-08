from datetime import datetime, timedelta
from app.extensions import db
from app.models import User, WorkoutLog
from app.services.training_load_service import compute_training_load


def test_training_load_empty_and_zero_denominator(app, user):
    with app.app_context():
        u = db.session.get(User, user)
        res = compute_training_load(u)
        assert res["acwr"] is None
        assert res["acute_avg_7d"] == 0.0
        assert res["chronic_avg_28d"] == 0.0
        assert res["insufficient_history"] is True
        assert res["band_status"] == "No baseline yet"


def test_training_load_rolling_windows_and_thresholds(client, app, user):
    today = datetime.utcnow()
    with app.app_context():
        u = db.session.get(User, user)
        email = u.email
        # Populate 14 days of moderate baseline + recent spike
        for off in range(1, 21):
            db.session.add(
                WorkoutLog(
                    user_id=user,
                    exercise_name="Brisk walk",
                    duration_min=30,
                    rpe=4,
                    session_load=120.0,
                    completed_at=today - timedelta(days=off),
                )
            )
        # Recent high load today
        db.session.add(
            WorkoutLog(
                user_id=user,
                exercise_name="Tempo running intervals",
                duration_min=60,
                rpe=9,
                session_load=540.0,
                completed_at=today,
            )
        )
        db.session.commit()

        res = compute_training_load(u)
        assert res["acute_total_7d"] > 0
        assert res["chronic_total_28d"] >= res["acute_total_7d"]
        assert res["acwr"] is not None and res["acwr"] > 0
        assert len(res["trend"]) == 14

    client.post("/login", data={"email": email, "password": "long-enough-test-password"})
    page = client.get("/recovery")
    assert page.status_code == 200 and b"Acute vs chronic" in page.data or b"Training Load" in page.data

    # Test configurable thresholds & invalid input handling
    bad = client.post("/recovery", data={"acwr_low": "1.5", "acwr_high": "1.0"}, follow_redirects=True)
    assert bad.status_code == 200 and b"must satisfy" in bad.data

    good = client.post("/recovery", data={"acwr_low": "0.75", "acwr_high": "1.35"}, follow_redirects=True)
    assert good.status_code == 200 and b"thresholds updated" in good.data

    api = client.get("/api/training-load")
    assert api.status_code == 200 and api.get_json()["thresholds"]["low"] == 0.75
