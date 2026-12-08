from collections import deque
from dataclasses import dataclass
import heapq


@dataclass
class Node:
    value: object
    left: object = None
    right: object = None


class BinarySearchTree:
    def __init__(self):
        self.root = None

    def insert(self, value):
        if self.root is None:
            self.root = Node(value)
            return
        cur = self.root
        while True:
            if value == cur.value:
                return
            side = "left" if value < cur.value else "right"
            if getattr(cur, side) is None:
                setattr(cur, side, Node(value))
                return
            cur = getattr(cur, side)

    def search(self, value):
        cur = self.root
        while cur:
            if value == cur.value:
                return cur
            cur = cur.left if value < cur.value else cur.right
        return None

    def inorder(self):
        out = []

        def visit(n):
            if n:
                visit(n.left)
                out.append(n.value)
                visit(n.right)

        visit(self.root)
        return out

    def preorder(self):
        out = []

        def visit(n):
            if n:
                out.append(n.value)
                visit(n.left)
                visit(n.right)

        visit(self.root)
        return out

    def postorder(self):
        out = []

        def visit(n):
            if n:
                visit(n.left)
                visit(n.right)
                out.append(n.value)

        visit(self.root)
        return out

    def levelorder(self):
        if not self.root:
            return []
        q = deque([self.root])
        out = []
        while q:
            n = q.popleft()
            out.append(n.value)
            if n.left:
                q.append(n.left)
            if n.right:
                q.append(n.right)
        return out


def decision_category(goal, experience, equipment):
    if goal in {"strength", "build strength"}:
        return "Strength" if equipment else "Bodyweight"
    if goal in {"mobility", "flexibility"}:
        return "Mobility"
    if goal in {"cardio", "endurance"}:
        return "Cardio"
    if experience == "beginner" or not equipment:
        return "Bodyweight"
    return "Cardio"


def decision_category_with_path(goal, experience, equipment):
    """Evaluate the deterministic category decision tree and trace every branch taken."""
    goal_norm = (goal or "general fitness").strip().lower()
    exp_norm = (experience or "beginner").strip().lower()
    equip_list = [e.strip().lower() for e in (equipment or []) if e and e.strip() and e.strip().lower() != "none"]
    has_non_bw_equipment = any(e not in {"bodyweight", "none", "mat"} for e in equip_list)

    path = []
    if goal_norm in {"strength", "build strength"}:
        path.append({"node": "Goal Check", "condition": f"goal == '{goal_norm}' ∈ {{strength, build strength}}", "branch": "True"})
        if has_non_bw_equipment:
            path.append({"node": "Equipment Check", "condition": f"external resistance equipment present ({', '.join(equip_list)})", "branch": "True → Strength"})
            category = "Strength"
        else:
            path.append({"node": "Equipment Check", "condition": "only bodyweight/mat/none available", "branch": "False → Bodyweight"})
            category = "Bodyweight"
    elif goal_norm in {"mobility", "flexibility"}:
        path.append({"node": "Goal Check", "condition": f"goal == '{goal_norm}' ∈ {{strength, build strength}}", "branch": "False"})
        path.append({"node": "Mobility Check", "condition": f"goal == '{goal_norm}' ∈ {{mobility, flexibility}}", "branch": "True → Mobility"})
        category = "Mobility"
    elif goal_norm in {"cardio", "endurance"}:
        path.append({"node": "Goal Check", "condition": f"goal == '{goal_norm}' ∈ {{strength, mobility}}", "branch": "False"})
        path.append({"node": "Cardio Check", "condition": f"goal == '{goal_norm}' ∈ {{cardio, endurance}}", "branch": "True → Cardio"})
        category = "Cardio"
    else:
        path.append({"node": "Goal Check", "condition": f"goal == '{goal_norm}' (general fitness)", "branch": "General"})
        if exp_norm == "beginner" or not equip_list:
            path.append({"node": "Experience / Equipment Check", "condition": f"experience == '{exp_norm}' or equipment empty", "branch": "True → Bodyweight"})
            category = "Bodyweight"
        elif has_non_bw_equipment:
            path.append({"node": "Equipment Check", "condition": f"resistance equipment present ({', '.join(equip_list)})", "branch": "True → Strength"})
            category = "Strength"
        else:
            path.append({"node": "Experience / Equipment Check", "condition": f"experience == '{exp_norm}' with bodyweight/mat", "branch": "False → Cardio"})
            category = "Cardio"

    return {"category": category, "decision_path": path}


