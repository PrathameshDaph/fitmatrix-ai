from flask import render_template, jsonify, request
from flask_login import login_required, current_user
from app.routes import bp
from app.models import Exercise, WorkoutPlan, WorkoutLog
from app.mathematics import set_theory, counting, modular_arithmetic, relations, knapsack, logic_engine, recurrence
from app.mathematics.graph_theory import (
    build_fitness_dependency_graph,
    MUSCLE_GROUPS,
    MUSCLE_CONFLICTS,
    optimal_colouring,
    schedule_groups,
)
from app.mathematics.tree_algorithms import (
    build_workout_progression_bst,
    decision_category_with_path,
    huffman_codes,
)
from app.mathematics.validation_engine import validate_exercises
from app.services.recommendation_service import recommend
from app.services.weekly_plan_service import usable_for_user, get_overload_state, ROUTINE_MINUTES


def _build_full_math_payload(user, args=None):
    args = args or {}
    exercises = Exercise.query.order_by(Exercise.id).all()
    plans = WorkoutPlan.query.filter_by(user_id=user.id).order_by(WorkoutPlan.created_at.desc()).limit(2).all()
    ex_map = {e.id: e.name for e in exercises}
    plan_a = [ex_map[eid] for eid in plans[0].id_list if eid in ex_map] if len(plans) >= 1 else []
    plan_b = [ex_map[eid] for eid in plans[1].id_list if eid in ex_map] if len(plans) >= 2 else []

    equip = [x.strip().lower() for x in (args.get("equipment") or user.equipment or "bodyweight").split(",") if x.strip()] or ["bodyweight"]
    exp = (args.get("experience") or user.experience or "beginner").lower()
    allowed_diff = {"beginner"} if exp == "beginner" else {"beginner", "intermediate"} if exp == "intermediate" else {"beginner", "intermediate", "advanced"}
    goal = (args.get("goal") or user.goal or "general fitness").lower()
    avoid = [x.strip() for x in (args.get("avoid") or getattr(user, "avoid_exercises", "") or "").split(",") if x.strip()]

    sets_info = set_theory.analyze_exercise_sets(
        exercises,
        user_equipment=equip,
        user_goal=goal,
        allowed_difficulties=allowed_diff,
        avoid_names=avoid,
        plan_a_names=plan_a,
        plan_b_names=plan_b,
    )
    eligible_pool = [e for e in exercises if e.name in set(sets_info["eligible"])]

    rel_info = relations.analyze_fitness_relations(exercises, plans=plans, user=user)
    graph_info = build_fitness_dependency_graph(
        exercises,
        start_node=args.get("start_node"),
        end_node=args.get("end_node"),
    )

    def _safe_int(key, default, lo, hi):
        raw = args.get(key)
        try:
            val = int(raw) if raw not in (None, "") else default
        except (TypeError, ValueError):
            val = default
        return max(lo, min(hi, val))

    select_k = _safe_int("select_k", 3, 1, 10)
    weekly_sessions = _safe_int("weekly_sessions", getattr(user, "workout_frequency", None) or 5, 1, 14)
    counting_info = counting.analyze_workout_combinatorics(eligible_pool, select_k=select_k, weekly_sessions=weekly_sessions)

    strength_p = _safe_int("strength_period", 3, 1, 30)
    mobility_p = _safe_int("mobility_period", 4, 1, 30)
    day_num = _safe_int("day_number", 14, 1, 365)
    modular_info = modular_arithmetic.analyze_training_cycle_schedule(
        strength_period=strength_p,
        mobility_period=mobility_p,
        day_number=day_num,
    )

    search_min = _safe_int("search_minutes", 10, 1, 180) if args.get("search_minutes") not in (None, "") else None
    bst_info = build_workout_progression_bst(exercises, search_duration=search_min)
    rec = recommend(user)

    # Huffman frequencies from user's workout logs, or exercise category counts if no logs exist
    logs = WorkoutLog.query.filter_by(user_id=user.id).all()
    if logs:
        freq = {}
        for lg in logs:
            freq[lg.exercise_name] = freq.get(lg.exercise_name, 0) + 1
        freq_source = "Your workout log frequencies"
    else:
        freq = {}
        for ex in exercises:
            freq[ex.category] = freq.get(ex.category, 0) + 1
        freq_source = "Exercise library category frequencies (no logs yet)"

    huffman = huffman_codes(freq)
    validation = validate_exercises(
        rec["exercises"],
        equipment=equip,
        difficulties=allowed_diff,
        max_minutes=user.workout_minutes or 30,
        avoid_exercises=avoid,
        rest_day_required=bool(getattr(user, "rest_day_required", False)),
        require_nonempty=False,
    )

    # FitPath discrete math additions: Hasse partial order, swap equivalence, muscle conflict colouring,
    # 0/1 knapsack DP, safety logic rules & truth tables, and adaptive recurrence induction proof.
    usable_fp = usable_for_user(user, all_exercises=exercises)
    prog_edges = relations.progression_edges(exercises)
    all_slugs = [e.slug or e.name for e in exercises if (e.slug or e.name)]
    prog_leq = relations.build_order(all_slugs, prog_edges)
    hasse_cov = relations.hasse_edges(all_slugs, prog_leq)[:12]
    swap_classes = [
        {"key": f"{cls[0].muscle_group} · {cls[0].equipment}", "members": [x.name for x in cls]}
        for cls in relations.swap_equivalence_classes(usable_fp)
        if len(cls) > 1
    ][:8]

    active_groups = [g for g in MUSCLE_GROUPS if any(e.muscle_group.lower() == g for e in usable_fp)] or MUSCLE_GROUPS
    active_conflicts = [(a, b) for a, b in MUSCLE_CONFLICTS if a in active_groups and b in active_groups]
    opt_colour = optimal_colouring(active_groups, active_conflicts)
    day_sched = schedule_groups(active_groups, active_conflicts, min(max(1, weekly_sessions), len(active_groups)))

    cap = max(4, (user.workout_minutes or 30) - ROUTINE_MINUTES)
    knap_pool = usable_fp[:12]
    knap_res = knapsack.knapsack_01(
        [{"id": e.name, "weight": int(e.duration_min or 5), "value": int(getattr(e, "benefit", 5) or 5)} for e in knap_pool],
        cap,
    )

    safety_rules = [
        {
            "id": r["id"],
            "premises": r["premises"],
            "why": r["why"],
            "truth_table": logic_engine.rule_truth_table(r),
        }
        for r in logic_engine.SAFETY_RULES
    ]
    overload_info = get_overload_state(user)
    linear_proof = recurrence.induction_proof(10, 1, check_up_to=8)

    return {
        "sets": sets_info,
        "relations": rel_info,
        "graph": graph_info,
        "trees": {
            "bst": bst_info,
            "decision_tree": decision_category_with_path(goal, exp, equip),
            "ml_decision_path": rec["model"].get("decision_path", []),
            "huffman_codes": huffman,
            "huffman_frequencies": freq,
            "huffman_source": freq_source,
        },
        "counting": counting_info,
        "modular": modular_info,
        "validation": validation,
        "fitpath_math": {
            "hasse_edges": hasse_cov,
            "swap_classes": swap_classes,
            "muscle_colouring": opt_colour,
            "muscle_schedule": day_sched,
            "knapsack": {
                "capacity": cap,
                "chosen": knap_res["chosen_ids"],
                "best_value": knap_res["best_value"],
                "total_weight": knap_res["total_weight"],
            },
            "safety_rules": safety_rules,
            "overload": overload_info,
            "linear_proof": linear_proof,
        },
    }


@bp.route("/mathematics")
@login_required
def mathematics():
    payload = _build_full_math_payload(current_user)
    exercises = Exercise.query.order_by(Exercise.name).all()
    return render_template("mathematics.html", math_data=payload, exercises=exercises)


@bp.route("/api/mathematics/demo")
@login_required
def math_demo():
    payload = _build_full_math_payload(current_user, args=request.args)
    return jsonify({
        "sets": payload["sets"],
        "relations": payload["relations"],
        "workout_combinations": payload["counting"]["combinations_C_n_k"],
        "counting": payload["counting"],
        "schedule_cycle": payload["modular"]["congruence_today"]["is_mobility_day"],
        "modular": payload["modular"],
        "progression_path": payload["graph"]["shortest_path"],
        "graph": payload["graph"],
        "tree_inorder": payload["trees"]["bst"]["inorder"],
        "trees": payload["trees"],
        "compression_demo": payload["trees"]["huffman_codes"],
        "validation": payload["validation"],
        "fitpath_math": payload["fitpath_math"],
    })
