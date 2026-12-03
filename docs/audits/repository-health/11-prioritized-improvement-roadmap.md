# Prioritized improvement roadmap

## Phase 2 · Foundational correctness and reproducibility

The first milestone is one repeatable baseline and scenario comparison built from a single identified graph and a documented synthetic OD fixture. Establish it before using new results in the strategy brief or expanding the interface.

| Order | Decision | Work and completion evidence | Findings |
| --- | --- | --- | --- |
| 1 | Preserve | Keep the OSMnx/NetworkX directed multigraph representation, small BPR/MSA and metric functions, independently callable batch tasks, baseline artifacts as historical evidence, and the evidence-and-limitations workflow. Capture reference behavior with small versioned fixtures. | DATA-01, TEST-01 |
| 2 | Repair | Align pickle, GraphML, node/edge tables and baseline OD. Add schema, CRS, topology and key-set checks with explicit diagnostics. Normalize mixed road and lane tags deterministically and compare repeat builds. Have the batch pipeline fail before publishing on an incompatible graph, OD or reference run. | DATA-01, DATA-03, DATA-04 |
| 3 | Repair | Make demand accounting explicit, reject invalid costs and zero/negative capacities, handle closures with a deliberate unserved-OD rule, guard missing baseline and empty scenario lists, and correct demand factor semantics. | MOD-01, MOD-02, MOD-03, MOD-04 |
| 4 | Introduce | Add flow-balance, exact small-network BPR/AoN and convergence checks. Record relative gap, iteration limits and unserved demand. Compare TSTT and delay on an identified reference and declare the reference and denominator in results. | MOD-01, MOD-02, TEST-01 |
| 5 | Refactor | Define versioned run and graph metadata, a shared artifact reader and an atomic publish operation with unique IDs. Expose the selected baseline and matching experiment outputs through the one reference. Separate orchestration, data loading and display calculations using the existing callable boundaries. | ARCH-01, ARCH-02, CODE-01 |
| 6 | Replace | Migrate untrusted or distributable graph ingestion to a typed, validated data format. Keep an explicit trusted migration path for the historical fixtures. Validate field types, multi-edge IDs, CRS, topology and costs on round-trip. | SEC-01, DATA-04 |
| 7 | Introduce | Establish a supported interpreter and OS matrix. Set up locked CI for lint, fixture tests, smoke runs and advisory triage. Decide production versus development dependency scope before updating locked versions under separate approval. | ENV-01, CODE-02, SEC-02, TEST-01 |
| 8 | Repair | Restore an attributed, working basemap through a supported renderer. Add fallback behavior and smoke checks for map rendering, missing manifests and corrupt artifacts, keeping the existing page flow. | UI-01, UI-03 |
| 9 | Remove | Retire unused toggles, duplicate loader paths, redundant extras and transient files only after caller and notebook checks. Keep deliberate fixtures and historical experiment evidence under an agreed retention and licensing policy. | ENV-02, CODE-01, SEC-03, SEC-04 |

Suggested completion checks for Phase 2 include a clean isolated locked install on a supported OS, an artifact bundle with matching topology and IDs, a run manifest that makes comparisons auditable, known answers for BPR units and flow balance, reasoned closure outcomes, an explicit solver gap, and a dashboard smoke test using the exact published fixture.

## Phase 3 · Scientific validation and model evolution

| Decision | Work | Dependency or acceptance evidence |
| --- | --- | --- |
| Replace | Replace the default demand assumptions in decision-facing experiments with a scoped OD estimate backed by counts, surveys, zone and destination information, and documented uncertainty. Preserve synthetic data as a separately labeled stress-testing mode. | Local data availability, study-area and time-period definition. Verify on holdout observations. |
| Introduce | Calibrate free-flow speeds, capacities and demand using counts and route times. Assess boundaries, lane direction, turn restrictions and junction effects. Test scenarios across plausible inputs and track whether rankings change. | Data agreements and clear calibration targets. Independent holdout evidence plus sensitivity ranges. |
| Repair | Validate connector eligibility, geometry and directional assumptions. Require explicit feasible candidate definitions for decision-facing scenarios. Report both congestion-delay and total-travel-time effects. | Junction, land, environmental and constructability review, plus field data. |
| Refactor | Profile and optimize unique-pair or origin-grouped routing and allocation, connector candidate evaluation, vector preparation and artifact IO after correctness tests are in place. | Check route-tie policy, flows, KPI tolerance and reproducible time/memory measurements. |

## Later product and interface development

| Decision | Work | Depends on |
| --- | --- | --- |
| Redesign | Design run selection, visibly matched comparison, map accessibility, result uncertainty and dashboard responsiveness around signed-off analytical workflows. | Phase 2 data contracts and stakeholder review of results interpretation. |
| Introduce | Add reviewed scenario authoring, background jobs, presets, API routes or deployment only when actual user workflows and operational requirements justify them. | Publication controls, authentication, production security review, versioned run interfaces and deployment ownership. |

Begin with Phase 2 items 1–4 as a bounded correctness sprint. Artifact publication and dashboard work can follow the same validated fixture. The audit phase ends with these reports and supporting evidence. Implementation awaits approval.
