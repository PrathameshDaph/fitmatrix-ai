from collections import deque
import heapq


class Graph:
    def __init__(self, directed=False):
        self.directed = directed
        self.adj = {}

    def add_edge(self, u, v, weight=1):
        if weight < 0:
            raise ValueError("Dijkstra requires nonnegative weights")
        self.adj.setdefault(u, {})[v] = weight
        self.adj.setdefault(v, {})
        if not self.directed:
            self.adj[v][u] = weight

    def adjacency_matrix(self):
        nodes = list(self.adj)
        return nodes, [[self.adj.get(u, {}).get(v, 0) for v in nodes] for u in nodes]

    def degree(self, node):
        return len(self.adj.get(node, {}))

    def bfs(self, start):
        if start not in self.adj:
            return []
        seen = {start}
        q = deque([start])
        out = []
        while q:
            u = q.popleft()
            out.append(u)
            for v in self.adj[u]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
        return out

    def dfs(self, start):
        if start not in self.adj:
            return []
        seen = set()
        out = []
        stack = [start]
        while stack:
            u = stack.pop()
            if u not in seen:
                seen.add(u)
                out.append(u)
                stack.extend(reversed(list(self.adj[u])))
        return out

    def shortest_path(self, start, end):
        if start not in self.adj or end not in self.adj:
            return None
        dist = {n: float("inf") for n in self.adj}
        prev = {}
        dist[start] = 0
        heap = [(0, start)]
        while heap:
            d, u = heapq.heappop(heap)
            if d != dist[u]:
                continue
            if u == end:
                break
            for v, w in self.adj[u].items():
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(heap, (nd, v))
        if dist.get(end, float("inf")) == float("inf"):
            return None
        path = []
        u = end
        while u != start:
            path.append(u)
            u = prev[u]
        return {"path": [start] + path[::-1], "cost": dist[end]}

    def connected_components(self):
        unseen = set(self.adj)
        out = []
        while unseen:
            start = unseen.pop()
            comp = {start}
            q = [start]
            while q:
                u = q.pop()
                for v in self.adj[u]:
                    if v in unseen:
                        unseen.remove(v)
                        comp.add(v)
                        q.append(v)
                # Also traverse incoming edges if directed when finding weak components
                if self.directed:
                    for cand in list(unseen):
                        if u in self.adj.get(cand, {}):
                            unseen.remove(cand)
                            comp.add(cand)
                            q.append(cand)
            out.append(comp)
        return out

    def is_bipartite(self):
        # For directed graphs, check bipartiteness on underlying undirected edges
        undirected = {u: set(vs.keys()) for u, vs in self.adj.items()}
        if self.directed:
            for u, vs in self.adj.items():
                for v in vs:
                    undirected.setdefault(v, set()).add(u)
        colors = {}
        for start in undirected:
            if start in colors:
                continue
            colors[start] = 0
            q = deque([start])
            while q:
                u = q.popleft()
                for v in undirected[u]:
                    if v not in colors:
                        colors[v] = 1 - colors[u]
                        q.append(v)
                    elif colors[v] == colors[u]:
                        return False
        return True

    def spanning_tree(self):
        if not self.adj:
            return []
        tree = []
        seen = set()
        start = next(iter(self.adj))
        seen.add(start)
        edges = []
        for v, w in self.adj[start].items():
            heapq.heappush(edges, (w, start, v))
        while edges and len(seen) < len(self.adj):
            w, u, v = heapq.heappop(edges)
            if v in seen:
                continue
            seen.add(v)
            tree.append((u, v, w))
            for n, cost in self.adj[v].items():
                if n not in seen:
                    heapq.heappush(edges, (cost, v, n))
        return tree

    def kruskal(self):
        parent = {n: n for n in self.adj}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        edges = sorted((w, u, v) for u, links in self.adj.items() for v, w in links.items() if str(u) < str(v))
        out = []
        for w, u, v in edges:
            a, b = find(u), find(v)
            if a != b:
                parent[a] = b
                out.append((u, v, w))
        return out

    def prim(self):
        return self.spanning_tree()


