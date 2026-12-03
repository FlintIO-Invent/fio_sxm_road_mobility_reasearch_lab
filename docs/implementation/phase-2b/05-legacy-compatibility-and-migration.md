# Legacy compatibility and graph migration

The tracked research history includes 22 older runs, plus the February GraphML/Parquet and July pickle mismatch identified in Phase 1. Phase 2A runs use analytical schema v1 with real OD and graph metadata but were written before publication sealing and graph snapshots. Both groups remain available for explicit offline research under the legacy classification. A legacy timestamp or byte count is never used to invent a parent or graph identity. The Streamlit sidebar labels legacy baselines and excludes them from the validated selector.

The validated routine uses typed GraphML and cross-checks the v1 Parquet representations. The repository verifies the Phase 2A pickle companion by digest without deserializing it. Canonical graph creation still checks the serialization of a pickle generated in that same process.

## Explicit local conversion

The converter accepts only the exact checked-in legacy pickle bytes with SHA-256 `792676f342714a17f70a3c2d857d851d1d3fa18e8fcbfc5c03b4286088129267`. It requires an explicit trust flag, verifies the bytes before deserializing a temporary copy, and exports to a new directory outside the historical data, cache or notebooks.

```bash
legacy_root=$(mktemp -d "${TMPDIR:-/tmp}/mobility-legacy.XXXXXX")
uv run --no-sync python scripts/migrate_legacy_graph.py --trust-repository-pickle --output "$legacy_root/export"
```

The verified export holds 1,961 nodes, 4,419 directed edge keys, EPSG:4326 coordinates and 3,048 stored geometries verified to `1e-12` coordinate units. Modeled times, speeds, lengths, capacities and direction fields match the original. `legacy-export.json` records source and output digests. The export stays a legacy asset. It supplies no lineage for historical results and does not replace the tracked GraphML or become a canonical baseline. [Converter](../../../scripts/migrate_legacy_graph.py) · [Verified export](evidence/legacy-export.json)
