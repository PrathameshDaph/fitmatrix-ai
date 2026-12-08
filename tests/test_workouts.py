def test_workout_pages_and_generator(client,user):
    from app.models import User
    from app.extensions import db
    with client.application.app_context(): email=User.query.get(user).email
    client.post("/login",data={"email":email,"password":"long-enough-test-password"})
    page=client.get("/workouts"); assert page.status_code==200
    token=page.get_data(as_text=True).split('name="csrf_token" value="')[0] if False else None
    # CSRF is disabled for this app fixture; run generation as an authenticated session.
    response=client.post("/workouts",data={"action":"generate"},follow_redirects=True)
    assert response.status_code==200 and b"constraint-checked session" in response.data