def incidence_matrix(edges):
    nodes = sorted({x for e in edges for x in e[:2]}, key=str)
    matrix = [[0] * len(edges) for _ in nodes]
    for j, (u, v, *_) in enumerate(edges):
        matrix[nodes.index(u)][j] = 1
        matrix[nodes.index(v)][j] = 1
    return nodes, matrix


def graph_coloring(graph):
    colors = {}
    for node in sorted(graph.adj, key=lambda n: graph.degree(n), reverse=True):
        used = {colors[n] for n in graph.adj[node] if n in colors}
        color = 0
        while color in used:
            color += 1
        colors[node] = color
    return colors


def build_fitness_dependency_graph(exercises, start_node=None, end_node=None):
    """Build an interactive fitness transition graph connecting warm-up, strength, cardio, and cooldown."""
    warmups = [e for e in exercises if (e.phase or "").lower() == "warmup"] or [e for e in exercises if e.category == "Mobility"][:2]
    strengths = [e for e in exercises if e.category in {"Strength", "Bodyweight"} and (e.phase or "main").lower() == "main"][:3]
    cardios = [e for e in exercises if e.category == "Cardio" and (e.phase or "main").lower() == "main"][:2]
    cooldowns = [e for e in exercises if (e.phase or "").lower() == "cooldown"] or [e for e in exercises if e.category == "Mobility"][-1:]

    selected = []
    seen_names = set()
    for group in (warmups[:2], strengths[:3], cardios[:2], cooldowns[:2]):
        for ex in group:
            if ex.name not in seen_names:
                selected.append(ex)
                seen_names.add(ex.name)

    if len(selected) < 2:
        selected = list(exercises)[:6]

    directed_g = Graph(directed=True)
    undirected_g = Graph(directed=False)
    edges = []

    def transition_cost(a, b):
        # Edge weight = estimated setup/transition time in minutes (nonnegative)
        base = 1
        if a.equipment != b.equipment:
            base += 1
        if a.muscle_group == b.muscle_group:
            base += 1
        return base

    # Connect warmups -> strengths -> cardios -> cooldowns (and warmups -> cardios directly)
    def add_link(u_ex, v_ex):
        if u_ex.name == v_ex.name:
            return
        w = transition_cost(u_ex, v_ex)
        directed_g.add_edge(u_ex.name, v_ex.name, w)
        undirected_g.add_edge(u_ex.name, v_ex.name, w)
        edges.append({"from": u_ex.name, "to": v_ex.name, "weight": w})

    for w in warmups[:2]:
        for s in strengths[:3]:
            add_link(w, s)
        for c in cardios[:2]:
            add_link(w, c)
    for s in strengths[:3]:
        for c in cardios[:2]:
            add_link(s, c)
        for cd in cooldowns[:2]:
            add_link(s, cd)
    for c in cardios[:2]:
        for cd in cooldowns[:2]:
            add_link(c, cd)

    nodes_list = [e.name for e in selected if e.name in directed_g.adj]
    if not nodes_list and selected:
        for i in range(len(selected) - 1):
            add_link(selected[i], selected[i + 1])
        nodes_list = list(directed_g.adj.keys())

    src = start_node if start_node in directed_g.adj else (nodes_list[0] if nodes_list else None)
    dst = end_node if end_node in directed_g.adj else (nodes_list[-1] if nodes_list else None)

    adj_nodes, adj_matrix = directed_g.adjacency_matrix()
    edge_tuples = [(e["from"], e["to"], e["weight"]) for e in edges]
    inc_nodes, inc_matrix = incidence_matrix(edge_tuples) if edge_tuples else ([], [])
    coloring = graph_coloring(undirected_g)

    # Multi-stage educational sequence: Warm-up -> Strength -> Cardio -> Cooldown
    educational_sequence = []
    if warmups and strengths and cardios and cooldowns:
        educational_sequence = [warmups[0].name, strengths[0].name, cardios[0].name, cooldowns[0].name]

    return {
        "nodes": [
            {
                "id": e.name,
                "category": e.category,
                "phase": e.phase or "main",
                "muscle_group": e.muscle_group,
                "equipment": e.equipment,
                "color_slot": coloring.get(e.name, 0),
            }
            for e in selected
            if e.name in directed_g.adj
        ],
        "edges": edges,
        "edge_weight_meaning": "Estimated transition/setup cost in minutes (1 base + 1 equipment change + 1 same-muscle fatigue)",
        "start_node": src,
        "end_node": dst,
        "bfs_order": directed_g.bfs(src) if src else [],
        "dfs_order": directed_g.dfs(src) if src else [],
        "shortest_path": directed_g.shortest_path(src, dst) if (src and dst) else None,
        "educational_4stage_sequence": educational_sequence,
        "connected_components": [sorted(list(comp)) for comp in undirected_g.connected_components()],
        "is_bipartite": undirected_g.is_bipartite(),
        "adjacency_matrix": {"nodes": adj_nodes, "matrix": adj_matrix},
        "incidence_matrix": {"nodes": inc_nodes, "edges": [f"{u}→{v}" for u, v, _ in edge_tuples], "matrix": inc_matrix},
        "graph_coloring": coloring,
        "disclaimer": (
            "Educational graph path only: demonstrates BFS, DFS, Dijkstra shortest transition cost, and graph coloring. "
            "It is NOT a clinically validated workout prescription."
        ),
    }


