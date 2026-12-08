import math
import numpy as np
from sklearn.linear_model import Ridge
from app.extensions import db
from app.models import Exercise, BanditFeedbackLog
from app.mathematics.set_theory import analyze_exercise_sets

ARMS = ["Cardio", "Strength", "Mobility", "Bodyweight"]
FEEDBACK_REWARDS = {
    "completed_liked": 1.0,
    "completed": 0.8,
    "neutral": 0.5,
    "skipped": 0.1,
    "too_hard": 0.0,
}


def constrained_recommendation_solve(user, max_minutes=None, max_load=None):
    """Exact 0-1 constrained selection maximizing goal-utility subject to time, load, equipment, and avoid constraints."""
    equipment = [x.strip().lower() for x in (user.equipment or "bodyweight").split(",") if x.strip()] or ["bodyweight"]
    exp = (user.experience or "beginner").lower()
    allowed_diff = {"beginner"} if exp == "beginner" else {"beginner", "intermediate"} if exp == "intermediate" else {"beginner", "intermediate", "advanced"}
    avoid_names = [x.strip() for x in (getattr(user, "avoid_exercises", "") or "").split(",") if x.strip()]
    goal = (user.goal or "general fitness").lower()

    t_limit = max(5, min(int(max_minutes or user.workout_minutes or 30), 180))
    l_limit = max(20.0, float(max_load or (t_limit * 6.0)))

    all_exercises = Exercise.query.order_by(Exercise.id).all()
    set_info = analyze_exercise_sets(all_exercises, equipment, goal, allowed_diff, avoid_names)
    eligible_names = set(set_info["eligible"])
    pool = [e for e in all_exercises if e.name in eligible_names]

    # Assign deterministic utility & estimated load per exercise
    items = []
    for ex in pool:
        goal_bonus = 3.0 if goal in (ex.goal_tags or "").lower() else 1.0
        phase_bonus = 1.5 if ex.phase == "main" else 1.0
        utility = round(goal_bonus + phase_bonus + min(2.0, (ex.duration_min or 5) / 10.0), 2)
        est_rpe = 6.0 if ex.difficulty == "advanced" else (5.0 if ex.difficulty == "intermediate" else 4.0)
        est_load = round((ex.duration_min or 5) * est_rpe, 1)
        items.append({
            "id": ex.id,
            "name": ex.name,
            "category": ex.category,
            "duration_min": int(ex.duration_min or 5),
            "estimated_load": est_load,
            "utility": utility,
            "equipment": ex.equipment,
            "difficulty": ex.difficulty,
        })

    # Exact branch-and-bound / DP over <= 20 items (cap at 18 for fast exact search)
    candidates = items[:18]
    best_score = -1.0
    best_subset = []

    def search(idx, cur_time, cur_load, cur_util, chosen):
        nonlocal best_score, best_subset
        if cur_util > best_score and len(chosen) <= 5:
            best_score = cur_util
            best_subset = list(chosen)
        if idx >= len(candidates) or len(chosen) >= 5:
            return
        # Upper bound pruning
        rem_util = sum(c["utility"] for c in candidates[idx:idx + (5 - len(chosen))])
        if cur_util + rem_util <= best_score:
            return
        item = candidates[idx]
        if cur_time + item["duration_min"] <= t_limit and cur_load + item["estimated_load"] <= l_limit:
            chosen.append(item)
            search(idx + 1, cur_time + item["duration_min"], cur_load + item["estimated_load"], cur_util + item["utility"], chosen)
            chosen.pop()
        search(idx + 1, cur_time, cur_load, cur_util, chosen)

    search(0, 0, 0.0, 0.0, [])
    chosen_ids = {x["id"] for x in best_subset}
    total_time = sum(x["duration_min"] for x in best_subset)
    total_load = round(sum(x["estimated_load"] for x in best_subset), 1)
    rejected = [
        {"name": it["name"], "reason": "Excluded to stay within time/load budget or 5-exercise cap for maximum utility"}
        for it in candidates if it["id"] not in chosen_ids
    ]

    return {
        "constraints": {
            "max_duration_min": t_limit,
            "max_session_load": l_limit,
            "equipment": equipment,
            "allowed_difficulties": sorted(allowed_diff),
            "avoided": avoid_names,
        },
        "eligible_count": len(pool),
        "selected": best_subset,
        "total_duration_min": total_time,
        "total_estimated_load": total_load,
        "objective_utility": round(best_score if best_score > 0 else 0.0, 2),
        "constraints_satisfied": total_time <= t_limit and total_load <= l_limit,
        "rejected_summary": rejected[:6],
    }


