# Testing and functional health

Checks ran against `git archive HEAD` in `/tmp/mobility-audit.gLlyv4`. Experiment outputs used private temporary data roots. No tracked source, lockfile, graph, run data or database was edited. The audited pickle was the repository-owned artifact. Both application listeners were bound to loopback for local inspection.

## Component classification

| Component | Classification | Evidence |
| --- | --- | --- |
| Locked Python dashboard/API/dev environment | Verified functional | Locked install, package compatibility, tests and runtime launches succeeded on CPython 3.12.16. |
| OSMnx graph construction and serialization | Functional with limitations | February and July cache replays completed in isolation and published coherent bundles. A repeat of the February cache changed some link attributes. |
| Live OSM acquisition | Not verified | Requests were blocked in cache replay. No current network data was downloaded. |
| Stored graph and table reads | Functional with limitations | Computation and display files loaded, but describe different topology and lack an enforced data contract. |
| Synthetic OD and Parquet | Verified functional | Normal seeded generation, target totals and persisted matrices confirmed. Existing generator has no reachability validation. |
| BPR/MSA and KPI kernel | Functional with limitations | Exact synthetic checks, conservation and gap diagnostics completed. Unreachable pairs raise, absent nodes drop demand, and there is no default stopping criterion. |
| Default baseline command | Verified functional | Exit 0 at 30 iterations, 250 fresh OD rows, 50 bottleneck rows, one 13-column KPI row and manifest. Fresh travel time 19.794 min/veh, delay 9.312 min/veh. |
| Generic scenario command | Functional with limitations | Exit 0 at 5 iterations, seven KPI and seven parameter rows against a matched five-iteration reference. Empty config failed. Synthetic cut-edge closure failed. |
| Demand reduction command | Functional with limitations | Exit 0 at 5 iterations with eight sweep rows. With prior OD reused on the current graph, 248/250 pairs had both endpoints. An absent baseline raises `TypeError`. |
| Bypass command | Functional with limitations | Exit 0 at 5 iterations with three historical bottleneck rows sampled in a copy. All three generated matching KPI and geometry rows. The full default 50-row sweep was not rerun. |
| Persistence and run selection | Functional with limitations | New manifests and tables are readable. Run IDs have minute precision, schemas vary, and incomplete runs can shadow working runs. |
| Streamlit pages and visualizations | Functional with limitations | Five pages rendered and connector selection worked. Two basemap views displayed key-required watermarks. Partial and corrupt artifacts can surface exceptions. |
| External CARTO basemap | Broken | Background tiles were watermarked in both verified spatial pages, with no app fallback. |
| FastAPI health route | Verified functional | Uvicorn returned HTTP 200 and `{"status":"ok"}`. |
| Runtime scenario configuration, generic scenario UI, queued jobs, application DB | Not implemented | Existing modules provide configuration defaults, script parameters and read-only display. No production route or worker implements these capabilities. |
| Empirical calibration and validation | Not implemented | No independent observed-data validation workflow or results were found in audited `main`. |
| Research notebook execution and hosted deployment | Not verified | The notebook and cached outputs were inspected; the notebook and hosted deployment were not run. |

## Repository test results

`runtime/bin/python -m pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing -o addopts=` → 9 passed in 191.18 s on a cold, shared audit host. Coverage was 184 of 872 statements (21%) for the selected modules. Tests cover BPR monotonicity, total delay sign, OD scaling, two executive presentation calculations and a toy pipeline. Experiments, API, OSM IO and scenario catalog had 0% measured coverage. Main Streamlit pages were outside the coverage target. There is no existing test for equilibrium accuracy, OD conservation with missing or disconnected demand, serialization/CRS, real CLI persistence or browser regression. [Complete output](evidence/pytest.txt)

## Command log

Commands in this section ran at the archived checkout root unless stated. Log redirects and directory setup use scratch artifacts. The audit scripts and selected transcripts are retained in [evidence](evidence).

### Checkout and environment

```sh
# Original checkout
git status --short --branch
git status --ignored --short
git log -12 --date=short --format='%h %ad %s'
git branch -av
git ls-files
git rev-list --left-right --count main...origin/main
git rev-list --left-right --count main...origin/develop
audit_dir=$(mktemp -d /tmp/mobility-audit.XXXXXX)
git archive HEAD | tar -x -C "$audit_dir"

# Archived checkout
python3 -m venv /tmp/mobility-audit.gLlyv4/bootstrap
/tmp/mobility-audit.gLlyv4/bootstrap/bin/python -m pip --disable-pip-version-check install --no-cache-dir uv
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv python install 3.12
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv lock --check --offline
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv sync --locked --python 3.12 --extra geo --extra dashboard --extra api --extra dev
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" UV_PROJECT_ENVIRONMENT="$PWD/runtime" bootstrap/bin/uv sync --locked --python 3.12 --extra dashboard --extra api --extra dev
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv pip check --python runtime/bin/python
```

