import json
from flask import render_template, jsonify, request
from flask_login import login_required, current_user
from app.routes import bp
from app.services.recommendation_service import recommend
from app.services.coach_service import ask_coach
from app.models import AIRecommendation, MathematicalValidationLog
from app.extensions import db


@bp.route("/assistant", methods=["GET", "POST"])
@login_required
def assistant():
    overrides = None
    if request.method == "POST":
        overrides = {
            "goal": request.form.get("goal"),
            "experience": request.form.get("experience"),
            "equipment": request.form.get("equipment"),
            "workout_minutes": request.form.get("workout_minutes", type=int),
            "workout_frequency": request.form.get("workout_frequency", type=int),
            "preferred_categories": request.form.get("preferred_categories"),
            "food_preference": request.form.get("food_preference"),
            "allergies": request.form.get("allergies"),
            "restrictions": request.form.get("restrictions"),
        }
    result = recommend(current_user, overrides=overrides)
    db.session.add(
        AIRecommendation(
            user_id=current_user.id,
            category=result["category"],
            explanation=result["explanation"],
            validation_valid=result["validation"]["is_valid"],
        )
    )
    db.session.add(
        MathematicalValidationLog(
            user_id=current_user.id,
            subject="AI recommendation",
            result_json=json.dumps(result["validation"]),
        )
    )
    db.session.commit()
    return render_template("assistant.html", result=result, overrides=overrides or {})


@bp.route("/api/recommendation")
@login_required
def recommendation_api():
    result = recommend(current_user)
    return jsonify({
        "category": result["category"],
        "predicted_category": result["predicted_category"],
        "workout_name": result["workout_name"],
        "exercise_names": [e.name for e in result["exercises"]],
        "recommendations": result["recommendations"],
        "all_eligible_recommendations": result["all_eligible_recommendations"],
        "food_recommendations": result["food_recommendations"],
        "all_eligible_foods": result["all_eligible_foods"],
        "food_set_summary": result["food_set_summary"],
        "calorie_summary": result["calorie_summary"],
        "total_minutes": result["total_minutes"],
        "explanation": result["explanation"],
        "validation": result["validation"],
        "model_available": result["model"].get("available", False),
        "model_source": result["model_source"],
        "rule_decision_tree": result["rule_decision_tree"],
        "ml_decision_path": result["model"].get("decision_path", []),
        "set_analysis": result["set_analysis"],
        "pipeline_steps": result["pipeline_steps"],
    })


@bp.route("/api/coach", methods=["POST"])
@login_required
def coach_api():
    payload = request.get_json(silent=True) or {}
    ok, data, status = ask_coach(current_user, payload.get("messages"))
    if not ok:
        return jsonify({"error": data}), status
    return jsonify(data), status
