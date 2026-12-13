# Routing optimization

Production assignment uses NetworkX bidirectional Dijkstra over the same directed projection. Costs select the existing lowest-cost active parallel edge and retain the lowest key on ties. The projection follows the canonical node and edge order.

The benchmark compares individual searches, same-pair memoization, full-source search per origin, forward multi-target search with early termination, and a hybrid that groups an origin at four distinct destinations. Each strategy returns paths and distances in original OD order under the same edge costs. Different node paths can change keyed flows even if distances agree. Distances that sum in a different order can change solver diagnostics.

The equal-cost fixture has a cost of 3 along both routes. Bidirectional search chose `1 → 3 → 5`. The grouped alternatives chose `1 → 2 → 4 → 5`. Even where the canonical paths agreed, forward summation produced different binary floating-point distances in 164 of 250 rows. On the eight-origin workload the targeted approach reduced 2,500 searches to eight and 4.26 s to 0.076 s, but changed 1,709 distances. The workload-aware strategy inherited both failure modes whenever it grouped those origins. Full-source and target-bounded grouping were rejected under the exact route and distance contract.

| Workload | Individual searches / median | Memoized searches / median | Full-source searches / median | Target-bounded searches / median | Workload-aware searches / median |
|---|---:|---:|---:|---:|---:|
| Canonical 250 | 250 / 0.564 s | 250 / 0.526 s | 229 / 2.404 s | 229 / 0.657 s | 250 / 0.425 s |
| Mostly unique, 2,500 | 2,500 / 4.523 s | 2,500 / 4.261 s | 1,961 / 19.603 s | 1,961 / 6.331 s | 2,500 / 4.297 s |
| Shared origins, 2,500 | 2,500 / 4.255 s | 2,309 / 3.900 s | 8 / 0.109 s | 8 / 0.076 s | 8 / 0.079 s |
| Duplicates, 2,500 | 2,500 / 3.693 s | 25 / 0.037 s | 25 / 0.242 s | 25 / 0.063 s | 25 / 0.036 s |

The candidate reuses the bidirectional result only for repeated pairs in the same loading pass. The cache holds repeated pairs and is discarded with the pass. Every row contributes in its original position. Memoized results agreed in all fixtures. The apparent differences between methods that call the same 250 individual searches reflect measurement variability. [Routing benchmark](evidence/routing.json) · [Harness](evidence/benchmark_routing.py) · [Assignment tests](../../../tests/test_assignment_contract.py)
