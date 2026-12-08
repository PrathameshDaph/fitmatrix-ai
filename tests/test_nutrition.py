def test_food_filters_and_logging(client,user):
    from app.models import User,FoodItem
    with client.application.app_context(): email=User.query.get(user).email; food=FoodItem.query.filter_by(name="Roti").first().id
    client.post("/login",data={"email":email,"password":"long-enough-test-password"})
    assert client.get("/nutrition?q=Roti").status_code==200
    response=client.post("/nutrition",data={"food_id":food,"servings":"1","meal":"lunch"},follow_redirects=True)
    assert response.status_code==200 and b"Roti" in response.data
