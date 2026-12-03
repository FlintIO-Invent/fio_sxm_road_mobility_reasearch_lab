# KPI and comparison contract

MOD-01, MOD-02 and MOD-03 affected KPI denominators, convergence evidence and demand sweep semantics. MOD-04 and ARCH-01 affected scenario selection, error handling and run lineage.

| Metric | Calculation and units |
| --- | --- |
| Link flow | Directed link flow in veh/h. |
| Link free-flow and assigned times | Seconds per vehicle. Assigned time is undefined for closed links. |
| v/c | Flow divided by active-link capacity. Dimensionless, with null for a closed link. |
| TSTT | `Σ(flow × assigned_time) / 3600` in vehicle-hours per modeled hour. |
| Congestion delay | `Σ[flow × (assigned_time − free_flow_time)] / 3600` in vehicle-hours per modeled hour. |
| Average travel time and delay | Corresponding system rate divided by **served demand** in veh/h, times 60 for minutes per served vehicle. Undefined when served demand is zero and represented as null. |
| Bottlenecks | Active links ranked by total congestion delay, then v/c, then deterministic link identity. |

Requested, served and unserved demand appear alongside the KPI. The baseline persists `edge_results.parquet` with directional flows, times, capacity and link contributions. Legacy `veh_hours` column names on scenario tables refer to a one-hour modeled period. A delay reduction alone never establishes a better network outcome. [Metrics](../../../src/sxm_mobility/assignment/metrics.py)

## Matched baseline and scenarios

All three scenario commands use the selected complete baseline. Use the latest baseline in the given data root or specify its exact folder with `SXM_BASELINE_RUN`. Before evaluating a scenario, the loader verifies baseline graph and OD identity, solver parameters and algorithm version, artifact digests, KPI values and demand accounting. An incompatible or missing reference fails before publishing comparison files. [Baseline loader](../../../src/sxm_mobility/experiments/reference.py)

Effective case definition, parent baseline and graph IDs, applied scenario graph fingerprint, reference and scenario OD IDs, shared configuration, demand accounts and both solver statuses are written with comparison rows. Network modifications use the unchanged OD and node cohort. Demand modifications use the identical graph and scale each parent OD rate by `1 − reduction_fraction`. `SXM_DEMAND_REDUCTIONS` accepts a JSON list of fractions in `[0,1]`. A custom `SXM_OD_FACTOR` in `[0,1]` adds a case at its exact retained-demand fraction. For example, 0.73 adds a 27% reduction. The baseline reference remains unchanged.

`SXM_SCENARIOS_JSON` accepts explicit `IncreaseCapacity`, `Closure` and `AddConnector` definitions. Capacity and closure require integer `u`, `v` and `key`. Capacity takes `pct` as a fraction. The directed connector requires distinct existing `u`, `v` and `length_m`, with optional `speed_kph` and `capacity_vph`. Without an explicit list, defaults screen up to the configured number of ranked baseline bottlenecks and optionally close the highest-ranked edge. Connectors use explicit definitions in the generic runner. An empty array writes an empty result with `empty_configuration` status. [Generic scenarios](../../../src/sxm_mobility/experiments/run_scenarios.py)

| Result status | Comparison rule |
| --- | --- |
| `comparable` | Both cases converged, all positive demand was served, and served rates match. Separate TSTT and congestion-delay deltas are available. |
| `comparable_with_demand_change` | Both cases converged and served their requested OD, with an explicit demand change. Show the warning about varying trip populations. |
| `non_comparable_unserved` | Scenario lost routed demand. Preserve served-cohort measures and the list of unreachable rows. Suppress ordinary deltas and improvement fields. |
| `non_comparable_no_served_demand` | Averages are undefined because a case has no served demand. |
| `non_comparable_solver_status` | One or both solves lack a convergence claim. Preserve diagnostic values and suppress ordinary deltas and improvement fields. |
| `failed` | A case cannot be applied or solved. Retain its reason and continue evaluating other cases. |

Valid rows may expose `served_cohort_delta_tstt` and `served_cohort_delta_delay` for analysis of the computed cohorts. A non-comparable row's ordinary delta or improvement fields are null. Delay-only improvements are labeled as such, including in bypass results. Bypass still uses the existing near-edge search for exploratory candidate generation. [Comparison logic](../../../src/sxm_mobility/scenarios/runner.py) · [Demand sweep](../../../src/sxm_mobility/experiments/run_demand_reduction.py) · [Bypass](../../../src/sxm_mobility/experiments/run_bottleneck_bypass.py)
