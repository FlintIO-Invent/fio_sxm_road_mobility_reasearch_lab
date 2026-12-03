# Dependency remediation proposal

Audit findings SEC-02 and ENV-02. Owner approval is required for a separate lock update. Version numbers in the [advisory register](evidence/advisories.tsv) are upstream fixed-in records. Resolve the first mutually compatible set that covers all applicable records, then rescan the selected platform exports.

| Order | Proposed change | Compatibility and release gate |
|---|---|---|
| 1 | Patch Arrow 22.0.0 to a compatible release covering the 23.0.1 fix. Patch settings and native XML/transport dependencies as compatible | Read original and fresh publications, preserve Arrow fields and graph and OD fingerprints, rerun the full offline geo suite, verify PROJ and native wheels, and test the full settings inventory. Review Requests, urllib3, certifi and idna together before any live acquisition |
| 2 | Resolve Streamlit/Tornado/protobuf, Pillow and GitPython as a dashboard compatibility group. Resolve FastAPI/Starlette/AnyIO as an API compatibility group | Test page rendering, full baseline selection, session behavior, loopback HTTP and WebSocket smoke coverage and API routing. The latest reported Starlette fixes span a major version boundary from locked 0.50.0, so test FastAPI constraints before selecting a pin |
| 3 | Patch pre-commit, virtualenv, filelock, pytest and remaining shared tooling. Remove the dormant Black dependency if repository-owner tooling confirms it is unused | Test hooks and deterministic CI from fresh caches, then check notebook and distribution metadata for consumers |
| 4 | Evaluate moving Streamlit, Plotly, DuckDB and unused integrations out of core, collapsing overlapping extras and introducing an explicit locked notebook profile | Review existing installs and notebook users. Validate isolated imports/commands and optional integrations before removing or moving any dependency declarations. Publish a migration note for users relying on transitives |

Approval covers changing `pyproject.toml` dependency declarations and regenerating `uv.lock` in a separate change. Compare the security report before and after, capture wheel and PROJ matrices, replay controlled numerical cases and the pinned July baseline, then review results before considering network exposure. Phase 2C applied no upgrades.
