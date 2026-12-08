from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user, logout_user
from app.extensions import db
from app.routes import bp
from app.models import BodyMeasurement, User, WorkoutPlan, FitnessProgress, Roadmap, AIRecommendation, MathematicalValidationLog, UserFavorite, WearableDevice, WearableActivity, BanditFeedbackLog, WorkoutFeedback
from app.services.weekly_plan_service import get_or_create_weekly_plan


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:100] or current_user.name
        age = request.form.get("age", type=int)
        if age is None:
            age = current_user.age
        adult = (age or 0) >= 18
        height_raw = request.form.get("height_cm")
        weight_raw = request.form.get("weight_kg")
        height = (request.form.get("height_cm", type=float) if height_raw else current_user.height_cm) if adult else current_user.height_cm
        weight = (request.form.get("weight_kg", type=float) if weight_raw else current_user.weight_kg) if adult else current_user.weight_kg
        if adult and ((height_raw and height is None) or (weight_raw and weight is None)):
            flash("Enter numeric height and weight values.", "error")
            return redirect(url_for("main.profile"))
        if age is not None and not 13 <= age <= 110:
            flash("Enter a valid age.", "error")
            return redirect(url_for("main.profile"))
        if height is not None and not 60 <= height <= 250:
            flash("Height must be between 60 and 250 cm.", "error")
            return redirect(url_for("main.profile"))
        if weight is not None and not 20 <= weight <= 350:
            flash("Weight must be between 20 and 350 kg.", "error")
            return redirect(url_for("main.profile"))

        workout_minutes = request.form.get("workout_minutes", 30, type=int) or 30
        workout_minutes = max(5, min(180, workout_minutes))
        workout_frequency = request.form.get("workout_frequency", current_user.workout_frequency or 3, type=int) or 3
        workout_frequency = max(1, min(7, workout_frequency))

        style = (request.form.get("workout_style") or current_user.workout_style or "strength").strip().lower()
        if style not in {"gym", "strength", "yoga"}:
            style = "strength"
        unit = (request.form.get("weight_unit") or current_user.weight_unit or "kg").strip().lower()
        if unit not in {"kg", "lb"}:
            unit = "kg"

        # Support both multi-checkbox `limitations` and comma-separated fallback
        if "limitations_submitted" in request.form:
            lims = [x.strip().lower() for x in request.form.getlist("limitations") if x.strip().lower() in {"knee", "lower_back", "shoulder", "wrist"}]
            limitations_str = ",".join(dict.fromkeys(lims))
        else:
            limitations_str = current_user.limitations or ""

        changed = adult and (height != current_user.height_cm or weight != current_user.weight_kg)
        current_user.name = name
        current_user.age = age
        current_user.height_cm = height
        current_user.weight_kg = weight
        current_user.experience = request.form.get("experience", "beginner")
        current_user.goal = request.form.get("goal", "general fitness")
        current_user.activity_level = request.form.get("activity_level", current_user.activity_level or "moderate")
        current_user.food_preference = request.form.get("food_preference", "any")
        current_user.restrictions = request.form.get("restrictions", "")[:255]
        current_user.allergies = request.form.get("allergies", "")[:255]
        current_user.equipment = request.form.get("equipment", "bodyweight")[:255]
        current_user.workout_minutes = workout_minutes
        current_user.workout_frequency = workout_frequency
        current_user.preferred_categories = request.form.get("preferred_categories", current_user.preferred_categories or "")[:255]
        current_user.avoid_exercises = request.form.get("avoid_exercises", current_user.avoid_exercises or "")[:500]
        current_user.rest_day_required = request.form.get("rest_day_required") == "1"
        current_user.workout_style = style
        current_user.weight_unit = unit
        current_user.limitations = limitations_str

        db.session.commit()
        if changed and (height is not None or weight is not None):
            db.session.add(
                BodyMeasurement(
                    user_id=current_user.id,
                    height_cm=height,
                    weight_kg=weight if adult else None,
                )
            )
            db.session.commit()
        get_or_create_weekly_plan(current_user, force_regenerate=True)
        flash("Profile saved and your weekly daily workout plan was generated. Measurement changes are added to your private history.", "success")
        return redirect(url_for("main.profile"))

    measurements = (
        BodyMeasurement.query.filter_by(user_id=current_user.id)
        .order_by(BodyMeasurement.recorded_at.desc())
        .limit(20)
        .all()
    )
    active_lims = {x.strip().lower() for x in (current_user.limitations or "").split(",") if x.strip()}
    return render_template("profile.html", measurements=measurements, active_lims=active_lims)


@bp.route("/settings")
@login_required
def settings():
    return render_template("settings.html")


@bp.route("/settings/delete-account", methods=["POST"])
@login_required
def delete_account():
    password = request.form.get("password", "")
    confirm_text = (request.form.get("confirm_delete") or "").strip().upper()
    if confirm_text != "DELETE" or not current_user.check_password(password):
        flash("Enter your password and type DELETE to remove your account.", "error")
        return redirect(url_for("main.settings"))

    uid = current_user.id
    device_ids = [d.id for d in WearableDevice.query.filter_by(user_id=uid).all()]
    if device_ids:
        WearableActivity.query.filter(WearableActivity.device_id.in_(device_ids)).delete(synchronize_session=False)
    for road in Roadmap.query.filter_by(user_id=uid).all():
        db.session.delete(road)
    for model in (
        WorkoutFeedback,
        WorkoutPlan,
        FitnessProgress,
        BodyMeasurement,
        AIRecommendation,
        MathematicalValidationLog,
        UserFavorite,
        WearableDevice,
        BanditFeedbackLog,
    ):
        model.query.filter_by(user_id=uid).delete()
    user_row = db.session.get(User, uid)
    logout_user()
    if user_row:
        db.session.delete(user_row)
    db.session.commit()
    flash("Your account and local records have been deleted.", "success")
    return redirect(url_for("main.landing"))
