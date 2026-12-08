from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.routes import bp
from app.extensions import db
from app.models import WearableDevice, WearableActivity, FitnessProgress
from app.services.wearable_service import ADAPTER_REGISTRY, parse_wearable_csv


@bp.route("/wearable", methods=["GET", "POST"])
@login_required
def wearable():
    is_adult = (current_user.age or 0) >= 18

    if request.method == "POST":
        action = request.form.get("action", "manual")

        if action == "csv_import":
            provider = request.form.get("provider", "csv_import").strip() or "csv_import"
            file = request.files.get("csv_file")
            if not file or not file.filename:
                flash("Select a CSV file to import.", "error")
                return redirect(url_for("main.wearable"))
            try:
                text = file.read().decode("utf-8-sig")
                parsed_rows = parse_wearable_csv(text, provider=provider, is_adult=is_adult)
            except (UnicodeDecodeError, ValueError) as exc:
                flash(f"CSV import failed: {exc}", "error")
                return redirect(url_for("main.wearable"))

            device = WearableDevice.query.filter_by(user_id=current_user.id, provider=provider).first()
            if not device:
                device = WearableDevice(
                    user_id=current_user.id,
                    name=f"{provider.replace('_', ' ').title()} CSV",
                    provider=provider,
                    mode="csv_import",
                    connected=False,
                )
                db.session.add(device)
                db.session.flush()
            now = datetime.utcnow()
            device.last_synced_at = now
            for r in parsed_rows:
                db.session.add(WearableActivity(device_id=device.id, is_demo=False, **r))
                db.session.add(
                    FitnessProgress(
                        user_id=current_user.id,
                        steps=r["steps"],
                        active_minutes=r["active_minutes"],
                        estimated_kcal=r["estimated_kcal"] or 0.0,
                        source=r["source_label"],
                        recorded_at=r["recorded_at"],
                    )
                )
            db.session.commit()
            flash(f"Imported {len(parsed_rows)} wearable record(s) from CSV ({provider}).", "success")
            return redirect(url_for("main.wearable"))

        # Manual wearable entry
        steps = request.form.get("steps", type=int)
        minutes = request.form.get("active_minutes", type=int)
        heart = request.form.get("heart_rate", type=int)
        hrv = request.form.get("hrv_ms", type=float)
        sleep_hrs = request.form.get("sleep_hours", type=float)
        kcal = request.form.get("calories_burned", type=float) if is_adult else None

        invalid = (
            steps is None
            or minutes is None
            or steps < 0
            or minutes < 0
            or steps > 150000
            or minutes > 1440
            or (heart is not None and not 30 <= heart <= 240)
            or (hrv is not None and not 5 <= hrv <= 300)
            or (sleep_hrs is not None and not 0 <= sleep_hrs <= 24)
            or (kcal is not None and not 0 <= kcal <= 15000)
        )
        if invalid:
            flash("Enter valid activity values (steps, active minutes, HR 30-240, HRV 5-300, sleep 0-24h).", "error")
        else:
            sleep_minutes = int(round(sleep_hrs * 60)) if sleep_hrs is not None else None
            device = WearableDevice.query.filter_by(user_id=current_user.id, mode="manual").first()
            if not device:
                device = WearableDevice(user_id=current_user.id, name="Manual activity", provider="manual", mode="manual", connected=False)
                db.session.add(device)
                db.session.flush()
            device.last_synced_at = datetime.utcnow()
            db.session.add(
                WearableActivity(
                    device_id=device.id,
                    steps=steps,
                    active_minutes=minutes,
                    heart_rate=heart,
                    hrv_ms=hrv,
                    sleep_minutes=sleep_minutes,
                    estimated_kcal=kcal,
                    source_label="manual",
                    is_demo=False,
                )
            )
            db.session.add(
                FitnessProgress(
                    user_id=current_user.id,
                    steps=steps,
                    active_minutes=minutes,
                    estimated_kcal=kcal or 0.0,
                    source="manual",
                )
            )
            db.session.commit()
            flash("Manual activity saved.", "success")
        return redirect(url_for("main.wearable"))

    devices = WearableDevice.query.filter_by(user_id=current_user.id).all()
    activities = (
        WearableActivity.query.join(WearableDevice)
        .filter(WearableDevice.user_id == current_user.id)
        .order_by(WearableActivity.recorded_at.desc())
        .limit(25)
        .all()
    )
    adapters = [a.auth_status() for a in ADAPTER_REGISTRY.values()]
    last_sync = max((d.last_synced_at for d in devices if d.last_synced_at), default=None)
    return render_template(
        "wearable.html",
        devices=devices,
        activities=activities,
        adapters=adapters,
        last_sync=last_sync,
        is_adult=is_adult,
    )
