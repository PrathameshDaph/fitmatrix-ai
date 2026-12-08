"""Recurrence relations, mathematical induction proofs, and adaptive overload."""


def overload_recurrence(w0, d, n):
    """W(n) = W(n-1) + d computed iteratively from W(0)."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    w = w0
    for _ in range(1, n + 1):
        w = w + d
    return w


def overload_closed_form(w0, d, n):
    """W(n) = W(0) + n * d directly via the closed-form solution."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("n must be a non-negative integer")
    return w0 + n * d


def overload_plan(w0, d, weeks):
    """Targets for weeks 0..weeks-1 via closed form."""
    return [overload_closed_form(w0, d, n) for n in range(max(0, weeks))]


def induction_proof(w0, d, check_up_to=12):
    """Construct and verify the induction proof that W(n) = W(0) + n*d."""
    all_agree = all(
        overload_recurrence(w0, d, n) == overload_closed_form(w0, d, n)
        for n in range(check_up_to + 1)
    )
    lhs = overload_recurrence(w0, d, 0)
    rhs = overload_closed_form(w0, d, 0)
    return {
        "claim": f"For every week n >= 0: W(n) = {w0} + n·{d}",
        "base": {
            "lhs": lhs,
            "rhs": rhs,
            "holds": lhs == rhs,
            "text": f"Base case (n = 0): W(0) = {w0}, and {w0} + 0·{d} = {rhs}. They match.",
        },
        "hypothesis": f"Assume it holds for some week k: W(k) = {w0} + k·{d}.",
        "step_lines": [
            f"W(k+1) = W(k) + {d}          (the recurrence)",
            f"       = ({w0} + k·{d}) + {d}   (by inductive hypothesis)",
            f"       = {w0} + (k+1)·{d}     (factor {d})",
            "That matches the closed form for week k+1.",
        ],
        "conclusion": "Base case holds and P(k) => P(k+1), so W(n) = W(0) + n·d for all n >= 0.",
        "checked_up_to": check_up_to,
        "all_agree": all_agree,
    }


def step_multiplier(feelings):
    """Map weekly feedback ('easy', 'right', 'hard') to multiplier m in {0, 1, 2}."""
    score = sum(1 if f == "easy" else (-1 if f == "hard" else 0) for f in (feelings or []))
    if score > 0:
        return 2
    if score < 0:
        return 0
    return 1


def multipliers_from_feedback(feelings_by_week, n):
    """Compute multipliers m_1..m_n for weeks 1..n from previous weeks' feedback."""
    fb = feelings_by_week or []
    return [step_multiplier(fb[i] if i < len(fb) else []) for i in range(max(0, n))]


def step_sum(multipliers):
    """S(n) = m_1 + ... + m_n."""
    return sum(multipliers or [])


def adaptive_sequence(w0, d, multipliers):
    """W(0), W(1), ..., W(n) via adaptive recurrence W(i) = W(i-1) + m_i * d."""
    out = [w0]
    for m in (multipliers or []):
        out.append(out[-1] + m * d)
    return out


def adaptive_closed_form(w0, d, multipliers):
    """W(n) = W(0) + d * S(n)."""
    return w0 + d * step_sum(multipliers)


def adaptive_induction_proof(w0, d, multipliers):
    """Construct and verify the induction proof for adaptive overload W(n) = W(0) + d·S(n)."""
    mults = list(multipliers or [])
    seq = adaptive_sequence(w0, d, mults)
    all_agree = all(
        seq[n] == adaptive_closed_form(w0, d, mults[:n])
        for n in range(len(seq))
    )
    return {
        "claim": f"For every week n >= 0: W(n) = {w0} + {d}·S(n), where S(n) = m_1 + ... + m_n",
        "base": {
            "lhs": w0,
            "rhs": w0,
            "holds": True,
            "text": f"Base case (n = 0): S(0) = 0, so {w0} + {d}·0 = {w0} = W(0).",
        },
        "hypothesis": f"Assume W(k) = {w0} + {d}·S(k) for some week k.",
        "step_lines": [
            f"W(k+1) = W(k) + m(k+1)·{d}             (adaptive recurrence)",
            f"       = {w0} + {d}·S(k) + {d}·m(k+1)     (inductive hypothesis)",
            f"       = {w0} + {d}·(S(k) + m(k+1))",
            f"       = {w0} + {d}·S(k+1)              (definition of S)",
        ],
        "conclusion": (
            "Since 0 <= m_i <= 2, targets never decrease and never grow faster than 2·d per week."
        ),
        "checked_up_to": len(mults),
        "all_agree": all_agree,
    }


def suggest_next_weight(last_weight, reps_done, target_reps, step):
    """Double progression piecewise recurrence: add `step` only if target reps were achieved."""
    managed_all = reps_done is not None and target_reps is not None and reps_done >= target_reps
    nxt = (last_weight + step) if managed_all else last_weight
    return round(nxt * 10) / 10
