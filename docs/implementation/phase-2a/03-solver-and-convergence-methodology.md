# Solver and convergence methodology

MOD-01 and MOD-02 covered dropped or disconnected OD flow, invalid costs and missing convergence evidence. Phase 2A retains the static BPR cost function and Method of Successive Averages (MSA).

## Assignment and costs

For each active link, `t(x) = t0 × [1 + α × (x / c)^β]`. Time is in seconds and link flow and capacity are both in veh/h. The ratio is dimensionless and may exceed 1. Inputs require positive finite `t0` and capacity, finite nonnegative flow and α, positive finite β, and a positive integer iteration cap. Validate length if supplied. An explicit closed link is excluded from routing, has zero assigned flow and has undefined time and v/c. A zero-capacity active edge raises an input error.

Initialization resets all flows to zero and sets active link times to `t0`. Every iteration assigns served, inter-node trips to deterministic shortest paths and updates each link as `xₖ = (1 − 1/k)xₖ₋₁ + yₖ/k`, where `yₖ` is the all-or-nothing flow and `k` starts at 1. The routing graph uses sorted nodes and directed edge endpoints, weighted bidirectional Dijkstra, and the lowest parallel-link key for equal link costs. These rules make route ties reproducible in the locked implementation. [BPR](../../../src/sxm_mobility/assignment/bpr.py) · [MSA](../../../src/sxm_mobility/assignment/msa.py)

For final flows, compute net outgoing minus incoming at every node and compare to served origin minus destination rates. The largest absolute discrepancy must be at most `max(1e-8 veh/h, 1e-10 × served demand)`. Intrazonal demand cancels at its node and unserved demand has no network flow. The conserved object is the served OD cohort.

## Relative gap

After each updated feasible aggregate flow, refresh BPR link costs. Evaluate `C = Σ_e x_e × t_e(x_e)` and `S = Σ_(o,d) q_od × shortest_time_od(t(x))`, both in vehicle-seconds per hour. The reported gap is `(C − S) / C`. The all-or-nothing assignment under these costs minimizes linearized total cost over the same feasible served cohort, so the difference is nonnegative up to roundoff. Unserved demand is excluded from both terms and is reported separately. If both costs are zero, the gap is zero. Floating-point differences within `1e-12` relative tolerance are rounded to zero. A materially greater shortest-path total raises an arithmetic error. [Solver implementation](../../../src/sxm_mobility/assignment/msa.py) · [FHWA discussion of relative gap](https://ops.fhwa.dot.gov/publications/fhwahop13015/sec2.htm)

| Status | Meaning |
| --- | --- |
| `converged` | At least one iteration executed and the final gap satisfies the configured tolerance. |
| `iteration_limit` | The maximum count was reached without meeting tolerance. The result and its gap are inspectable and comparisons are flagged. |
| `fixed_iterations` | The full count ran and a final gap was computed, with no tolerance-based convergence claim. |
| `no_served_demand` | Zero iterations, zero network cost, zero gap and no positive served demand. This is not an equilibrium finding. |

Defaults are β=4, α=0.15, at most 30 iterations, and gap tolerance 0.01. Use `SXM_MSA_ITERS`, `SXM_BPR_ALPHA`, `SXM_BPR_BETA` and `SXM_MSA_TOLERANCE` to tune the reference and all matched scenarios together. `SXM_MSA_FIXED_ITERATIONS=true` selects fixed iteration mode. The default tolerance is an exploratory numerical setting. The persisted gap supplies the actual convergence evidence. [Controlled and end-to-end results](06-end-to-end-validation.md)
