from app.extensions import db
from app.models import User, BodyMeasurement, WorkoutEnergyEstimate, WorkoutLog
from app.services.workout_service import log_workout

def _login(client,email):
    return client.post("/login",data={"email":email,"password":"long-enough-test-password"})

def test_adult_profile_changes_are_saved_to_private_history(client,app,user):
    with app.app_context(): email=db.session.get(User,user).email
    _login(client,email)
    response=client.post("/profile",data={"name":"Test User","age":"22","height_cm":"178","weight_kg":"75","experience":"beginner","goal":"general fitness","food_preference":"any","workout_minutes":"30","equipment":"bodyweight"},follow_redirects=True)
    assert response.status_code==200
    with app.app_context():
        entries=BodyMeasurement.query.filter_by(user_id=user).all()
        assert len(entries)==1 and entries[0].height_cm==178 and entries[0].weight_kg==75
        adult=db.session.get(User,user)
        log_workout(adult,"Brisk walk",25)
        assert WorkoutEnergyEstimate.query.join(WorkoutLog).filter(WorkoutLog.user_id==user).count()==1
    dashboard=client.get("/dashboard").data
    assert b"Weight entries" in dashboard and b"Estimated kcal" in dashboard

def test_minor_accounts_do_not_track_weight_trends_or_calorie_estimates(client,app):
    with app.app_context():
        teen=User(name="Teen User",email="teen@example.com",age=16,equipment="bodyweight",goal="general fitness")
        teen.set_password("long-enough-test-password"); db.session.add(teen); db.session.commit(); teen_id=teen.id
    _login(client,"teen@example.com")
    profile=client.get("/profile").get_data(as_text=True)
    assert 'name="weight_kg"' not in profile and "Body-measurement tracking and calorie estimates are turned off" in profile
    client.post("/profile",data={"name":"Teen User","age":"16","height_cm":"175","weight_kg":"65","experience":"beginner","goal":"general fitness","food_preference":"any","workout_minutes":"30","equipment":"bodyweight"})
    with app.app_context():
        teen=db.session.get(User,teen_id)
        assert teen.height_cm is None and teen.weight_kg is None
        assert BodyMeasurement.query.filter_by(user_id=teen_id).count()==0
        log_workout(teen,"Easy walk",20)
        assert WorkoutEnergyEstimate.query.join(WorkoutLog).filter(WorkoutLog.user_id==teen_id).count()==0
    dashboard=client.get("/dashboard").get_data(as_text=True)
    assert 'id="weightChart"' not in dashboard
    assert "Calorie estimates are not shown for accounts under 18" in dashboard
