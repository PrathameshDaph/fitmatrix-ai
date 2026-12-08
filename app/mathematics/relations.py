def is_reflexive(relation, domain):
    return all((x, x) in relation for x in domain)


def is_symmetric(relation):
    return all((b, a) in relation for a, b in relation)


def is_antisymmetric(relation):
    return all(a == b or (b, a) not in relation for a, b in relation)


def is_transitive(relation):
    return all((a, c) in relation for a, b in relation for x, c in relation if b == x)


def is_equivalence(relation, domain):
    return is_reflexive(relation, domain) and is_symmetric(relation) and is_transitive(relation)


def is_partial_order(relation, domain):
    return is_reflexive(relation, domain) and is_antisymmetric(relation) and is_transitive(relation)


def inverse(relation):
    return {(b, a) for a, b in relation}


def compose(r, s):
    return {(a, c) for a, b in r for x, c in s if b == x}


def transitive_closure(relation):
    result = set(relation)
    while True:
        extended = result | compose(result, result)
        if extended == result:
            return result
        result = extended


def warshall(matrix):
    a = [list(map(bool, row)) for row in matrix]
    n = len(a)
    if any(len(row) != n for row in a):
        raise ValueError("Matrix must be square.")
    for k in range(n):
        for i in range(n):
            for j in range(n):
                a[i][j] = a[i][j] or (a[i][k] and a[k][j])
    return a


def function_properties(mapping, domain, codomain):
    values = list(mapping.values())
    image = set(values)
    domain_set = set(domain)
    codomain_set = set(codomain)
    defined_on_domain = set(mapping.keys()) == domain_set
    injective = len(values) == len(image) and defined_on_domain
    surjective = image == codomain_set and defined_on_domain
    bijective = injective and surjective
    return {"injective": injective, "surjective": surjective, "bijective": bijective}


def pigeonhole_count(objects, boxes):
    if boxes <= 0 or objects < 0:
        raise ValueError("objects must be nonnegative and boxes positive")
    return (objects + boxes - 1) // boxes


def analyze_fitness_relations(exercises, plans=None, user=None):
    """Build and classify real fitness relations and functions from the database."""
    sample = sorted(exercises, key=lambda e: e.id)[:6]
    sample_names = [e.name for e in sample]

    # 1. Equivalence relation: "shares the same exercise category"
    same_cat_rel = {(a.name, b.name) for a in sample for b in sample if a.category == b.category}
    eq_classes = {}
    for e in sample:
        eq_classes.setdefault(e.category, []).append(e.name)

    # 2. Partial order: difficulty progression order (beginner <= intermediate <= advanced)
    diff_domain = ["beginner", "intermediate", "advanced"]
    rank = {d: i for i, d in enumerate(diff_domain)}
    prog_rel = {(a, b) for a in diff_domain for b in diff_domain if rank[a] <= rank[b]}

    # 3. Asymmetric (strictly non-reflexive, non-symmetric) prerequisite relation: warmup -> main -> cooldown
    phase_order = {"warmup": 0, "main": 1, "cooldown": 2}
    strict_prereq = {
        (a, b) for a, ra in phase_order.items() for b, rb in phase_order.items() if ra < rb
    }

    # 4. Domain relations: Exercise -> Muscle Group, Exercise -> Equipment, Goal -> Category, User -> Plans
    ex_to_muscle = [{"exercise": e.name, "muscle_group": e.muscle_group} for e in exercises[:8]]
    ex_to_equip = [{"exercise": e.name, "equipment": e.equipment} for e in exercises[:8]]
    goal_to_cat = {
        "strength": ["Strength", "Bodyweight"],
        "cardio": ["Cardio"],
        "endurance": ["Cardio", "Bodyweight"],
        "mobility": ["Mobility"],
        "flexibility": ["Mobility"],
        "general fitness": ["Bodyweight", "Cardio", "Mobility"],
    }
    user_plan_rel = [
        {"user": user.name if user else "Current User", "plan_id": p.id, "title": p.title, "minutes": p.planned_minutes}
        for p in (plans or [])
    ]

    # 5. Function type demonstrations using real fitness entities
    categories_codomain = sorted({e.category for e in exercises}) or ["Cardio", "Strength", "Mobility", "Bodyweight"]
    # Surjective (not injective): mapping multiple exercises to their category
    ex_cat_map = {e.name: e.category for e in exercises}
    surjective_props = function_properties(ex_cat_map, {e.name for e in exercises}, categories_codomain)

    # Injective (not surjective when codomain includes unused slots): exercises -> unique slot index
    chosen = sample[:3]
    slots = [f"Slot {i}" for i in range(1, 5)]
    inj_map = {e.name: f"Slot {i}" for i, e in enumerate(chosen, 1)}
    injective_props = function_properties(inj_map, [e.name for e in chosen], slots)

    # Bijective: 1-to-1 workout sequence assignment for chosen exercises
    exact_slots = [f"Slot {i}" for i in range(1, len(chosen) + 1)]
    bij_map = {e.name: f"Slot {i}" for i, e in enumerate(chosen, 1)}
    bijective_props = function_properties(bij_map, [e.name for e in chosen], exact_slots)

    return {
        "equivalence_relation": {
            "name": "Same Exercise Category (R_cat)",
            "domain": sample_names,
            "reflexive": is_reflexive(same_cat_rel, sample_names),
            "symmetric": is_symmetric(same_cat_rel),
            "antisymmetric": is_antisymmetric(same_cat_rel),
            "transitive": is_transitive(same_cat_rel),
            "is_equivalence": is_equivalence(same_cat_rel, sample_names),
            "equivalence_classes": eq_classes,
        },
        "partial_order": {
            "name": "Difficulty Progression (beginner ≤ intermediate ≤ advanced)",
            "domain": diff_domain,
            "reflexive": is_reflexive(prog_rel, diff_domain),
            "symmetric": is_symmetric(prog_rel),
            "antisymmetric": is_antisymmetric(prog_rel),
            "transitive": is_transitive(prog_rel),
            "is_partial_order": is_partial_order(prog_rel, diff_domain),
            "pairs": sorted([list(p) for p in prog_rel]),
        },
        "strict_phase_order": {
            "name": "Workout Phase Dependency (warmup < main < cooldown)",
            "domain": ["warmup", "main", "cooldown"],
            "reflexive": is_reflexive(strict_prereq, ["warmup", "main", "cooldown"]),
            "symmetric": is_symmetric(strict_prereq),
            "antisymmetric": is_antisymmetric(strict_prereq),
            "transitive": is_transitive(strict_prereq),
            "closure": sorted([list(p) for p in transitive_closure(strict_prereq)]),
        },
        "mappings": {
            "exercise_muscle": ex_to_muscle,
            "exercise_equipment": ex_to_equip,
            "goal_category": goal_to_cat,
            "user_plans": user_plan_rel,
        },
        "functions": {
            "surjective_example": {
                "description": "f: Exercise → Category (every category has at least one exercise, not 1-to-1)",
                "sample_size": len(ex_cat_map),
                "codomain": categories_codomain,
                "properties": surjective_props,
            },
            "injective_example": {
                "description": "g: Selected Exercises → 4-Slot Schedule (each exercise gets a distinct slot, Slot 4 unused)",
                "mapping": inj_map,
                "codomain": slots,
                "properties": injective_props,
            },
            "bijective_example": {
                "description": "h: Selected Exercises → Exact Session Slots (1-to-1 and onto)",
                "mapping": bij_map,
                "codomain": exact_slots,
                "properties": bijective_props,
            },
        },
    }


