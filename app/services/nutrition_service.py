from app.models import FoodItem

def filter_foods(query="", preference="any", allergies=""):
    foods=FoodItem.query.order_by(FoodItem.name).all(); query=query.lower().strip()
    allergy_set={x.strip().lower() for x in allergies.split(",") if x.strip()}
    result=[]
    for food in foods:
        if query and query not in food.name.lower() and query not in food.category.lower():continue
        tags=(food.tags or "").lower(); allergens={x.strip().lower() for x in (food.allergens or "").split(",")}
        if preference=="vegetarian" and "vegetarian" not in tags:continue
        if preference=="vegan" and "vegan" not in tags:continue
        if allergy_set & allergens:continue
        result.append(food)
    return result
