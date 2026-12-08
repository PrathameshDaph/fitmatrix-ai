"""FitPath progress analytics: week streaks, 9 badges, milestones, calendar heat map, personal bests."""

import calendar
from datetime import datetime, timedelta
from app.models import WorkoutLog
from app.services.weekly_plan_service import from_kg, user_style


MILESTONES = [1, 5, 10, 25, 50, 100]
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _monday_of(d):
    return d - timedelta(days=d.weekday())


def week_streak(log_dates, today=None):
    """Consecutive weeks with >=1 workout (current week only required if trained so far)."""
    ref = today or datetime.utcnow().date()
    weeks = {_monday_of(d) for d in log_dates}
    cursor = _monday_of(ref)
    if cursor not in weeks:
        cursor = cursor - timedelta(days=7)
    streak = 0
    while cursor in weeks:
        streak += 1
        cursor = cursor - timedelta(days=7)
    return streak


def longest_week_streak(log_dates):
    weeks = sorted({_monday_of(d) for d in log_dates})
    best = 0
    run = 0
    prev = None
    for w in weeks:
        run = (run + 1) if (prev is not None and (w - prev).days == 7) else 1
        best = max(best, run)
        prev = w
    return best


def compute_fitpath_progress(user, today=None):
    ref = today or datetime.utcnow().date()
    logs = (
        WorkoutLog.query.filter_by(user_id=user.id)
        .order_by(WorkoutLog.completed_at.desc())
        .all()
    )
    count_by_date = {}
    dates = []
    minutes = 0
    volume_kg = 0.0
    longest_hold = 0
    best_lifts = {}

    for lg in logs:
        d = lg.completed_at.date()
        iso = d.isoformat()
        count_by_date[iso] = count_by_date.get(iso, 0) + 1
        dates.append(d)
        minutes += lg.duration_min or 0
        amt = lg.amount_done if lg.amount_done is not None else (lg.reps or 0)
        if lg.weight_kg and lg.weight_kg > 0 and amt > 0:
            volume_kg += float(lg.weight_kg) * amt * max(1, lg.sets or 2)
        if lg.category == "Mobility" and amt > longest_hold:
            longest_hold = amt
        if lg.weight_kg and lg.weight_kg > 0:
            key = lg.exercise_name
            prev = best_lifts.get(key)
            if not prev or lg.weight_kg > prev["weight_kg"]:
                best_lifts[key] = {
                    "exercise_name": key,
                    "weight_kg": float(lg.weight_kg),
                    "date": iso,
                }

    units = getattr(user, "weight_unit", None) or "kg"
    for b in best_lifts.values():
        b["weight_display"] = f"{from_kg(b['weight_kg'], units)} {units}"

    cur_streak = week_streak(dates, ref)
    long_streak = max(cur_streak, longest_week_streak(dates))
    workout_days = len(count_by_date)
    stats = {
        "workout_days": workout_days,
        "exercises_done": len(logs),
        "minutes": minutes,
        "volume_kg": round(volume_kg),
        "volume_display": round(from_kg(volume_kg, units) or 0) if volume_kg else 0,
        "units": units,
        "longest_hold_seconds": longest_hold,
        "current_streak": cur_streak,
        "longest_streak": long_streak,
        "count_by_date": count_by_date,
        "style": user_style(user),
    }

    badges = [
        {"id": "first", "title": "First workout", "hint": "Finish one exercise", "earned": workout_days >= 1},
        {"id": "w5", "title": "5 workouts", "hint": "Train on 5 different days", "earned": workout_days >= 5},
        {"id": "w10", "title": "10 workouts", "hint": "Train on 10 different days", "earned": workout_days >= 10},
        {"id": "w25", "title": "25 workouts", "hint": "Train on 25 different days", "earned": workout_days >= 25},
        {"id": "s2", "title": "2-week streak", "hint": "Train 2 weeks in a row", "earned": long_streak >= 2},
        {"id": "s4", "title": "4-week streak", "hint": "Train 4 weeks in a row", "earned": long_streak >= 4},
        {"id": "s8", "title": "8-week streak", "hint": "Train 8 weeks in a row", "earned": long_streak >= 8},
        {"id": "h1", "title": "1 hour trained", "hint": "60 minutes in total", "earned": minutes >= 60},
        {"id": "h5", "title": "5 hours trained", "hint": "300 minutes in total", "earned": minutes >= 300},
    ]

    nxt_target = next((m for m in MILESTONES if m > workout_days), None)
    if nxt_target is None:
        milestone = None
    else:
        prev_target = max([m for m in MILESTONES if m <= workout_days] or [0])
        milestone = {
            "target": nxt_target,
            "remaining": nxt_target - workout_days,
            "pct": round(100 * (workout_days - prev_target) / (nxt_target - prev_target)),
        }

    sorted_bests = sorted(best_lifts.values(), key=lambda x: (x["date"], x["weight_kg"]), reverse=True)
    return {
        "stats": stats,
        "badges": badges,
        "earned_count": sum(1 for b in badges if b["earned"]),
        "milestone": milestone,
        "best_lifts": sorted_bests,
    }


def month_heatmap(year, month, count_by_date):
    """Build Monday-first weeks matrix for a month calendar heat map."""
    first_wd, days_in_month = calendar.monthrange(year, month)
    cells = [None] * first_wd
    active_days = 0
    for day in range(1, days_in_month + 1):
        iso = f"{year:04d}-{month:02d}-{day:02d}"
        cnt = count_by_date.get(iso, 0)
        if cnt > 0:
            active_days += 1
        lvl = 0 if cnt <= 0 else (1 if cnt <= 2 else (2 if cnt <= 5 else 3))
        cells.append({"iso": iso, "day": day, "count": cnt, "level": lvl})
    while len(cells) % 7 != 0:
        cells.append(None)
    weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)]
    return {
        "label": f"{MONTH_NAMES[month - 1]} {year}",
        "year": year,
        "month": month,
        "weeks": weeks,
        "active_days": active_days,
    }


def parse_month_param(param, today=None):
    ref = today or datetime.utcnow().date()
    if param and len(param) == 7 and param[4] == "-":
        try:
            y, m = int(param[:4]), int(param[5:])
            if 2020 <= y <= ref.year and 1 <= m <= 12 and (y, m) <= (ref.year, ref.month):
                return y, m
        except ValueError:
            pass
    return ref.year, ref.month
