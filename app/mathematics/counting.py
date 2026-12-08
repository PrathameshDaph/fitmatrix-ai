import math
from itertools import combinations


def sum_rule(*counts):
    if any(n < 0 for n in counts):
        raise ValueError("counts must be nonnegative")
    return sum(counts)


def product_rule(*counts):
    if any(n < 0 for n in counts):
        raise ValueError("counts must be nonnegative")
    return math.prod(counts)


def factorial(n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    return math.factorial(n)


def permutations(n, r=None):
    r = n if r is None else r
    if n < 0 or r < 0 or r > n:
        raise ValueError("Require 0 <= r <= n")
    return math.perm(n, r)


def choose(n, r):
    if n < 0 or r < 0 or r > n:
        raise ValueError("Require 0 <= r <= n")
    return math.comb(n, r)


def binomial_coefficients(n):
    return [choose(n, k) for k in range(n + 1)]


def combinations_of(items, r):
    if len(items) > 40:
        raise ValueError("Input limited to 40 items")
    return list(combinations(items, r))


def pigeonhole(objects, boxes):
    if boxes <= 0 or objects < 0:
        raise ValueError("Invalid objects or boxes")
    return (objects + boxes - 1) // boxes


def inclusion_exclusion(a, b):
    return len(set(a)) + len(set(b)) - len(set(a) & set(b))


def derangements(n):
    if n < 0:
        raise ValueError("n must be nonnegative")
    d = [1, 0]
    for k in range(2, n + 1):
        d.append((k - 1) * (d[k - 1] + d[k - 2]))
    return d[n]


def workout_combination_count(n, r):
    return choose(n, r)


def count_weekly_plans(day_pools):
    """Product rule over training days: prod C(available, picks)."""
    total = 1
    for d in (day_pools or []):
        avail = d["available"] if isinstance(d, dict) else d.available
        picks = d["picks"] if isinstance(d, dict) else d.picks
        if picks <= avail and avail >= 0 and picks >= 0:
            total *= choose(avail, picks)
        else:
            return 0
    return total


def analyze_workout_combinatorics(eligible_exercises, select_k=3, weekly_sessions=5):
    """Apply combinations, permutations, pigeonhole, inclusion-exclusion, and derangements to eligible workouts."""
    names = [e.name for e in eligible_exercises]
    n = len(names)
    r = min(max(1, select_k), n) if n > 0 else 0

    comb_count = choose(n, r) if n > 0 else 0
    perm_count = permutations(n, r) if n > 0 else 0
    derange_count = derangements(r) if r > 0 else 1

    # Pigeonhole principle: distributing weekly_sessions across unique muscle groups present
    muscle_groups = sorted({e.muscle_group for e in eligible_exercises})
    m_boxes = max(1, len(muscle_groups))
    min_per_muscle = pigeonhole(max(0, weekly_sessions), m_boxes)

    # Inclusion-exclusion between Strength/Bodyweight and Cardio/Mobility sets
    upper_or_strength = {e.name for e in eligible_exercises if e.category in {"Strength", "Bodyweight"}}
    cardio_or_mob = {e.name for e in eligible_exercises if e.category in {"Cardio", "Mobility"}}
    ie_total = inclusion_exclusion(upper_or_strength, cardio_or_mob)

    sample_combos = [list(c) for c in combinations_of(names[:12], r)][:5] if n >= r > 0 else []

    return {
        "eligible_count_n": n,
        "requested_k": select_k,
        "effective_k": r,
        "combinations_C_n_k": comb_count,
        "combination_formula": f"C({n}, {r}) = {n}! / ({r}! · ({n}-{r})!) = {comb_count}" if n > 0 else "No eligible exercises (n = 0)",
        "permutations_P_n_k": perm_count,
        "permutation_formula": f"P({n}, {r}) = {n}! / ({n}-{r})! = {perm_count}" if n > 0 else "0",
        "derangements_D_k": derange_count,
        "derangement_explanation": f"!{r} = {derange_count} ways to reorder {r} exercises so none stays in its previous position.",
        "pigeonhole": {
            "sessions": weekly_sessions,
            "muscle_groups_count": m_boxes,
            "muscle_groups": muscle_groups,
            "minimum_repeated_group_sessions": min_per_muscle,
            "explanation": f"Scheduling {weekly_sessions} sessions across {m_boxes} muscle groups guarantees at least ⌈{weekly_sessions}/{m_boxes}⌉ = {min_per_muscle} session(s) on one muscle group.",
        },
        "inclusion_exclusion": {
            "strength_or_bodyweight_count": len(upper_or_strength),
            "cardio_or_mobility_count": len(cardio_or_mob),
            "union_count": ie_total,
        },
        "sample_combinations": sample_combos,
    }
