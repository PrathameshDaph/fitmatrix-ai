# Algorithm Notes

## Set theory and logic

The set module uses Python sets for union, intersection, differences, cardinality, and inclusion-exclusion. Power-set construction has an explicit 20-element limit because output size is exponential. Eligibility uses set membership, while `logic_engine.eligible` makes the exercise predicate explicit.

## Relations and counting

Relation predicates directly encode their definitions. Warshall's algorithm computes transitive closure in O(n³). Permutation and combination counts use Python's integer arithmetic and standard library exact operations. The combination enumerator is capped at 40 elements.

## Modular arithmetic

Euclid's algorithm runs in O(log min(a,b)); extended Euclid returns Bézout coefficients. The modular inverse rejects non-coprime inputs. CRT supports compatible non-coprime moduli and rejects inconsistent systems.

## Graphs

BFS and DFS are O(V+E). Dijkstra uses a binary heap and requires nonnegative weights. The class offers adjacency and incidence matrix builders, components, bipartite checking, greedy colouring, and minimum spanning tree routines. Prim's implementation reuses the cut-based heap traversal; Kruskal uses disjoint-set path compression.

## Trees

BST operations are O(h), where h is tree height. Huffman coding repeatedly merges the two least frequent nodes. Edmonds-Karp finds maximum flow in O(VE²) for integral capacities and reports the residual source side of a minimum cut.

## Recommendation checks

Every workout candidate is checked against selected equipment, difficulty, and available duration. The app rejects a generated routine if any check fails. Model predictions select a category only; they cannot alter constraints.
