# Configuration management

Audit finding CODE-01. Runtime settings are read from the process environment when `sxm_mobility.config` is first imported. Constructor arguments to `Settings` take precedence for programmatic callers. Environment names use the `SXM_` prefix and are matched case-insensitively by Pydantic Settings. The repository has no automatic `.env` loading. Export settings before launching a CLI or app and restart the process to pick up changes. Boolean environment values accept common true/false forms. Supply arrays as JSON.

| Environment variable | Default | Consumer and validation |
|---|---|---|
| `SXM_PROJECT_ROOT` | Checkout root for the editable install | Locates the pinned notebook cache, supplies the default data root and anchors code and lock provenance |
| `SXM_DATA_DIR` | `<project_root>/data` | Graph, runs and shared dashboard reader. An explicitly relative path resolves from the process working directory |
| `SXM_PLACE_QUERY`, `SXM_NETWORK_TYPE` | `Sint Maarten`, `drive` | Pinned builder requires this exact pair |
| `SXM_DEFAULT_SPEED_KPH`, `SXM_DEFAULT_CAPACITY_VPH_PER_LANE` | 40, 900 | Finite, positive fallback assumptions. Explicit OSM tags and road-class policies take precedence where applicable |
| `SXM_OD_MODE` | `weighted_total` | Only supported baseline OD mode |
| `SXM_OD_N_PAIRS`, `SXM_OD_TOTAL_DEMAND_VPH` | 250, 25,000 | Nonnegative integer row count and finite nonnegative veh/h. Positive demand requires at least one row |
| `SXM_OD_SEED` | 42 | Nonnegative NumPy seed for the baseline |
| `SXM_OD_FACTOR` | 1.0 | Adds one case for a non-default remaining-demand fraction in [0, 1] |
| `SXM_DEMAND_REDUCTIONS` | `[0.05,0.10,0.15,0.20,0.25,0.30,0.40,0.50]` | Demand-reduction sweep of fractions in [0, 1] |
| `SXM_BPR_ALPHA`, `SXM_BPR_BETA` | 0.15, 4.0 | Finite nonnegative alpha and finite positive beta |
| `SXM_MSA_ITERS`, `SXM_MSA_TOLERANCE`, `SXM_MSA_FIXED_ITERATIONS` | 30, 0.01, false | Positive iteration limit, gap tolerance [0, 1), and fixed-iteration mode. Fixed mode stores a null effective tolerance |
| `SXM_BASELINE_RUN` | Unset | Selects a specific compatible baseline for matched CLIs. Unset selects newest valid baseline. IDs use the `baseline__` prefix and safe identifier characters. The reader validates the selected run |
| `SXM_SCENARIOS_ENABLED`, `SXM_SCENARIOS_JSON` | true, unset | Generic scenarios can be disabled or receive a JSON array. Individual malformed cases still yield explicit failed rows |
| `SXM_SCENARIOS_CAP_TOP_K`, `SXM_SCENARIOS_CAP_PCT`, `SXM_SCENARIOS_DO_CLOSURE` | 5, 0.25, true | Default ranked network cases with a nonnegative count and finite nonnegative capacity increase fraction (values over 1 can represent increases over 100%) |
| `SXM_BASELINE_TOP_N_BOTTLENECKS` | 50 | Nonnegative cap for written baseline bottleneck rows |
| `SXM_MAX_TO_TEST` | 100 | Nonnegative cap for bypass candidates with fixed search parameters of 6 hops and 1,200 m |

The graph manifest records effective source, scope and construction parameters. Run manifests record requested versus actual demand, OD seed and generator settings, solver configuration and diagnostics, experiment parameters and parent lineage. Explicit scenario definitions are stored per case, including diagnostics for failed cases. Root paths and unrelated environment values are not copied into analytical manifests. The selected baseline's graph, OD and solver are authoritative for matched runs. The Streamlit selection and theme remain presentation state in the app and `.streamlit/config.toml`. The duplicate theme-independent browser setting in `pyproject.toml` was removed because Streamlit reads the dedicated config. No validated scientific defaults changed.
