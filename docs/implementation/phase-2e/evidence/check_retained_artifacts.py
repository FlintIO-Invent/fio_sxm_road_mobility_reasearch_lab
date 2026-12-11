"""Read trusted prior-phase artifacts in place and prove legacy runs stay separate."""

import argparse
import json
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from sxm_mobility.demand.contract import read_bound_od
from sxm_mobility.experiments.repository import ArtifactRepository

parser = argparse.ArgumentParser()
for phase in ("a", "b", "c", "d"):
    parser.add_argument(phase, type=Path)
parser.add_argument("historical", type=Path)
args = parser.parse_args()
legacy = ArtifactRepository(args.a)
statuses = Counter(entry.status.value for entry in legacy.inspect())
assert statuses and set(statuses) == {"legacy"}
graph = legacy.graph_at(legacy.base_path)
phase2a_tables = sorted(legacy.runs_path.glob("*/*.parquet"))
table_rows = {path.name: pq.read_table(path).num_rows for path in phase2a_tables}
(baseline,) = sorted(legacy.runs_path.glob("baseline__*/od.parquet"))
od, od_id = read_bound_od(baseline, graph.graph, graph.graph_id)
assert len(od) == 250
assert table_rows["edge_results.parquet"] == graph.graph.number_of_edges()
proof = {
    "phase_2a": {
        "classification": dict(statuses),
        "parquet_files_decoded": len(phase2a_tables),
        "graph_id": graph.graph_id,
        "od_id": od_id,
    },
}
for phase in ("b", "c", "d"):
    repository = ArtifactRepository(getattr(args, phase))
    records = repository.published()
    assert len(records) == 5
    baselines = {
        int(r.manifest.total_demand_vph): r for r in records if r.manifest.experiment == "baseline"
    }
    assert set(baselines) == {18000, 25000}
    _, identity = repository.demand_for(baselines[25000])
    assert identity == od_id
    assert baselines[25000].manifest.inputs.graph.graph_id == graph.graph_id
    proof[f"phase_2{phase}"] = {"validated_publications": len(records), "reference_od_id": identity}

historical = ArtifactRepository(args.historical)
statuses = Counter(entry.status.value for entry in historical.inspect())
assert statuses == {"legacy": 22}
proof["tracked_historical"] = dict(statuses)
print(json.dumps(proof, indent=2))
