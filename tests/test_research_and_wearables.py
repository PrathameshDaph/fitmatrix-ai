import io
import pytest
from app.extensions import db
from app.models import User, WearableActivity
from app.services.research_service import (
    constrained_recommendation_solve,
    run_split_conformal_experiment,
    run_ucb_simulation_benchmark,
)


def test_constrained_solver_and_conformal_and_bandit(client, app, user):
    with app.app_context():
        u = db.session.get(User, user)
        email = u.email
        constrained = constrained_recommendation_solve(u, max_minutes=25, max_load=140)
        assert constrained["constraints_satisfied"] is True
        assert constrained["total_duration_min"] <= 25
        assert constrained["total_estimated_load"] <= 140

        sim = run_ucb_simulation_benchmark(rounds=20, seed=7)
        assert len(sim["ucb_cumulative_regret"]) == 20
        assert len(sim["random_cumulative_regret"]) == 20

        conf = run_split_conformal_experiment(confidence=0.90, seed=42)
        assert conf["partition_sizes"]["train"] == 120
        assert conf["partition_sizes"]["calibration"] == 80
        assert conf["partition_sizes"]["test"] == 80
        assert 0.0 <= conf["empirical_test_coverage"] <= 1.0
        assert conf["conformal_quantile_q"] > 0

        with pytest.raises(ValueError):
            run_split_conformal_experiment(confidence=1.2)

    client.post("/login", data={"email": email, "password": "long-enough-test-password"})
    assert client.get("/research").status_code == 200

    # UCB feedback round + reset via routes & API
    r1 = client.post(
        "/research",
        data={"action": "bandit_feedback", "category": "Cardio", "feedback": "completed_liked"},
        follow_redirects=True,
    )
    assert r1.status_code == 200 and b"Recorded UCB feedback" in r1.data

    api_bandit = client.get("/api/research/bandit")
    assert api_bandit.status_code == 200 and api_bandit.get_json()["total_rounds"] == 1

    api_conf = client.get("/api/research/conformal?confidence=0.95")
    assert api_conf.status_code == 200 and api_conf.get_json()["confidence_level"] == 0.95

    bad_conf = client.get("/api/research/conformal?confidence=0.10")
    assert bad_conf.status_code == 400


def test_wearable_manual_and_csv_import(client, app, user):
    with app.app_context():
        email = db.session.get(User, user).email
    client.post("/login", data={"email": email, "password": "long-enough-test-password"})

    # Manual entry with HRV & sleep
    res = client.post(
        "/wearable",
        data={
            "action": "manual",
            "steps": "5200",
            "active_minutes": "40",
            "heart_rate": "68",
            "hrv_ms": "54.2",
            "sleep_hours": "7.5",
            "calories_burned": "280",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200 and b"Manual activity saved" in res.data

    # CSV import
    csv_bytes = (
        "date,steps,active_minutes,heart_rate,hrv_ms,sleep_hours,calories_burned\n"
        "2026-12-01,8100,45,71,52.0,8.0,340\n"
    ).encode("utf-8")
    csv_res = client.post(
        "/wearable",
        data={
            "action": "csv_import",
            "provider": "fitbit",
            "csv_file": (io.BytesIO(csv_bytes), "fitbit.csv"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert csv_res.status_code == 200 and b"Imported 1 wearable record" in csv_res.data
    with app.app_context():
        assert WearableActivity.query.count() == 2
