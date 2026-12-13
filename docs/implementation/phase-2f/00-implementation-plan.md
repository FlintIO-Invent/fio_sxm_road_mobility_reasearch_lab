# Phase 2F implementation plan

The starting source is the staged Phase 2E.1 tree on `main`, now recorded by `ce42635`. The audited index tree `cbfef3ba99f4ad1db0ae5f4069d4d304f56473f0` matches that commit's tree and is archived independently for reproducible comparisons. The accepted lock SHA-256 is `a0282fb43e4bc7052751a6861cd6dbba3c2fcc16c62a6b9206ae03091a127dc3`. The existing Intel macOS CPython 3.12.16 locked environment and July OSM cache supply both sides. Retained sealed Phase 2E.1 runs include both baseline loads and the eight matched case rows.

Measure routine operations with five serial samples, preserving individual wall and CPU times, process peak RSS and OD structure. Record independently launched CLI timing and timeout status separately from in-process microbenchmarks and cProfile. Use fixed 25,000 veh/h synthetic matrices for the OD-size comparison. Record first-use and warmed samples without clearing OS caches. Bounded expensive tests record their actual repetitions and caps.

| Candidate | Expected benefit | Acceptance gate |
|---|---|---|
| Group origins using full or target-bounded searches | Fewer searches on shared-origin workloads | Exact distances, ordered routes, edge keys and floating-point outcomes against the existing bidirectional search |
| Reuse identical pair routes for one cost state | Fewer searches for duplicate rows | Preserve the original row order and every numeric addition, reset with each cost state |
| Reuse solver calculations or costs | Less work per active link or iteration | Preserve BPR validation, numerical operations, actual iteration count, diagnostics and conservation |
| Reduce redundant mutation and reference work | Less repeated graph and artifact processing | Preserve owned graph boundaries, isolation, checksummed bytes and exact research lineage |
| Reduce repeated validated graph and OD reads | Faster shared artifact access | Use the same verified bytes for parsing, with fresh trust-boundary checks on independent calls |
| Change presentation preparation | Smaller payload or faster reruns | Preserve geometry, labels, app design, selection, local SVG and tile-free MapLibre |
| Diagnose PyArrow process completion | Reliable exit after atomic publication | Use bounded subprocesses and independent artifact and process checks, including the previous scoped I/O setting |

The ordinary canonical workload and larger synthetic fixtures are screening workloads. Preserve exact model results where the contracts require equality and use existing tolerances for historical numerical checks. Keep only candidates supported by repeatable timings and targeted regressions. Leave the dependency lock, historical publications and existing technical review phases intact.

[Phase 1 performance audit](../../audits/repository-health/07-performance-assessment.md) · [Solver contract](../phase-2a/03-solver-and-convergence-methodology.md) · [KPI contract](../phase-2a/04-kpi-and-comparison-contract.md) · [Artifact contracts](../phase-2b/04-shared-artifact-reader.md) · [Earlier engine measurements](../phase-2c/09-performance-profile.md) · [Earlier presentation measurements](../phase-2d/08-presentation-performance.md) · [Verified Phase 2E.1 baseline](../phase-2e-1/05-scientific-and-application-verification.md)
