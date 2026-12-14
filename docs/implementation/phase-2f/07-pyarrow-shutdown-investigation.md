# PyArrow shutdown investigation

The Phase 2E.1 reference demand process published a sealed result and then stalled in the native Arrow thread-pool destructor. The stack shows an exit-time condition. Successful publication and successful CLI termination require separate checks. [Prior native stack](../phase-2e-1/evidence/reference-demand-shutdown.txt)

The isolated probe takes the same sealed 25,000 veh/h inputs, reserves a fresh root for each command and records wall time, exit status, timeout and validated publications. It checks a baseline, a generic invalid-capacity case and a demand reduction under the default process setting, then repeats the demand reduction with a process-scoped one-thread Arrow I/O setting. The harness can terminate its own process group at the deadline and inspects surviving artifacts afterward. The matched replay uses the previously verified scoped setting.

| Probe | Arrow I/O threads | Exit | Verified result |
|---|---|---:|---|
| Canonical baseline | Default | 0 | Baseline published |
| Generic invalid-case fixture | Default | 0 | Batch with a recorded failure published |
| One reference demand case | Default | 0 | Demand batch published |
| Same demand case | 1 | 0 | Demand batch published |
| Full default demand reductions | 1 | 0 | All eight cases published |
| Full default bypass | 1 | −15 | Deadline termination during execution with a private stage |

The single demand case took 12.45 s at the default and 12.16 s with one I/O thread. These single runs establish process completion. The active elapsed timer and OS elapsed timer diverged substantially for the baseline and full demand subprocesses. Those wall timings are excluded from the performance comparison. The bypass had no sealed publication, and its sample included active Python frames alongside the Arrow worker pool. The inherited post-publication stall did not reproduce in these probes. Its precise trigger and portability across hosts remain unresolved.

The repository retains PyArrow 23.0.1 and the ordinary process configuration. For a bounded rerun after a stall, `ARROW_IO_THREADS=1` is a verified process-local workaround on this host. Verify the result and exit status separately. [Probe harness](evidence/cli_suite.py) · [Shutdown outcomes](evidence/shutdown-probe.json) · [Default workload outcomes](evidence/default-workload-probe.json)
