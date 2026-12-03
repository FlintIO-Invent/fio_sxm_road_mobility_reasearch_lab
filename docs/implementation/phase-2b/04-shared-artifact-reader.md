# Shared artifact reader and CLI

```mermaid
flowchart LR
    Cache["Pinned July OSM cache"] --> Build["Network builder"]
    Build --> Base["Working bundle"]
    Base --> Baseline["Baseline runner"]
    Baseline --> Model["OD, MSA/BPR and KPIs"]
    Scenarios["Generic, demand and bypass runners"] --> Model
    Model --> Stage["Private artifacts and manifest"]
    Stage --> Verify["Schema, integrity and lineage validation"]
    Verify -->|Atomic local rename| Runs["Published runs"]
    Runs --> Reader["ArtifactRepository"]
    Reader -->|Exact parent graph and OD| Scenarios
    Reader --> Dashboard["Five Streamlit pages"]
    Legacy["Tracked historical runs"] --> Reader
```

`ArtifactRepository(data_root)` is independent of Streamlit and the analytical solver. Its methods return run records, classified entries, validated DataFrames or graph/OD inputs. The dashboard owns the selector and display formatting. The CLI owns settings resolution and invokes orchestration. The staged writer and reader share the same publication contract.

| Method | Result |
| --- | --- |
| `inspect(experiment=None)` | Published-area entries classified as published, legacy, incomplete, invalid, or unsupported, each with a diagnostic when appropriate. |
| `published(experiment=None)` | Validated current records in descending creation time. |
| `load(run_id)` | A validated current run or a structured `ArtifactContractError` / `UnsupportedSchema`. |
| `related(baseline, experiment)` | Runs explicitly naming that parent. Invalid matches retain their diagnostics. A run whose manifest cannot identify a parent stays outside matched discovery and can be examined through `inspect`. |
| `table(record, filename)` | A result DataFrame from the declared table registry after schema, manifest and file digest checks. |
| `graph_for(baseline)`, `graph_nodes(baseline)`, `graph_edges(baseline)`, `demand_for(baseline)` | Verified published snapshot and graph-bound inputs. |
| `unpublished()` | Diagnostics for private unfinished and failed stages. |

Identifiers are restricted path components. Run artifacts use a fixed inventory. Nested symlinks, absolute artifact paths and traversal components are rejected. The configured root resolves once per repository. Legacy raw path helpers remain for notebooks and explicit research paths. The convenience `run_manager.list_runs()` now lists validated publications, so use `inspect()` when historical records are needed.

## CLI usage

Set `SXM_DATA_DIR` to an isolated new path before building a graph. The default root is the checkout's `data/` directory. An explicitly supplied relative path is resolved from the invocation directory. Keep the analytical settings for each experiment matched to its chosen baseline.

```bash
export SXM_DATA_DIR="$(mktemp -d "${TMPDIR:-/tmp}/mobility-2b.XXXXXX")"
uv run --no-sync python scripts/build_graph.py
uv run --no-sync python scripts/run_baseline.py
# Set SXM_BASELINE_RUN to the printed ID to select a specific published baseline.
uv run --no-sync python scripts/run_scenarios.py
SXM_DEMAND_REDUCTIONS='[0.2]' uv run --no-sync python scripts/run_demand_reduction.py
SXM_MAX_TO_TEST=1 uv run --no-sync python scripts/run_bottleneck_bypass.py
uv run --no-sync streamlit run scripts/streamlit_app.py
```

If omitted, `SXM_BASELINE_RUN` uses the newest validated baseline in that root. To inspect a prior result with complete analytical fields but without publication metadata, explicitly open its legacy artifacts for offline research or run a new baseline using the validated source. Existing Phase 2A comparison outputs are preserved and not imported as sealed research. [Reader](../../../src/sxm_mobility/experiments/repository.py)
