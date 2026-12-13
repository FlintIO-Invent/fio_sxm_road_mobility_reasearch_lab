# Benchmark workloads and methodology

Canonical reference data came from the retained sealed Phase 2E.1 fixture. Each workflow reads the same pinned graph and verified publications. Timed writes use a new data root. Evidence follows the original graph and OD fingerprints and records each sample, with medians and ranges computed from the recorded samples.

The synthetic scaling fixtures use a deterministic node permutation, eight shared origins, or a cycle of the first 25 canonical OD pairs. The origin and destination pool is the largest strongly connected component. The workload keeps total demand fixed at 25,000 veh/h with uniform per-row rates and records actual pair and origin counts. The mostly unique series covers 250, 500, 1,000 and 2,500 rows. At 2,500 rows, some origins repeat because there are fewer than 2,500 network nodes. The short assignment scaling runs use two fixed iterations as a distinct controlled workload. The ordinary baseline and matched replay use the original convergence settings. The isolated-destination fixture keeps the endpoints and changes reachability by closing connectivity to one destination. Small directed networks exercise exact ties and parallel keys.

Each ordinary in-process series uses five samples. Full-source experiments on matrices with at least 500 rows, large two-iteration solves, full baseline commands in-process, and expensive matched CLI workloads use fewer samples to bound cost. The evidence preserves first-use and warm samples, wall time, process CPU, and process-level high-water RSS where captured. No OS caches were cleared. The weighted-strategy order rotates between samples. Full-source and target-bounded paths were compared to the existing bidirectional reference by exact path sequence and floating-point distance.

In-process wall measurements include Python call overhead within the stated operation. Process RSS is a high-water mark, in bytes on macOS, and is not a per-call allocation estimate. Subprocess timings include initialization and shutdown and record timeout and exit status independently of artifact publication. cProfile timings are isolated from the uninstrumented samples. The benchmark suites run serially on the host.

Run the harnesses from the source revision being measured under the same locked environment. Pass an owner-controlled fixture containing the verified Phase 2E.1 publications and a new output path. The in-process benchmarks used the same scratch-only `ARROW_IO_THREADS=1` setting on each revision. The shutdown probe explicitly varies that setting in its child processes.

```bash
export PYTHONPATH="$PWD/src:$PWD/scripts"
uv run --no-sync python docs/implementation/phase-2f/evidence/benchmark_routing.py "$FIXTURE"
uv run --no-sync python docs/implementation/phase-2f/evidence/benchmark_workflows.py "$FIXTURE" "$FRESH_RUN_ROOT"
uv run --no-sync python docs/implementation/phase-2f/evidence/cli_suite.py replay "$FRESH_REPLAY_ROOT"
```

The before-side source archive predates these harness files. Run the same harness by absolute path from each source root and set `SXM_PROJECT_ROOT` to that root. Use a fresh root for each shutdown or default-workload probe. Dashboard timings use AppTest against one owner-controlled two-baseline fixture, with the selected 25,000 veh/h run ID passed as the second argument. The first application startup and selection switch have one sample per source. Five additional reruns retain the same selection. The small alternating controls recheck timing anomalies separately from the original suites.

[Routing harness](evidence/benchmark_routing.py) · [Workflow harness](evidence/benchmark_workflows.py) · [Scenario preparation harness](evidence/benchmark_scenario_preparation.py) · [CLI timing harness](evidence/cli_suite.py)