def extract_sklearn_decision_path(model_bundle, feature_dict):
    """Extract the traversed tree nodes from a fitted sklearn Pipeline(OneHotEncoder, DecisionTreeClassifier)."""
    try:
        pipeline = model_bundle["model"]
        encoder = pipeline.named_steps["encode"]
        clf = pipeline.named_steps["model"]
        import pandas as pd
        sample = pd.DataFrame([{k: str(v).lower() for k, v in feature_dict.items()}])
        X_enc = encoder.transform(sample)
        feature_names = list(encoder.get_feature_names_out())
        indicator = clf.decision_path(X_enc)
        node_indices = indicator.indices[indicator.indptr[0]:indicator.indptr[1]]
        tree = clf.tree_
        steps = []
        for nid in node_indices:
            if tree.children_left[nid] == tree.children_right[nid]:
                pred_idx = int(tree.value[nid][0].argmax())
                pred_label = str(clf.classes_[pred_idx])
                steps.append({"node_id": int(nid), "rule": f"Leaf → predict '{pred_label}'", "samples": int(tree.n_node_samples[nid])})
            else:
                feat_idx = tree.feature[nid]
                feat_name = feature_names[feat_idx].replace("categorical__", "")
                val = float(X_enc[0, feat_idx])
                thresh = float(tree.threshold[nid])
                direction = "absent (≤ 0.5)" if val <= thresh else "present (> 0.5)"
                steps.append({"node_id": int(nid), "rule": f"Feature {feat_name} is {direction}", "samples": int(tree.n_node_samples[nid])})
        return steps
    except Exception:
        return []


def huffman_codes(frequencies):
    if not frequencies:
        return {}
    heap = []
    counter = 0
    for symbol, freq in frequencies.items():
        if freq < 0:
            raise ValueError("frequencies must be nonnegative")
        heapq.heappush(heap, (freq, counter, symbol))
        counter += 1
    while len(heap) > 1:
        a = heapq.heappop(heap)
        b = heapq.heappop(heap)
        heapq.heappush(heap, (a[0] + b[0], counter, (a[2], b[2])))
        counter += 1
    codes = {}

    def walk(node, prefix):
        if isinstance(node, tuple):
            walk(node[0], prefix + "0")
            walk(node[1], prefix + "1")
        else:
            codes[node] = prefix or "0"

    walk(heap[0][2], "")
    return codes


def build_workout_progression_bst(exercises, search_duration=None):
    """Insert exercises ordered by (duration_min, name) into a BST and return traversals."""
    bst = BinarySearchTree()
    # Use integer duration keys with a deterministic tie-break map for readable traversals
    key_to_names = {}
    for ex in exercises:
        dur = int(ex.duration_min or 5)
        bst.insert(dur)
        key_to_names.setdefault(dur, []).append(ex.name)

    target = int(search_duration) if search_duration is not None else (bst.inorder()[len(bst.inorder()) // 2] if bst.root else None)
    found_node = bst.search(target) if target is not None else None
    return {
        "duration_to_exercises": {str(k): v for k, v in sorted(key_to_names.items())},
        "inorder": bst.inorder(),
        "preorder": bst.preorder(),
        "postorder": bst.postorder(),
        "levelorder": bst.levelorder(),
        "search_target_minutes": target,
        "search_found": found_node is not None,
        "matched_exercises": key_to_names.get(target, []) if found_node else [],
    }


def max_flow(capacity, source, sink):
    """Edmonds-Karp max flow; returns flow and residual reachability min cut."""
    residual = {u: dict(vs) for u, vs in capacity.items()}
    for u, vs in list(residual.items()):
        for v, c in vs.items():
            if c < 0:
                raise ValueError("capacities must be nonnegative")
            residual.setdefault(v, {}).setdefault(u, 0)
    flow = 0
    while True:
        parent = {source: None}
        q = deque([source])
        while q and sink not in parent:
            u = q.popleft()
            for v, c in residual.get(u, {}).items():
                if c > 0 and v not in parent:
                    parent[v] = u
                    q.append(v)
        if sink not in parent:
            break
        amount = float("inf")
        v = sink
        while parent[v] is not None:
            u = parent[v]
            amount = min(amount, residual[u][v])
            v = u
        v = sink
        while parent[v] is not None:
            u = parent[v]
            residual[u][v] -= amount
            residual[v][u] += amount
            v = u
        flow += amount
    seen = {source}
    q = deque([source])
    while q:
        u = q.popleft()
        for v, c in residual.get(u, {}).items():
            if c > 0 and v not in seen:
                seen.add(v)
                q.append(v)
    return flow, seen
