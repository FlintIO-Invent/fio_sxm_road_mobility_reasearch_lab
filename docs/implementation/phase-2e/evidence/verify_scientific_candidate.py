"""Compare old and regenerated sealed research under the candidate dependency stack."""

import argparse
import hashlib
import json
from pathlib import Path

import pyarrow.parquet as parquet
from pandas.testing import assert_frame_equal

from sxm_mobility.experiments.artifact_schema import (
    BASELINE_KPI,
    BOTTLENECKS,
    BYPASS_CASES,
    BYPASS_GEOMETRY,
    CASES,
    DETAILS,
    EDGE_RESULTS,
    SWEEP,
)
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.network.bundle import FILES, MANIFEST

parser = argparse.ArgumentParser()
parser.add_argument("reference", type=Path)
parser.add_argument("candidate", type=Path)
parser.add_argument("repeat_graph", type=Path)
args = parser.parse_args()
reference = ArtifactRepository(args.reference)
candidate = ArtifactRepository(args.candidate)
repeat = ArtifactRepository(args.repeat_graph)


def compare_bytes(old: Path, new: Path) -> dict:
    results = {}
    for path in (*FILES, MANIFEST):
        before, after = (old / path).read_bytes(), (new / path).read_bytes()
        results[path] = {
            "same_bytes": before == after,
            "reference_sha256": hashlib.sha256(before).hexdigest(),
            "candidate_sha256": hashlib.sha256(after).hexdigest(),
        }
        if path.endswith(".parquet"):
            results[path]["reference_writer"] = parquet.ParquetFile(old / path).metadata.created_by
            results[path]["candidate_writer"] = parquet.ParquetFile(new / path).metadata.created_by
    return results


inputs = [store.graph_at(store.base_path) for store in (reference, candidate, repeat)]
assert len({bundle.graph_id for bundle in inputs}) == 1
repeat_files = compare_bytes(candidate.base_path, repeat.base_path)
assert all(file["same_bytes"] for file in repeat_files.values())
proof = {
    "graph_id": inputs[0].graph_id,
    "nodes": inputs[0].graph.number_of_nodes(),
    "directed_edges": inputs[0].graph.number_of_edges(),
    "graph_serialization": compare_bytes(reference.base_path, candidate.base_path),
    "repeat_candidate_serialization": repeat_files,
    "baselines": [],
    "comparisons": [],
}

old, new = reference.published(), candidate.published()
assert len(old) == len(new) == 5
for load in (25000, 18000):
    prior = next(
        r
        for r in old
        if r.manifest.experiment == "baseline" and r.manifest.total_demand_vph == load
    )
    update = next(
        r
        for r in new
        if r.manifest.experiment == "baseline" and r.manifest.total_demand_vph == load
    )
    first, second = prior.manifest.inputs, update.manifest.inputs
    assert first.graph.model_dump(exclude={"manifest_sha256"}) == second.graph.model_dump(
        exclude={"manifest_sha256"}
    )
    assert first.od_id == second.od_id
    assert prior.manifest.analysis == update.manifest.analysis
    assert reference.demand_for(prior) == candidate.demand_for(update)
    assert_frame_equal(
        reference.graph_edges(prior), candidate.graph_edges(update), check_exact=True
    )
    assert_frame_equal(
        reference.graph_nodes(prior), candidate.graph_nodes(update), check_exact=True
    )
    tables = (BASELINE_KPI, BOTTLENECKS, EDGE_RESULTS)
    for table in tables:
        assert_frame_equal(
            reference.table(prior, table), candidate.table(update, table), check_exact=True
        )
    proof["baselines"].append(
        {
            "requested_veh_h": load,
            "od_id": second.od_id,
            "demand": update.manifest.analysis["demand"],
            "solver_diagnostics": update.manifest.analysis["solver_diagnostics"],
            "kpis": update.manifest.analysis["kpis"],
            "exact_tables": list(tables),
        }
    )

for experiment, table_names in {
    "scenarios": (CASES, DETAILS),
    "demand_reduction": (SWEEP,),
    "bottleneck_bypass": (BYPASS_CASES, BYPASS_GEOMETRY),
}.items():
    (prior,) = (r for r in old if r.manifest.experiment == experiment)
    (update,) = (r for r in new if r.manifest.experiment == experiment)
    assert prior.manifest.inputs.od_id == update.manifest.inputs.od_id
    assert prior.manifest.inputs.graph.graph_id == update.manifest.inputs.graph.graph_id
    statuses = update.manifest.analysis["case_status_counts"]
    assert prior.manifest.analysis["case_status_counts"] == statuses
    checked = {}
    for table in table_names:
        before, after = reference.table(prior, table), candidate.table(update, table)
        if "parent_baseline_id" in before.columns:
            assert set(before.pop("parent_baseline_id")) == {
                prior.manifest.inputs.parent_baseline_id
            }
            assert set(after.pop("parent_baseline_id")) == {
                update.manifest.inputs.parent_baseline_id
            }
        assert_frame_equal(before, after, check_exact=True)
        checked[table] = len(after)
    proof["comparisons"].append(
        {"experiment": experiment, "case_status_counts": statuses, "exact_table_rows": checked}
    )

# The reference demand and convergence checks are exact across both stacks.
assert proof["baselines"][0]["solver_diagnostics"]["relative_gap"] == 0.009484165483528977
print(json.dumps(proof, indent=2, allow_nan=False))
