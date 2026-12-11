# Scientific compatibility verification

The scientific acceptance cohort is the July 2026 graph and the two sealed Phase 2C baselines reviewed again in Phase 2D. The source snapshot, edge model, demand settings and simulation engine are preserved. The candidate replay rebuilds the graph twice from the pinned local OSM cache. It runs the 25,000 veh/h baseline (seed 42), the 18,000 veh/h baseline (seed 79), four generic cases, demand reductions of 10%, 20% and 40%, and one bypass candidate. The second baseline remains an unrelated comparison control.

Both rebuilds reproduced the canonical fingerprint `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc`, 1,961 nodes and 4,419 directed edges. Exact node and edge tables and validated graph metadata covered identifiers, parallel edges, CRS, geometry, capacity, speed and free-flow travel time. Both baselines matched their reference OD fingerprints and rows, per-edge assignments, bottleneck rankings, demand, KPIs and solver diagnostics. The sealed reader verified all input and output checksums and case lineage.

| Regenerated baseline | Requested and served | Unserved | Solver | Relative gap |
|---|---|---|---|---:|
| Seed 42 | 25,000 veh/h across 250 rows | 0 veh/h, 0 rows | Converged in 29 iterations | 0.009484165483528977 |
| Seed 79 | 18,000 veh/h across 250 rows | 0 veh/h, 0 rows | Converged in 18 iterations | 0.009679973095433184 |

All eight matched case rows and their detail and geometry tables reproduced the reference values. Capacity and connector rows remained comparable, the closure remained non-comparable because of unserved demand, and the invalid capacity definition remained visible as failed. The three demand reductions retained their comparable-with-demand-change status, and the bounded bypass remained comparable. The regression suite covers BPR examples, MSA, route ties, disconnected demand and flow conservation.

The existing Phase 2C historical comparator also reproduced the Phase 2A baseline and five numerical reference cases, including the closure with unserved demand, using the established tolerances. The Phase 2E equality checks introduced no numerical tolerance changes.

GraphML and the compatibility pickle matched the reference byte for byte. The nodes and edges Parquet files record PyArrow 23.0.1 in their writer metadata, and their changed file digests changed the graph bundle manifest. The reader decoded the same typed tables, and all five graph files were byte-identical across the two independent candidate rebuilds. The replay scope is the bounded reference cohort.

[Research replay program](evidence/replay_candidate.sh) · [Cross-version comparator](evidence/verify_scientific_candidate.py) · [Scientific and serialization read-back](evidence/scientific.json) · [Publication replay](evidence/publication.json) · [Phase 2A numerical cross-check](evidence/phase2a-cross-check.json)