Initial status was clean. The branch matched the local remote-tracking ref. uv installed CPython 3.12.16 and lock check passed with 138 resolved packages. The first geo sync failed at the `pyproj==3.7.2` source build because a PROJ executable was unavailable. The runtime sync without geo passed, and the package check verified 116 installed packages. uv created a new executable symlink under `~/.local/bin` during interpreter setup. It was moved into the temporary audit directory, leaving no audit interpreter on the user PATH.

```sh
mkdir -p geo-tools
curl --fail --silent --show-error --location --max-time 45 https://micro.mamba.pm/api/micromamba/osx-64/latest -o geo-tools/micromamba.tar.bz2
tar -xf geo-tools/micromamba.tar.bz2 -C geo-tools bin/micromamba
env MAMBA_ROOT_PREFIX="$PWD/geo-tools/mamba-root" geo-tools/bin/micromamba create -y -r "$PWD/geo-tools/mamba-root" -p "$PWD/geo-tools/proj" -c conda-forge proj
env PROJ_DIR="$PWD/geo-tools/proj" PATH="$PWD/geo-tools/proj/bin:$PATH" UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv sync --locked --python 3.12 --extra geo --extra dashboard --extra api --extra dev
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv pip check --python .venv/bin/python
```

The temporary native PROJ 9.9.0 prefix enabled the source build of locked pyproj. Full geo/dashboard/API/dev sync and compatibility check for 121 packages passed. The native binaries and build products were confined to the audit copy. Matplotlib generated a font cache on first import, which was moved into the audit directory and reused there for the warm graph rebuild.

### Static, model and geospatial checks

```sh
runtime/bin/ruff check --output-format=json src scripts tests
runtime/bin/black --check src scripts tests
runtime/bin/mypy src scripts tests
runtime/bin/python -m pytest --cov=sxm_mobility --cov=scripts/apps --cov-report=term-missing -o addopts=
env PYTHONPATH=. runtime/bin/python evidence/check_model.py model
env PYTHONPATH=. runtime/bin/python evidence/check_model.py data
env PYTHONPATH=. /usr/bin/time -l runtime/bin/python -u evidence/check_model.py bench --extended
env PROJ_DATA="$PWD/geo-tools/proj/share/proj" SXM_DATA_DIR="$PWD/cache-build-root" /usr/bin/time -l .venv/bin/python evidence/check_cached_build.py cache
env PROJ_DATA="$PWD/geo-tools/proj/share/proj" SXM_DATA_DIR="$PWD/cache-build-notebook" /usr/bin/time -l .venv/bin/python evidence/check_cached_build.py notebooks/cache
env MPLCONFIGDIR="$PWD/mpl-cache" PROJ_DATA="$PWD/geo-tools/proj/share/proj" SXM_DATA_DIR="$PWD/cache-build-warm" /usr/bin/time -l .venv/bin/python evidence/check_cached_build.py cache
runtime/bin/python evidence/compare_replays.py
```

Ruff exited 1 with 49 diagnostics. Black exited 1 with 20 files to reformat. Mypy exited with 35 errors in 23 files before deeper checking, including missing pandas/NetworkX/Plotly type information, OSMnx absent from this runtime subset, and duplicate resolution as `apps.executive` and `scripts.apps.executive`. The model and data probes passed. The first exploratory timing probe found the two missing OD endpoint rows when the post-assignment shortest-cost calculation attempted to use them. The final probe calculates a gap for served OD and reports both totals. All three OSM replays exited 0 with a probe that blocked live HTTP. The February and July runs each wrote all four expected files. Replay and tracked files were then compared by node IDs, edge keys and model attributes. Matching keys identified the February source for the display graph and the July source for the engine graph. Capacity differed on five edges between two builds from the same February cache. [February replay](evidence/build-root-cache.txt) · [July replay](evidence/build-notebook-cache.txt) · [Repeat build](evidence/build-warm-cache.txt) · [Comparison](evidence/compare-replays-final.txt). [Mypy output](evidence/mypy.txt) · [Model output](evidence/model.txt) · [Benchmarks](evidence/bench-retry.txt)

### Baseline, scenarios and failure cases

The baseline and scenario profiles copied the four tracked graph files into their scratch data roots. Demand and bypass also copied `baseline__20260718_0143`. The bypass probe wrote the first three bottleneck rows to the copy with `pd.read_parquet(source).head(3).to_parquet(target, index=False)`. Scenario comparison used a fresh matched reference run.

