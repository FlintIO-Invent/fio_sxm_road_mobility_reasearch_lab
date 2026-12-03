# End-to-end validation

The run commands used a copy of the validated Phase 2A July OSM graph bundle in an isolated data root. There was no live OSM acquisition. The existing graph fingerprint remained `0c6f92c3be04e73eedda0df58a75eb1ec41baf79e1beec22bbd9d0b7b69d81fc`, with 1,961 nodes and 4,419 directed edges. Both baselines sealed independent OD and provenance around that graph.

| Research reference | Synthetic OD | Assignment |
| --- | --- | --- |
| First baseline | Seed 42, 250 rows, 25,000 requested and served veh/h, zero unserved | 29 iterations, 0.9484% relative gap, converged at the 1% tolerance |
| Second baseline | Seed 79, 250 rows, 18,000 requested and served veh/h, zero unserved | Converged at the 1% tolerance, 0.9680% relative gap |

The first baseline published four generic cases, including a failed capacity input, a disconnected closure and two comparable network modifications. The demand batch published three cases at 10%, 20% and 40% reductions. A one-candidate bypass batch published matching KPI and geometry tables. The shared reader discovered **five valid runs** and verified graph and OD inputs, exact parent manifest digests, artifact inventories and checksums. The second baseline had no related scenario results. The independent publication readback exercised a missing-output failure and a child process exiting in the middle of writing. Both remained private and the earlier five published runs stayed discoverable.

## Reproduction

Use the installed locked geo/dashboard/dev environment from the checkout. `canonical` must point to a checked Phase 2A `processed/base` folder. The data root below is fresh.

```bash
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
export SXM_DATA_DIR="$(mktemp -d "${TMPDIR:-/tmp}/mobility-2b.XXXXXX")"
mkdir -p "$SXM_DATA_DIR/processed"
cp -R "$canonical" "$SXM_DATA_DIR/processed/base"
python scripts/run_baseline.py
# Set SXM_BASELINE_RUN to the first baseline ID printed above.
SXM_SCENARIOS_JSON="$(cat docs/implementation/phase-2a/evidence/scenarios.json)" python scripts/run_scenarios.py
SXM_DEMAND_REDUCTIONS='[0.1,0.2,0.4]' python scripts/run_demand_reduction.py
SXM_MAX_TO_TEST=1 python scripts/run_bottleneck_bypass.py
SXM_OD_SEED=79 SXM_OD_TOTAL_DEMAND_VPH=18000 python scripts/run_baseline.py
python docs/implementation/phase-2b/evidence/verify_publication.py "$SXM_DATA_DIR"
python -m streamlit run scripts/streamlit_app.py --server.headless true --server.address 127.0.0.1 --server.port 18680
```

Chrome navigated all five pages with the same selected first baseline and exercised the missing demand experiment on the second. The browser harness used the locally installed Chrome executable via Playwright. The historical conversion ran separately into a new directory. Verification was limited to bounded scenario workloads and local storage on Intel macOS. Full scenario sweeps, production hosting and other storage types were outside this check. [Verified publications and failure records](evidence/publication-readback.json) · [Readback probe](evidence/verify_publication.py) · [Browser output](evidence/browser.txt) · [Browser probe](evidence/check_browser.py)
