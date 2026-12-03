"""Compare retained, validated Phase 2B and Phase 2C research without rerunning assignment."""

import argparse
import json
from pathlib import Path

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

parser = argparse.ArgumentParser()
parser.add_argument("phase2b_root", type=Path)
parser.add_argument("phase2c_root", type=Path)
args = parser.parse_args()
previous = ArtifactRepository(args.phase2b_root)
current = ArtifactRepository(args.phase2c_root)

before = previous.published()
after = current.published()
assert len(before) == len(after) == 5
proof = {"baselines": [], "comparisons": []}

for workload in (25000, 18000):
    original = next(
        r
        for r in before
        if r.manifest.experiment == "baseline" and r.manifest.total_demand_vph == workload
    )
    replay = next(
        r
        for r in after
        if r.manifest.experiment == "baseline" and r.manifest.total_demand_vph == workload
    )
    assert original.manifest.inputs == replay.manifest.inputs
    assert original.manifest.analysis == replay.manifest.analysis
    files = [BASELINE_KPI, BOTTLENECKS, EDGE_RESULTS]
    for name in files:
        assert_frame_equal(
            previous.table(original, name), current.table(replay, name), check_exact=True
        )
    proof["baselines"].append(
        {
            "requested_demand_vph": workload,
            "graph_id": replay.manifest.inputs.graph.graph_id,
            "od_id": replay.manifest.inputs.od_id,
            "exact_result_tables": files,
            "exact_analysis": True,
        }
    )

for experiment, files in {
    "scenarios": [CASES, DETAILS],
    "demand_reduction": [SWEEP],
    "bottleneck_bypass": [BYPASS_CASES, BYPASS_GEOMETRY],
}.items():
    (original,) = [r for r in before if r.manifest.experiment == experiment]
    (replay,) = [r for r in after if r.manifest.experiment == experiment]
    assert original.manifest.inputs.graph == replay.manifest.inputs.graph
    assert original.manifest.inputs.od_id == replay.manifest.inputs.od_id
    rows = {}
    for name in files:
        old, new = previous.table(original, name), current.table(replay, name)
        parent_columns = ["parent_baseline_id"] if "parent_baseline_id" in old.columns else []
        if parent_columns:
            assert set(old["parent_baseline_id"]) == {original.manifest.inputs.parent_baseline_id}
            assert set(new["parent_baseline_id"]) == {replay.manifest.inputs.parent_baseline_id}
        assert_frame_equal(
            old.drop(columns=parent_columns), new.drop(columns=parent_columns), check_exact=True
        )
        rows[name] = len(new)
    proof["comparisons"].append({"experiment": experiment, "exact_result_table_rows": rows})
print(json.dumps(proof, indent=2, allow_nan=False))