MUSCLE_GROUPS = ["legs", "glutes", "chest", "back", "shoulders", "arms", "core", "cardio"]

MUSCLE_CONFLICTS = [
    ("legs", "glutes"),
    ("chest", "shoulders"),
    ("chest", "arms"),
    ("shoulders", "arms"),
    ("back", "arms"),
    ("cardio", "legs"),
]


def _conflict_neighbours(vertices, edges, v):
    return [b if a == v else a for a, b in edges if a == v or b == v]


def _colour_with_k(vertices, edges, k):
    order = sorted(vertices, key=lambda v: len(_conflict_neighbours(vertices, edges, v)), reverse=True)
    colour = {}

    def place(i):
        if i == len(order):
            return True
        v = order[i]
        nbrs = _conflict_neighbours(vertices, edges, v)
        for c in range(k):
            if all(colour.get(n) != c for n in nbrs):
                colour[v] = c
                if place(i + 1):
                    return True
                del colour[v]
        return False

    return colour if place(0) else None


def optimal_colouring(vertices, edges):
    """Exact chromatic number chi(G) and optimal proper colouring."""
    if not vertices:
        return {"chromatic_number": 0, "colouring": {}}
    for k in range(1, len(vertices) + 1):
        c = _colour_with_k(vertices, edges, k)
        if c is not None:
            return {"chromatic_number": k, "colouring": c}
    return {"chromatic_number": len(vertices), "colouring": {v: i for i, v in enumerate(vertices)}}


