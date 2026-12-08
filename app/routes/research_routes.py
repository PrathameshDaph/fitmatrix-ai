from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from app.routes import bp
from app.extensions import db
from app.services.training_load_service import compute_training_load
from app.services.research_service import (
    constrained_recommendation_solve,
    get_ucb_bandit_state,
    record_ucb_feedback,
    reset_ucb_history,
    run_split_conformal_experiment,
)


@bp.route("/recovery", methods=["GET", "POST"])
@login_required
def recovery():
    if request.method == "POST":
        low = request.form.get("acwr_low", type=float)
        high = request.form.get("acwr_high", type=float)
        if low is None or high is None or not (0.2 <= low < high <= 3.0):
            flash("ACWR thresholds must satisfy 0.2 <= low < high <= 3.0.", "error")
        else:
            current_user.acwr_low = round(low, 2)
            current_user.acwr_high = round(high, 2)
            db.session.commit()
            flash("Illustrative ACWR monitoring thresholds updated.", "success")
        return redirect(url_for("main.recovery"))

    load_data = compute_training_load(current_user)
    return render_template("recovery.html", load_data=load_data)


@bp.route("/api/training-load")
@login_required
def training_load_api():
    low = request.args.get("low", type=float)
    high = request.args.get("high", type=float)
    try:
        data = compute_training_load(current_user, acwr_low=low, acwr_high=high)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify(data)


@bp.route("/research", methods=["GET", "POST"])
@login_required
def research():
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "bandit_feedback":
            category = request.form.get("category", "")
            feedback = request.form.get("feedback", "")
            try:
                record_ucb_feedback(current_user, category, feedback)
                flash(f"Recorded UCB feedback ({feedback}) for {category}.", "success")
            except ValueError as exc:
                flash(str(exc), "error")
            return redirect(url_for("main.research"))
        if action == "bandit_reset":
            reset_ucb_history(current_user)
            flash("Cleared UCB bandit interaction history.", "success")
            return redirect(url_for("main.research"))

    max_min = request.args.get("max_minutes", type=int) or current_user.workout_minutes or 30
    max_load = request.args.get("max_load", type=float) or float(max_min * 6)
    confidence = request.args.get("confidence", type=float) or 0.90
    if not (0.50 <= confidence <= 0.99):
        confidence = 0.90

    constrained = constrained_recommendation_solve(current_user, max_minutes=max_min, max_load=max_load)
    bandit = get_ucb_bandit_state(current_user)
    conformal = run_split_conformal_experiment(confidence=confidence)

    return render_template(
        "research.html",
        constrained=constrained,
        bandit=bandit,
        conformal=conformal,
        max_min=max_min,
        max_load=max_load,
        confidence=confidence,
    )


@bp.route("/api/research/constrained")
@login_required
def research_constrained_api():
    max_min = request.args.get("max_minutes", type=int)
    max_load = request.args.get("max_load", type=float)
    return jsonify(constrained_recommendation_solve(current_user, max_minutes=max_min, max_load=max_load))


@bp.route("/api/research/bandit", methods=["GET", "POST"])
@login_required
def research_bandit_api():
    if request.method == "POST":
        payload = request.get_json(silent=True) or request.form
        if payload.get("action") == "reset":
            reset_ucb_history(current_user)
            return jsonify(get_ucb_bandit_state(current_user))
        try:
            record_ucb_feedback(current_user, payload.get("category", ""), payload.get("feedback", ""))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    return jsonify(get_ucb_bandit_state(current_user))


@bp.route("/api/research/conformal")
@login_required
def research_conformal_api():
    conf = request.args.get("confidence", 0.90, type=float)
    try:
        return jsonify(run_split_conformal_experiment(confidence=conf))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