def _ex_attr(ex, key, default=""):
    return ex.get(key, default) if isinstance(ex, dict) else getattr(ex, key, default)


def progression_edges(exercises):
    """Extract directed (easier, harder) pairs from exercise `easier_ids` metadata."""
    edges = []
    slug_to_name = {}
    for ex in exercises:
        slug = _ex_attr(ex, "slug", "") or _ex_attr(ex, "name", "")
        if slug:
            slug_to_name[slug] = _ex_attr(ex, "name", slug)
    for ex in exercises:
        target = _ex_attr(ex, "slug", "") or _ex_attr(ex, "name", "")
        raw_easier = _ex_attr(ex, "easier_ids", "")
        easier_list = raw_easier.split(",") if isinstance(raw_easier, str) else list(raw_easier or [])
        for eid in easier_list:
            eid = eid.strip()
            if eid:
                edges.append((eid, target))
    return edges


def build_order(elements, edges):
    """Reflexive + transitive closure via Warshall's algorithm, returning leq(a, b)."""
    elems = list(elements)
    idx = {e: i for i, e in enumerate(elems)}
    n = len(elems)
    mat = [[i == j for j in range(n)] for i in range(n)]
    for a, b in edges:
        if a in idx and b in idx:
            mat[idx[a]][idx[b]] = True
    reach = warshall(mat) if n > 0 else []

    def leq(a, b):
        i, j = idx.get(a), idx.get(b)
        return i is not None and j is not None and reach[i][j]

    return leq


def hasse_edges(elements, leq):
    """Covering edges a < b with no intermediate c such that a < c < b."""
    elems = list(elements)
    out = []
    for a in elems:
        for b in elems:
            if a == b or not leq(a, b):
                continue
            if not any(c != a and c != b and leq(a, c) and leq(c, b) for c in elems):
                out.append((a, b))
    return out


def comparable(leq, a, b):
    return leq(a, b) or leq(b, a)


def _equipment_key(ex):
    raw = _ex_attr(ex, "equipment", "bodyweight")
    if isinstance(raw, str):
        tokens = sorted({t.strip().lower() for t in raw.split(",") if t.strip()})
    else:
        tokens = sorted({str(t).strip().lower() for t in (raw or []) if str(t).strip()})
    return "+".join(tokens)


def swap_equivalent(a, b):
    """Equivalence relation: same muscle_group AND same required equipment set."""
    return (
        str(_ex_attr(a, "muscle_group", "")).lower() == str(_ex_attr(b, "muscle_group", "")).lower()
        and _equipment_key(a) == _equipment_key(b)
        and str(_ex_attr(a, "style", "strength")).lower() == str(_ex_attr(b, "style", "strength")).lower()
    )


def swap_equivalence_classes(exercises):
    """Partition exercises into swap equivalence classes."""
    classes = []
    for ex in exercises:
        placed = False
        for grp in classes:
            if swap_equivalent(grp[0], ex):
                grp.append(ex)
                placed = True
                break
        if not placed:
            classes.append([ex])
    return classes


def swap_options(ex, usable):
    """Usable exercises in the same swap equivalence class (excluding `ex` itself)."""
    ex_id = _ex_attr(ex, "id", None)
    ex_name = _ex_attr(ex, "name", "")
    return [
        o for o in usable
        if (_ex_attr(o, "id", None) != ex_id or _ex_attr(o, "name", "") != ex_name)
        and swap_equivalent(o, ex)
    ]