def schedule_groups(vertices, edges, days):
    """Branch-and-bound optimal assignment of muscle groups to `days` training slots.

    Minimizes: same-day clashes * 10000 + consecutive-day clashes * 100 + sum(day_size^2).
    """
    n = len(vertices)
    if n == 0 or days <= 0:
        return {"day_of": {}, "groups": [[] for _ in range(max(0, days))], "same_day_clashes": 0, "consecutive_clashes": 0}

    idx = {v: i for i, v in enumerate(vertices)}
    earlier = [[] for _ in range(n)]
    for a, b in edges:
        if a in idx and b in idx:
            i, j = idx[a], idx[b]
            earlier[max(i, j)].append(min(i, j))

    must_fill = days <= n
    assign = [0] * n
    sizes = [0] * days
    best = {"cost": None, "assign": None}

    def search(i, same, consecutive, spread):
        score = same * 10000 + consecutive * 100 + spread
        if best["cost"] is not None and score >= best["cost"]:
            return
        empty_days = sum(1 for s in sizes if s == 0)
        if must_fill and (n - i) < empty_days:
            return
        if i == n:
            best["cost"] = score
            best["assign"] = list(assign)
            return
        for d in range(days):
            s2 = same
            c2 = consecutive
            for j in earlier[i]:
                gap = abs(assign[j] - d)
                if gap == 0:
                    s2 += 1
                elif gap == 1:
                    c2 += 1
            assign[i] = d
            sizes[d] += 1
            search(i + 1, s2, c2, spread + 2 * sizes[d] - 1)
            sizes[d] -= 1

    search(0, 0, 0, 0)
    chosen = best["assign"]
    day_of = {}
    groups = [[] for _ in range(days)]
    for i, v in enumerate(vertices):
        day_of[v] = chosen[i]
        groups[chosen[i]].append(v)

    same_clashes = 0
    consec_clashes = 0
    for a, b in edges:
        if a in day_of and b in day_of:
            gap = abs(day_of[a] - day_of[b])
            if gap == 0:
                same_clashes += 1
            elif gap == 1:
                consec_clashes += 1

    return {
        "day_of": day_of,
        "groups": groups,
        "same_day_clashes": same_clashes,
        "consecutive_clashes": consec_clashes,
    }


def _groups_conflict(g, h):
    if g == h:
        return True
    return any((a == g and b == h) or (a == h and b == g) for a, b in MUSCLE_CONFLICTS)


def sessions_conflict(groups_a, groups_b):
    return any(_groups_conflict(g, h) for g in groups_a for h in groups_b)


def reschedule_sessions(sessions, available_days):
    """L(2,1)-style graph colouring with pre-coloured vertices for missed-day rescheduling.

    Each session dict has: id, groups, fixed_day (optional), preferred_day (optional), keep_weight (default 1).
    """
    n = len(sessions)
    conflict = [
        [i != j and sessions_conflict(sessions[i]["groups"], sessions[j]["groups"]) for j in range(n)]
        for i in range(n)
    ]
    edges = [
        (sessions[i]["id"], sessions[j]["id"])
        for i in range(n)
        for j in range(i + 1, n)
        if conflict[i][j]
    ]

    day = [s.get("fixed_day") for s in sessions]
    taken = {d for d in day if d is not None}
    free = sorted({d for d in available_days if d not in taken})
    movable = [i for i, s in enumerate(sessions) if s.get("fixed_day") is None]

    def clashes_of():
        c = 0
        for i in range(n):
            for j in range(i + 1, n):
                if conflict[i][j] and day[i] is not None and day[j] is not None and abs(day[i] - day[j]) == 1:
                    c += 1
        return c

    used = set()
    best = {"cost": None, "day": None}

    def search(k, unplaced, displacement):
        score = unplaced * 1_000_000 + clashes_of() * 1_000 + displacement
        if best["cost"] is not None and score >= best["cost"]:
            return
        if k == len(movable):
            best["cost"] = score
            best["day"] = list(day)
            return
        i = movable[k]
        preferred = sessions[i].get("preferred_day")
        if preferred is None:
            preferred = sessions[i].get("fixed_day", 0)
        options = sorted(
            [d for d in free if d not in used],
            key=lambda d: (abs(d - preferred), d),
        )
        for d in options:
            day[i] = d
            used.add(d)
            search(k + 1, unplaced, displacement + abs(d - preferred))
            used.remove(d)
        day[i] = None
        search(k + 1, unplaced + sessions[i].get("keep_weight", 1), displacement)

    search(0, 0, 0)
    chosen = best["day"]
    day_of = {s["id"]: chosen[i] for i, s in enumerate(sessions)}
    for i in range(n):
        day[i] = chosen[i]
    return {
        "day_of": day_of,
        "unplaced": [s["id"] for s in sessions if day_of[s["id"]] is None],
        "consecutive_clashes": clashes_of(),
        "edges": edges,
    }
