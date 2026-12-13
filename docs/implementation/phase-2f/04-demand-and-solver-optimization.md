# Demand and solver optimization

Duplicate pair reuse shares route lookup. The bound OD list, row counts, unreachable classifications, demand summation and fingerprint continue to use original rows. Flow additions still execute in row order. Combining duplicate rates before loading could change floating-point additions for shared links. The extreme-value unit fixture detects that difference.

When alpha is zero, BPR returns the initial free-flow link time for all flows. The initial auxiliary assignment and its shortest-path cost can therefore be reused during that solve. The MSA update, BPR time evaluation, system-cost summation, gap, convergence criteria and conservation check still execute. Nonzero alpha keeps the per-iteration route refresh. The tested fixed-cost workload uses six fixed iterations to measure the work independently of early convergence.

Routing dominates the repeated edge-wide scans, BPR evaluation, gap and conservation. Those operations retain their existing numerical formulation. [Baseline profile](evidence/baseline-profile.json) · [Performance comparison](09-performance-comparison.md) · [Solver tests](../../../tests/test_assignment_contract.py)

At 2,500 rows and 25 distinct pairs, two iterations plus initial loading went from 7,500 searches to 75. Median wall time went from 15.66 s to 0.73 s. The separate exact one-pass benchmark confirms the benefit. At six fixed-cost iterations, the count fell from 1,750 to 250, with the same six diagnostic evaluations and a median of 0.60 s compared with 3.25 s. The canonical 250-row matrix has no duplicate pairs. The one-time pair scan leaves all 7,500 searches in place.

The numeric regression checks row-by-row link loading across large and small rates, parallel edge keys, equal-cost paths, zero and unroutable rows, and changes in route choice after a cost refresh. The larger benchmark matrices preserve their original demand totals and identities. [Routing samples](evidence/routing.json) · [Scaling samples](evidence/candidate-workflows.json)