def _compute_ucb_arms(logs):
    counts = {arm: 0 for arm in ARMS}
    reward_sums = {arm: 0.0 for arm in ARMS}
    for row in logs:
        if row.category in counts:
            counts[row.category] += 1
            reward_sums[row.category] += float(row.reward)

    total_rounds = sum(counts.values())
    next_t = total_rounds + 1
    arm_stats = []
    for arm in ARMS:
        n = counts[arm]
        if n == 0:
            mean_r = 0.0
            bonus = float("inf")
            ucb = float("inf")
        else:
            mean_r = reward_sums[arm] / n
            bonus = math.sqrt((2.0 * math.log(max(1, next_t))) / n)
            ucb = mean_r + bonus
        arm_stats.append({
            "category": arm,
            "pulls": n,
            "empirical_reward": round(mean_r, 3),
            "exploration_bonus": None if math.isinf(bonus) else round(bonus, 3),
            "ucb_score": None if math.isinf(ucb) else round(ucb, 3),
            "unexplored": n == 0,
        })

    # Choose highest UCB (unexplored arms first deterministically)
    best = max(
        arm_stats,
        key=lambda a: (1 if a["unexplored"] else 0, a["ucb_score"] if a["ucb_score"] is not None else 0.0),
    )
    return arm_stats, best, total_rounds


def get_ucb_bandit_state(user):
    """Return user's interactive UCB1 bandit state plus deterministic simulation benchmark."""
    logs = (
        BanditFeedbackLog.query.filter_by(user_id=user.id)
        .order_by(BanditFeedbackLog.round_num.asc(), BanditFeedbackLog.id.asc())
        .all()
    )
    arm_stats, next_choice, total_rounds = _compute_ucb_arms(logs)
    sim = run_ucb_simulation_benchmark(rounds=40, seed=42)

    return {
        "total_rounds": total_rounds,
        "next_recommended_arm": next_choice["category"],
        "next_ucb_score": next_choice["ucb_score"],
        "arm_stats": arm_stats,
        "history": [
            {
                "round": r.round_num,
                "category": r.category,
                "ucb_score": r.ucb_score,
                "estimated_reward": r.estimated_reward,
                "reward": r.reward,
                "feedback": r.feedback_label,
            }
            for r in logs[-15:]
        ],
        "reward_definition": {
            "completed_liked": 1.0,
            "completed": 0.8,
            "neutral": 0.5,
            "skipped": 0.1,
            "too_hard": 0.0,
        },
        "simulation_benchmark": sim,
        "assumptions_note": (
            "Experimental research module: UCB1 assumes stationary, independent bounded rewards in [0, 1]. "
            "Real user preferences drift over time, so theoretical regret bounds from the simulation benchmark "
            "do NOT guarantee convergence in production recommendations."
        ),
    }


