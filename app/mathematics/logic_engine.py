from itertools import product

def implies(a, b): return (not a) or b
def truth_table(variables, expression):
    return [{**dict(zip(variables, row)), "result": bool(expression(*row))} for row in product([False, True], repeat=len(variables))]
def equivalent(left, right, variables):
    return all(bool(left(*row)) == bool(right(*row)) for row in product([False, True], repeat=len(variables)))
def validate_rules(facts, rules):
    return all(bool(rule(facts)) for rule in rules)
def counterexamples(variables, proposition):
    return [dict(zip(variables,row)) for row in product([False,True],repeat=len(variables)) if not proposition(*row)]
def eligible(exercise, equipment, allowed_difficulties):
    return (exercise.equipment in equipment or exercise.equipment == "none") and exercise.difficulty in allowed_difficulties


SAFETY_RULES = [
    {"id": "R1", "premises": ["knee", "high_impact"], "why": "Jumping puts a lot of force through the knees."},
    {"id": "R2", "premises": ["knee", "knee_load"], "why": "Deep knee bending can bother a sore knee."},
    {"id": "R3", "premises": ["lower_back", "spine_load"], "why": "Some moves put extra strain on the lower back."},
    {"id": "R4", "premises": ["shoulder", "overhead"], "why": "Lifting arms overhead can bother a sore shoulder."},
    {"id": "R5", "premises": ["wrist", "wrist_load"], "why": "Some moves put your weight through your wrists."},
    {"id": "R6", "premises": ["beginner", "hard"], "why": "Hard moves are best left until you have built a base."},
]


def _get_attr(obj, key, default=None):
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def valuation_for(user_level, limitations, item):
    """Convert user profile (level, limitations) and an exercise/move into Boolean truth atoms."""
    lim_set = {x.strip().lower() for x in (limitations or []) if x and x.strip()}
    diff = _get_attr(item, "difficulty", 1)
    is_hard = (diff == 3) or (str(diff).lower() == "advanced")
    impact = str(_get_attr(item, "impact", "low") or "low").lower()
    raw_tags = _get_attr(item, "safety_tags", None)
    if raw_tags is None:
        raw_tags = _get_attr(item, "tags", "")
    if isinstance(raw_tags, str):
        tags = {t.strip().lower() for t in raw_tags.split(",") if t.strip()}
    else:
        tags = {str(t).strip().lower() for t in (raw_tags or []) if str(t).strip()}

    v = {
        "beginner": str(user_level or "beginner").lower() == "beginner",
        "high_impact": impact == "high",
        "hard": is_hard,
    }
    for l in lim_set:
        v[l] = True
    for t in tags:
        v[t] = True
    return v


def rule_fires(rule, valuation):
    return all(valuation.get(atom, False) is True for atom in rule["premises"])


def fired_rules(valuation):
    return [r for r in SAFETY_RULES if rule_fires(r, valuation)]


def is_excluded_by_safety(valuation):
    return len(fired_rules(valuation)) > 0


def excluded_exercise_ids(exercises, user_level, limitations):
    """Return set of exercise IDs/slugs where at least one safety implication fires."""
    excluded = set()
    for ex in exercises:
        v = valuation_for(user_level, limitations, ex)
        if is_excluded_by_safety(v):
            ex_id = _get_attr(ex, "id", None)
            if ex_id is not None:
                excluded.add(ex_id)
    return excluded


def rule_truth_table(rule):
    """Full textbook truth table (T..F order) for implication (p1 ^ p2 ^ ...) -> exclude."""
    cols = list(rule["premises"]) + ["exclude"]
    rows = []
    for i in range(2 ** len(cols)):
        values = {}
        for j, c in enumerate(cols):
            values[c] = ((i >> (len(cols) - 1 - j)) & 1) == 0
        antecedent = all(values[p] for p in rule["premises"])
        rows.append({
            "values": values,
            "antecedent": antecedent,
            "result": implies(antecedent, values["exclude"]),
        })
    return rows
