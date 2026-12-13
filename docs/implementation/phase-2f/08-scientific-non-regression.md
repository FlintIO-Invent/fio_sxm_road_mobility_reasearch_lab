# Scientific non-regression

The acceptance comparison uses the retained Phase 2E.1 sealed publications and a new candidate replay. Independent graph builds use the pinned July 2026 OSM cache. The established comparator requires exact graph and OD identities, typed node and edge tables, per-edge flows, bottleneck ranking, KPIs and baseline diagnostics. It checks each comparison against its own sealed parent lineage. The regenerated baseline IDs identify distinct publications.

The reference cohort contains the 25,000 and 18,000 veh/h baselines, four generic cases, three demand reductions and one bounded bypass. It tests capacity, closure with unserved demand, a connector and a deliberately invalid case. The Phase 2A comparator retains its original numerical tolerances. The larger synthetic matrices exercise computational scale within the screening model.

Two independent offline July graph builds agreed across all five recorded serialization digests and reproduced graph `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc` with 1,961 nodes and 4,419 directed edges. Both baselines kept their original bound OD IDs, served all 250 rows, and converged in 29 and 18 iterations with relative gaps of 0.9484% and 0.9680%. The canonical total system travel time was 8,445.43007107926 veh·h per modeled hour. Exact matching covered typed directed-link flows, bottleneck rankings, summary KPIs and solver diagnostics.

All eight case rows and their detail tables matched. The closure preserved 196.48362923618822 veh/h of explicit unserved demand and its non-comparable status. The invalid generic case retained its failure status. Both the failed publication and an interrupted stage remained hidden from public discovery, and historical artifacts retained their legacy classification. Each cohort kept its own verified parent lineage.

[Phase 2E.1 reference](../phase-2e-1/evidence/scientific.json) · [Scientific comparison](evidence/scientific.json) · [Publication read-back](evidence/publication.json) · [Historical numerical check](evidence/historical-readback.json)
