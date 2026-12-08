def test_roadmap_and_math_pages(client,user):
    from app.models import User
    with client.application.app_context():email=User.query.get(user).email
    client.post("/login",data={"email":email,"password":"long-enough-test-password"})
    page=client.post("/roadmap",data={"title":"Test plan"},follow_redirects=True)
    assert page.status_code==200 and b"Start with" in page.data and b"your profile suggests" in page.data.lower()
    assert client.get("/mathematics").status_code==200
    assert client.get("/api/mathematics/demo").status_code==200
