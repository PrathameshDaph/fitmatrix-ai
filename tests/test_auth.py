def test_registration_login_and_protection(client):
    assert client.get("/dashboard").status_code==302
    page=client.get("/register"); assert page.status_code==200
    token=page.get_data(as_text=True).split('name="csrf_token" value="')[1].split('"')[0]
    response=client.post("/register",data={"csrf_token":token,"name":"Taylor","email":"taylor@example.com","age":"19","password":"a-long-secure-password"},follow_redirects=True)
    assert response.status_code==200 and b"Good day" in response.data
    client.post("/logout",data={"csrf_token":token})
    assert client.get("/dashboard").status_code==302
