# Mathematical Guarantees and Proof Sketches

## Set eligibility

Let E be all exercises, Q the exercises matching user-selected equipment, and D the exercises at an allowed difficulty. The eligible set is `Q ∩ D`. Membership in the result implies membership in both input sets by the definition of intersection. The validator repeats this predicate over each proposed item.

## Duration invariant

For chosen exercise durations d₁ … dₙ and user limit T, a plan is accepted only if `Σ dᵢ ≤ T`. The workout builder accumulates only while the next duration remains within T, and the central validator independently checks the final total. This double check catches later changes to candidate construction.

## Relation closure

Warshall's update `Rᵢⱼ ← Rᵢⱼ ∨ (Rᵢₖ ∧ Rₖⱼ)` adds a path from i to j whenever a path from i to k and k to j exists. Iterating over every intermediate k establishes reachability for paths with all possible intermediate vertices.

## Dijkstra precondition

Shortest-path computation rejects negative edge weights at insertion. With nonnegative weights, once a node is removed from the min-priority queue with its current best distance, no later path through an unprocessed node can improve it. Disconnected targets return `None`.

## Max-flow/min-cut demonstration

The Edmonds-Karp procedure repeatedly augments along BFS paths in the residual graph until no source-to-sink path remains. At termination, vertices reachable from the source define the source side of a cut. This is an abstract algorithm demonstration, not a physical exercise resource model.

## Scope of guarantees

The proofs concern implementation invariants and mathematical algorithms. They do not establish safety for every person, exact measurements, or health/fitness outcomes.