def record_ucb_feedback(user, category, feedback_label):
    if category not in ARMS:
        raise ValueError(f"Category must be one of {ARMS}")
    if feedback_label not in FEEDBACK_REWARDS:
        raise ValueError(f"Feedback must be one of {list(FEEDBACK_REWARDS.keys())}")

    logs = BanditFeedbackLog.query.filter_by(user_id=user.id).all()
    arm_stats, _, total_rounds = _compute_ucb_arms(logs)
    stat = next(a for a in arm_stats if a["category"] == category)
    ucb_val = stat["ucb_score"] if stat["ucb_score"] is not None else 999.0
    reward = FEEDBACK_REWARDS[feedback_label]

    entry = BanditFeedbackLog(
        user_id=user.id,
        round_num=total_rounds + 1,
        category=category,
        ucb_score=round(float(ucb_val), 4),
        estimated_reward=stat["empirical_reward"],
        reward=reward,
        feedback_label=feedback_label,
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def reset_ucb_history(user):
    BanditFeedbackLog.query.filter_by(user_id=user.id).delete()
    db.session.commit()


def run_ucb_simulation_benchmark(rounds=40, seed=42):
    """Compare UCB1 vs uniform random selection on a fixed synthetic stationary reward model."""
    rng = np.random.default_rng(seed)
    true_means = {"Cardio": 0.78, "Strength": 0.62, "Mobility": 0.48, "Bodyweight": 0.55}
    best_mean = max(true_means.values())

    counts = {a: 0 for a in ARMS}
    sums = {a: 0.0 for a in ARMS}
    ucb_regret = []
    rand_regret = []
    cum_u = 0.0
    cum_r = 0.0

    for t in range(1, rounds + 1):
        # UCB1 pull
        unpulled = [a for a in ARMS if counts[a] == 0]
        if unpulled:
            chosen = unpulled[0]
        else:
            chosen = max(ARMS, key=lambda a: (sums[a] / counts[a]) + math.sqrt(2.0 * math.log(t) / counts[a]))
        reward = float(rng.random() < true_means[chosen])
        counts[chosen] += 1
        sums[chosen] += reward
        cum_u += best_mean - true_means[chosen]
        ucb_regret.append(round(cum_u, 3))

        # Random baseline pull
        rand_arm = ARMS[int(rng.integers(0, len(ARMS)))]
        cum_r += best_mean - true_means[rand_arm]
        rand_regret.append(round(cum_r, 3))

    return {
        "rounds": rounds,
        "true_means_simulation": true_means,
        "ucb_cumulative_regret": ucb_regret,
        "random_cumulative_regret": rand_regret,
        "final_ucb_regret": ucb_regret[-1] if ucb_regret else 0.0,
        "final_random_regret": rand_regret[-1] if rand_regret else 0.0,
        "arm_pull_counts": counts,
    }


def run_split_conformal_experiment(confidence=0.90, seed=42):
    """Split-conformal prediction on a strictly separated Train / Calibration / Test synthetic workload dataset."""
    confidence = float(confidence)
    if not (0.50 <= confidence <= 0.99):
        raise ValueError("Confidence level must be between 0.50 and 0.99.")
    alpha = 1.0 - confidence

    rng = np.random.default_rng(seed)
    n_train, n_cal, n_test = 120, 80, 80
    n_total = n_train + n_cal + n_test

    # Synthetic exercise session features: [duration_min, rpe, met] -> target: workload_score
    durations = rng.uniform(10, 60, n_total)
    rpes = rng.uniform(2, 9, n_total)
    mets = rng.uniform(2.5, 7.5, n_total)
    noise = rng.normal(0, 14.0, n_total)
    X = np.column_stack([durations, rpes, mets])
    y = durations * rpes + 2.5 * mets + noise

    # Strict disjoint partition (exchangeable i.i.d. draws)
    X_train, y_train = X[:n_train], y[:n_train]
    X_cal, y_cal = X[n_train:n_train + n_cal], y[n_train:n_train + n_cal]
    X_test, y_test = X[n_train + n_cal:], y[n_train + n_cal:]

    model = Ridge(alpha=1.0)
    model.fit(X_train, y_train)

    # Nonconformity scores on calibration set ONLY
    cal_preds = model.predict(X_cal)
    cal_scores = np.abs(y_cal - cal_preds)
    sorted_scores = np.sort(cal_scores)

    # Finite-sample conformal quantile index: ceil((n_cal + 1) * (1 - alpha))
    q_rank = min(n_cal, max(1, math.ceil((n_cal + 1) * (1.0 - alpha))))
    q_hat = float(sorted_scores[q_rank - 1])

    # Evaluate empirical coverage on strictly held-out test set
    test_preds = model.predict(X_test)
    lower = test_preds - q_hat
    upper = test_preds + q_hat
    covered = (y_test >= lower) & (y_test <= upper)
    empirical_coverage = float(np.mean(covered))

    sample_intervals = []
    for i in range(min(8, n_test)):
        sample_intervals.append({
            "duration_min": round(float(X_test[i, 0]), 1),
            "rpe": round(float(X_test[i, 1]), 1),
            "predicted_score": round(float(test_preds[i]), 1),
            "interval_low": round(float(lower[i]), 1),
            "interval_high": round(float(upper[i]), 1),
            "actual_score": round(float(y_test[i]), 1),
            "covered": bool(covered[i]),
        })

    return {
        "target_name": "Synthetic Session Workload Score (duration × RPE + 2.5 × MET + noise)",
        "partition_sizes": {"train": n_train, "calibration": n_cal, "test": n_test},
        "confidence_level": round(confidence, 2),
        "alpha": round(alpha, 2),
        "quantile_rank": q_rank,
        "conformal_quantile_q": round(q_hat, 2),
        "empirical_test_coverage": round(empirical_coverage, 4),
        "empirical_coverage_pct": round(empirical_coverage * 100, 1),
        "calibration_score_summary": {
            "min": round(float(np.min(cal_scores)), 2),
            "median": round(float(np.median(cal_scores)), 2),
            "max": round(float(np.max(cal_scores)), 2),
        },
        "sample_test_intervals": sample_intervals,
        "exchangeability_note": (
            "Split-conformal coverage guarantees P(Y_test ∈ [ŷ - q, ŷ + q]) ≥ 1 - α when calibration and test samples "
            "are exchangeable (e.g., i.i.d. draws from the same distribution). This synthetic-data calibration experiment "
            "does NOT provide clinical confidence or a guarantee of injury prevention."
        ),
    }
