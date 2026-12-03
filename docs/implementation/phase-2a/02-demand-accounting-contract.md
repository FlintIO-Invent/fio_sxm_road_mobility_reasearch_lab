# Demand accounting contract

MOD-01 and DATA-01 found that unknown node IDs could silently drop demand and unreachable positive pairs could abort scenario batches. Phase 2A validates the OD cohort before assignment and treats scenario disconnection as a modeled outcome.

A canonical row is `(origin, destination, demand)`. IDs are positive signed 64-bit OSM node IDs and must exist in the reference graph. Demand is finite and nonnegative in vehicles per modeled hour. The assignment API also supports integer or nonempty string IDs in standalone toy graphs. It rejects malformed rows, nonnumeric, negative, infinite and NaN demand, invalid IDs and absent origins or destinations. `DemandInputError.issues` exposes the row position and reason. Missing nodes invalidate the cohort. They are separate from scenario unserved demand. [Demand validation](../../../src/sxm_mobility/demand/contract.py)

| Row type | Accounting |
| --- | --- |
| Positive demand, distinct reachable endpoints | Served. Participates in assignment and KPI averages. |
| Positive demand, distinct valid endpoints without a path | Unserved in a valid scenario. Retain zero-based row position, endpoints, rate and `unreachable` reason. A reference baseline fails with an actionable route diagnostic. |
| Zero demand, valid endpoints | Counted as a served zero-volume row without seeking a route. The row contributes zero to all totals. |
| Same valid origin and destination | Counted as served with zero network travel cost and no edge flow. A positive same-node row contributes to the served average denominator. Synthetic generation excludes these rows. |
| Invalid input | Reject the analysis. Invalid values do not enter demand totals. |

Positive directed reachability is evaluated using connected components of the graph of active links. The run reports requested, served and unserved OD row counts and rates, plus counts of zero-demand and same-node rows. Reconciliation is checked with compensated summation and a relative tolerance of `1e-12`. Independently verify flow conservation for the served rows. [Implementation](../../../src/sxm_mobility/demand/contract.py)

The new baseline is labeled synthetic, uses seed 42 and defaults to 250 weighted rows totaling 25,000 veh/h. Weighted sampling uses an ordered node population and modeling road classes so the same graph, Python-runtime algorithm and settings generate the same matrix regardless of node insertion order. OD rows may repeat. Draws are normalized to the requested total within floating-point precision. The manifest records mode, seed, size and target demand. [Generator](../../../src/sxm_mobility/demand/od_generation.py)

Parquet `od.parquet` declares Arrow types and embeds the schema version, parent graph ID and an OD fingerprint over the ordered typed rows and graph ID. The reader checks the identity, reconstructs and validates the values, and verifies the content fingerprint. Legacy OD file helpers remain available to exploratory readers. The Phase 2A baseline and comparison commands require the bound contract. [OD read and write](../../../src/sxm_mobility/demand/contract.py) · [Test cases](../../../tests/test_assignment_contract.py)
