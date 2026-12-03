"""Compare isolated Phase 2C outputs with the stored Phase 2A numerical reference."""

import argparse
import json
import math
from pathlib import Path

from sxm_mobility.experiments.artifact_schema import BYPASS_CASES, CASES, SWEEP
from sxm_mobility.experiments.repository import ArtifactRepository

parser = argparse.ArgumentParser()
parser.add_argument("data_root", type=Path)
parser.add_argument("phase2a_readback", type=Path)
args = parser.parse_args()
repository = ArtifactRepository(args.data_root)
historical = json.loads(args.phase2a_readback.read_bytes())
expected = historical["baseline"]
baseline = next(r for r in repository.published("baseline") if r.manifest.total_demand_vph == 25000)
assert baseline.manifest.inputs.graph.graph_id == expected["graph_id"]
assert baseline.manifest.inputs.od_id == expected["od_id"]
meta = baseline.manifest.analysis
assert meta["kpis"] == expected["kpis"]
assert meta["demand"] == expected["demand"]
assert meta["solver_diagnostics"] == expected["solver"]
assert (
    meta["solver_diagnostics"]["max_node_residual_vph"]
    <= meta["solver_diagnostics"]["balance_tolerance_vph"]
)

files = {"scenarios": CASES, "demand_reduction": SWEEP, "bottleneck_bypass": BYPASS_CASES}
cases = {}
for experiment, filename in files.items():
    (entry,) = repository.related(baseline, experiment)
    assert entry.record is not None
    table = repository.table(entry.record, filename)
    for row in table.itertuples(index=False):
        assert row.parent_baseline_id == baseline.run_id
        if row.comparison_status == "failed":
            assert isinstance(row.error, str) and row.error
            continue
        assert math.isclose(
            row.requested_demand_vph, row.served_demand_vph + row.unserved_demand_vph, abs_tol=1e-9
        )
        assert row.requested_rows == row.served_rows + row.unserved_rows
        assert row.max_node_residual_vph <= row.balance_tolerance_vph
    cases[experiment] = table

matched = []
for reference in historical["scenario_results"]:
    if reference["status"] in {"empty_configuration", "failed"}:
        continue
    experiment = reference["experiment"]
    table = cases[experiment]
    if experiment == "scenarios":
        table = table.loc[table["scenario_name"] == reference["scenario_name"]]
    if experiment == "demand_reduction":
        if reference["reduction_pct"] != 20:
            continue
        table = table.loc[table["reduction_pct"] == 20]
    (row,) = table.itertuples(index=False)
    assert row.comparison_status == reference["status"]
    assert row.solver_status == reference["solver_status"]
    assert row.iterations == reference["iterations"]
    for field in (
        "tstt",
        "delay",
        "avg_travel_time_min",
        "avg_delay_min",
        "relative_gap",
        "requested_demand_vph",
        "served_demand_vph",
        "unserved_demand_vph",
    ):
        assert math.isclose(getattr(row, field), reference[field], rel_tol=1e-10, abs_tol=1e-12), (
            experiment,
            field,
        )
    matched.append(
        {
            "experiment": experiment,
            "case": reference.get("scenario_name") or reference.get("reduction_pct"),
            "status": row.comparison_status,
            "iterations": int(row.iterations),
            "relative_gap": row.relative_gap,
            "requested_demand_vph": row.requested_demand_vph,
            "served_demand_vph": row.served_demand_vph,
            "unserved_demand_vph": row.unserved_demand_vph,
            "tstt": row.tstt,
            "delay": row.delay,
        }
    )
assert len(matched) == 5
print(
    json.dumps(
        {"graph_id": expected["graph_id"], "od_id": expected["od_id"], "cases": matched}, indent=2
    )
)
