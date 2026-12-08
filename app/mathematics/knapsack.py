"""Dynamic programming 0/1 knapsack for optimal exercise selection within session minutes."""


def knapsack_01(items, capacity):
    """Select each item at most once to maximize total value within integer capacity.

    items: iterable of dicts/objects with `id`, `weight` (int >= 0), `value` (int/float >= 0).
    Returns {"best_value", "chosen_ids", "total_weight", "table"}.
    """
    if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")

    normalized = []
    for it in items:
        if isinstance(it, dict):
            iid, w, v = it["id"], it["weight"], it["value"]
        else:
            iid, w, v = it.id, it.weight, it.value
        if not isinstance(w, int) or isinstance(w, bool) or w < 0:
            raise ValueError(f"weight of {iid} must be a non-negative integer")
        normalized.append({"id": iid, "weight": w, "value": v})

    n = len(normalized)
    table = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = normalized[i - 1]["weight"]
        v = normalized[i - 1]["value"]
        for t in range(capacity + 1):
            table[i][t] = table[i - 1][t]
            if w <= t:
                cand = table[i - 1][t - w] + v
                if cand > table[i][t]:
                    table[i][t] = cand

    chosen_ids = []
    t = capacity
    for i in range(n, 0, -1):
        if table[i][t] != table[i - 1][t]:
            chosen_ids.append(normalized[i - 1]["id"])
            t -= normalized[i - 1]["weight"]
    chosen_ids.reverse()

    chosen_set = set(chosen_ids)
    total_weight = sum(it["weight"] for it in normalized if it["id"] in chosen_set)
    return {
        "best_value": table[n][capacity],
        "chosen_ids": chosen_ids,
        "total_weight": total_weight,
        "table": table,
    }