```sh
env SXM_DATA_DIR="$PWD/fresh" /usr/bin/time -l runtime/bin/python scripts/run_baseline.py
env SXM_DATA_DIR="$PWD/scenario-data" SXM_MSA_ITERS=5 /usr/bin/time -l runtime/bin/python scripts/run_baseline.py
env SXM_DATA_DIR="$PWD/scenario-data" SXM_MSA_ITERS=5 /usr/bin/time -l runtime/bin/python scripts/run_scenarios.py
env SXM_DATA_DIR="$PWD/demand-data" SXM_MSA_ITERS=5 /usr/bin/time -l runtime/bin/python scripts/run_demand_reduction.py
env SXM_DATA_DIR="$PWD/bypass-data" SXM_MSA_ITERS=5 /usr/bin/time -l runtime/bin/python scripts/run_bottleneck_bypass.py
env SXM_DATA_DIR="$PWD/failure" runtime/bin/python scripts/run_demand_reduction.py
env SXM_DATA_DIR="$PWD/failure" SXM_OD_N_PAIRS=2 SXM_MSA_ITERS=1 SXM_SCENARIOS_CAP_TOP_K=0 SXM_SCENARIOS_DO_CLOSURE=false SXM_SCENARIOS_DO_CONNECTOR=false runtime/bin/python scripts/run_scenarios.py
```

The first five commands exited 0. Baseline output, seven generic cases, eight demand cases, three bypass rows and matching geometry were read back from persisted Parquet. The missing baseline command exited 1 with a `NoneType / str` error. The empty generic scenario selection exited 1 with `KeyError: 'delay_improvement'` after writing OD. See the [generated results excerpt](evidence/generated-runs.txt), [missing baseline traceback](evidence/no-baseline-demand.txt), [empty scenario traceback](evidence/empty-scenario.txt), and [performance measurements](07-performance-assessment.md).

### UI and API

```sh
runtime/bin/python -m uvicorn sxm_mobility.api.app:app --host 127.0.0.1 --port 18677
curl --fail --silent --show-error http://127.0.0.1:18677/health
env STREAMLIT_BROWSER_GATHER_USAGE_STATS=false runtime/bin/python -m streamlit run scripts/streamlit_app.py --server.headless true --server.address 127.0.0.1 --server.port 18676
curl --fail --silent --show-error http://127.0.0.1:18676/_stcore/health
/tmp/mobility-audit.gLlyv4/bootstrap/bin/python -m pip --disable-pip-version-check install --no-cache-dir playwright
env PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 bootstrap/bin/python evidence/check_browser.py
env PYTHONPATH=.:scripts runtime/bin/python evidence/check_ui_errors.py
```

Both health endpoints returned 200. The initial browser attempt used a 25 s first-heading timeout during cold initialization and timed out. The retry used 120 s element timeouts and captured all pages, both maps and mobile overview. The direct page error harness needed a longer script timeout and the `scripts` import root to match Streamlit's entry point. The final harness showed a friendly no-runs state and a friendly missing-KPI state after reading an available manifest. A missing manifest produced `FileNotFoundError`, and malformed KPI Parquet raised `ArrowInvalid`. [Browser evidence](evidence/browser.txt) · [Failure states](evidence/ui-errors.txt)

### Dependency advisory scan

```sh
/tmp/mobility-audit.gLlyv4/bootstrap/bin/python -m pip --disable-pip-version-check install --no-cache-dir pip-audit
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv export --locked --no-hashes --no-emit-project --extra geo --extra io --extra viz --extra dashboard --extra api --extra jobs --extra db --extra dev -o evidence/audit-requirements.txt
env XDG_CACHE_HOME="$PWD/audit-cache" bootstrap/bin/pip-audit --disable-pip --no-deps -r evidence/audit-requirements.txt -f json -o evidence/advisories.json
env UV_CACHE_DIR="$PWD/uv-cache" UV_PYTHON_INSTALL_DIR="$PWD/python" bootstrap/bin/uv pip freeze --python runtime/bin/python > evidence/installed.txt
rg '^[a-z0-9][a-z0-9_.-]*==' evidence/installed.txt > evidence/installed-pins.txt
env XDG_CACHE_HOME="$PWD/audit-cache" bootstrap/bin/pip-audit --disable-pip --no-deps -r evidence/installed-pins.txt -f json -o evidence/runtime-advisories.json
```

Both advisory scans returned 1 for matches. The all-extra export produced 158 advisory records in 20 versions. The installed-pins scan produced 157 records in 19. Details and scope appear in [security and hygiene](09-security-and-repository-hygiene.md).
