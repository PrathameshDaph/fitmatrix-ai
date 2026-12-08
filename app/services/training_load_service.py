from datetime import datetime, timedelta
from app.models import WorkoutLog


def _effective_load(log):
    if log.session_load and log.session_load > 0:
        return float(log.session_load)
    rpe = log.rpe if (log.rpe and 1 <= log.rpe <= 10) else 5
    return float(log.duration_min or 0) * float(rpe)


def compute_training_load(user, acwr_low=None, acwr_high=None, as_of_date=None):
    """Compute rolling 7-day acute load, 28-day chronic load, ACWR, and recovery trend."""
    low = float(acwr_low if acwr_low is not None else (getattr(user, "acwr_low", None) or 0.8))
    high = float(acwr_high if acwr_high is not None else (getattr(user, "acwr_high", None) or 1.3))
    if not (0.2 <= low < high <= 3.0):
        raise ValueError("ACWR thresholds must satisfy 0.2 <= low < high <= 3.0.")

    today = as_of_date or datetime.utcnow().date()
    start_window = today - timedelta(days=41)  # 14 trend days + 28-day chronic lookback

    logs = (
        WorkoutLog.query.filter_by(user_id=user.id)
        .filter(WorkoutLog.completed_at >= datetime.combine(start_window, datetime.min.time()))
        .order_by(WorkoutLog.completed_at.asc())
        .all()
    )

    daily_load = {}
    daily_minutes = {}
    daily_sessions = {}
    daily_rpe_sum = {}

    for log in logs:
        d = log.completed_at.date()
        load = _effective_load(log)
        daily_load[d] = daily_load.get(d, 0.0) + load
        daily_minutes[d] = daily_minutes.get(d, 0) + int(log.duration_min or 0)
        daily_sessions[d] = daily_sessions.get(d, 0) + 1
        daily_rpe_sum[d] = daily_rpe_sum.get(d, 0) + int(log.rpe or 5)

    def window_stats(end_date, days):
        total = sum(daily_load.get(end_date - timedelta(days=off), 0.0) for off in range(days))
        avg = total / days
        return round(total, 1), round(avg, 2)

    acute_total, acute_avg = window_stats(today, 7)
    chronic_total, chronic_avg = window_stats(today, 28)

    # Check how many distinct days in the last 28 days actually have logs
    active_days_28 = sum(1 for off in range(28) if daily_sessions.get(today - timedelta(days=off), 0) > 0)
    active_days_7 = sum(1 for off in range(7) if daily_sessions.get(today - timedelta(days=off), 0) > 0)
    insufficient_history = active_days_28 < 4 or chronic_avg <= 0

    if chronic_avg > 0:
        acwr = round(acute_avg / chronic_avg, 2)
    else:
        acwr = None

    # Consecutive training days ending today or yesterday
    consecutive_days = 0
    for off in range(0, 14):
        if daily_sessions.get(today - timedelta(days=off), 0) > 0:
            consecutive_days += 1
        elif off == 0:
            # Today hasn't been logged yet; check streak ending yesterday
            continue
        else:
            break

    # Recovery trend for the last 14 days
    trend = []
    for off in range(13, -1, -1):
        d = today - timedelta(days=off)
        _, a7 = window_stats(d, 7)
        _, c28 = window_stats(d, 28)
        ratio = round(a7 / c28, 2) if c28 > 0 else None
        day_sess = daily_sessions.get(d, 0)
        avg_rpe = round(daily_rpe_sum[d] / day_sess, 1) if day_sess else 0
        trend.append({
            "date": d.isoformat(),
            "label": d.strftime("%b %d"),
            "load": round(daily_load.get(d, 0.0), 1),
            "minutes": daily_minutes.get(d, 0),
            "avg_rpe": avg_rpe,
            "acute_avg": a7,
            "chronic_avg": c28,
            "acwr": ratio,
        })

    if acwr is None:
        band_status = "No baseline yet"
        band_tone = "neutral"
        recommendation = "Log workouts with duration and RPE over at least a week to establish a rolling 28-day chronic baseline."
    elif insufficient_history:
        band_status = "Early baseline (limited history)"
        band_tone = "neutral"
        recommendation = (
            f"ACWR = {acwr} (computed from {active_days_28} active day(s) in the last 28 days). "
            "Continue logging consistently before interpreting rolling ratios."
        )
    elif acwr > high:
        band_status = f"Above illustrative band (> {high})"
        band_tone = "warning"
        recommendation = "Recent 7-day load is elevated relative to your 28-day average. Consider scheduling a rest or gentle mobility day."
    elif acwr < low:
        band_status = f"Below illustrative band (< {low})"
        band_tone = "info"
        recommendation = "Recent 7-day load is lower than your 28-day average. Resume gradually at a comfortable pace if feeling rested."
    else:
        band_status = f"Within illustrative band ({low} – {high})"
        band_tone = "ok"
        recommendation = "Recent 7-day load is balanced relative to your 28-day rolling baseline."

    rest_recommended = bool(
        getattr(user, "rest_day_required", False)
        or (acwr is not None and not insufficient_history and acwr > high)
        or consecutive_days >= 5
    )

    if consecutive_days >= 5 and not (acwr is not None and acwr > high):
        recommendation += f" You have logged {consecutive_days} consecutive active days; a planned rest day may support recovery."

    return {
        "averaging_convention": "Daily average over rolling 7-day (Acute = sum_7d / 7) and 28-day (Chronic = sum_28d / 28) windows; ACWR = Acute_avg / Chronic_avg.",
        "formula": "Session Load = Duration (min) × RPE (1–10); ACWR = (7-day Load / 7) ÷ (28-day Load / 28)",
        "acute_total_7d": acute_total,
        "acute_avg_7d": acute_avg,
        "chronic_total_28d": chronic_total,
        "chronic_avg_28d": chronic_avg,
        "acwr": acwr,
        "thresholds": {"low": low, "high": high},
        "active_days_7d": active_days_7,
        "active_days_28d": active_days_28,
        "consecutive_active_days": consecutive_days,
        "insufficient_history": insufficient_history,
        "band_status": band_status,
        "band_tone": band_tone,
        "rest_recommended": rest_recommended,
        "recommendation": recommendation,
        "trend": trend,
        "disclaimer": (
            "Monitoring heuristic only: ACWR is NOT a guaranteed injury predictor or universally validated clinical safety threshold. "
            "Being inside an illustrative band never guarantees medical safety."
        ),
    }
