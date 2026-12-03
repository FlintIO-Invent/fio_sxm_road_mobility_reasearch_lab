"""Read back two isolated Phase 2A build roots and independently verify persisted results."""

import json
import math
import sys
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

import pandas as pd

from sxm_mobility.config import settings
from sxm_mobility.demand.contract import read_bound_od
from sxm_mobility.experiments.reference import load_baseline_reference, solver_from_settings
from sxm_mobility.network.bundle import FILES, load_graph_bundle, sha256_file


def verify_baseline(data: Path):
    settings.data_dir = data
    base = data / "processed" / "base"
    bundle = load_graph_bundle(base)
    reference = load_baseline_reference(bundle, solver_from_settings())
    path = reference.run_path
    manifest = json.loads((path / "manifest.json").read_text())["analysis"]
    od, od_id = read_bound_od(path / "od.parquet", bundle.graph, bundle.graph_id)
    links = pd.read_parquet(path / "edge_results.parquet")
    diagnostics = manifest["solver_diagnostics"]
    net_link = defaultdict(list)
    net_od = defaultdict(list)
    for row in links.itertuples():
        net_link[row.u].append(row.flow)
        net_link[row.v].append(-row.flow)
        assert math.isclose(row.delay, row.flow * (row.time_s - row.freeflow_time_s) / 3600)
        assert math.isclose(row.v_c, row.flow / row.capacity)
    for o, d, q in od:
        net_od[o].append(q)
        net_od[d].append(-q)
    residual = max(abs(math.fsum(net_link[n]) - math.fsum(net_od[n])) for n in bundle.graph)
    assert residual <= diagnostics["balance_tolerance_vph"]
    demand = manifest["demand"]
    assert (demand["requested_rows"], demand["served_rows"], demand["unserved_rows"]) == (250, 250, 0)
    assert math.isclose(math.fsum(row[2] for row in od), 25000)
    assert demand["requested_demand_vph"] == demand["served_demand_vph"] + demand["unserved_demand_vph"]
    kpis = reference.kpis
    for key in ("tstt", "delay"):
        total = math.fsum(links[key])
        assert math.isclose(total, kpis[key], rel_tol=1e-12)
        per_vehicle = "avg_travel_time_min" if key == "tstt" else "avg_delay_min"
        assert math.isclose(total / demand["served_demand_vph"] * 60, kpis[per_vehicle], rel_tol=1e-12)
    system = diagnostics["system_cost_veh_seconds_per_hour"]
    shortest = diagnostics["shortest_path_cost_veh_seconds_per_hour"]
    assert math.isclose((system - shortest) / system, diagnostics["relative_gap"], rel_tol=1e-12)
    assert diagnostics["relative_gap"] <= reference.solver.tolerance and diagnostics["converged"]

    return {
        "run": path.name,
        "graph_id": bundle.graph_id,
        "od_id": od_id,
        "canonical_nodes": len(bundle.graph),
        "directed_edges": bundle.graph.number_of_edges(),
        "bundle_artifacts": {file: sha256_file(base / file) for file in FILES},
        "demand": demand,
        "solver": diagnostics,
        "kpis": kpis,
        "unserved_and_link_checks": "verified",
    }, reference


def verify_comparisons(data_root: Path, baseline):
    rows = []
    results = {
        "scenarios": "results_scenarios.parquet",
        "demand_reduction": "results_solution_experiment_path.parquet",
        "bottleneck_bypass": "bottleneck_bypass_experiment_path.parquet",
    }
    for experiment, filename in results.items():
        for folder in sorted((data_root / "processed" / "runs").glob(f"{experiment}__*")):
            summary = json.loads((folder / "manifest.json").read_text())["analysis"]
            frame = pd.read_parquet(folder / filename)
            assert len(frame) == summary["cases"]
            assert summary["parent_baseline_id"] == baseline.run_path.name
            if summary["status"] == "empty_configuration":
                rows.append({"experiment": experiment, "status": "empty_configuration"})
                continue
            for row in frame.to_dict("records"):
                assert row["reference_od_id"] == baseline.od_id
                assert row["parent_graph_id"] == baseline.bundle.graph_id
                status = row["comparison_status"]
                if status == "failed":
                    assert row["error"] and pd.isna(row["delay_improvement"])
                    rows.append({"experiment": experiment, "status": status, "error": row["error"]})
                    continue
                assert row["requested_rows"] == row["served_rows"] + row["unserved_rows"]
                assert math.isclose(row["requested_demand_vph"], row["served_demand_vph"] + row["unserved_demand_vph"])
                assert row["max_node_residual_vph"] <= row["balance_tolerance_vph"]
                if status.startswith("non_comparable"):
                    assert pd.isna(row["delta_delay"]) and pd.isna(row["delay_improvement"])
                if experiment == "demand_reduction":
                    expected = baseline.kpis["requested_demand_vph"] * (1 - row["reduction_pct"] / 100)
                    assert math.isclose(row["requested_demand_vph"], expected, abs_tol=1e-9)
                else:
                    assert row["reference_od_id"] == row["scenario_od_id"]
                if experiment == "bottleneck_bypass":
                    geometry = pd.read_parquet(folder / "bottleneck_bypass_edge_experiment_path.parquet")
                    assert row["scenario_id"] in set(geometry.scenario_id)
                case = {key: row.get(key) for key in (
                    "scenario_name", "reduction_pct", "solver_status", "iterations", "relative_gap",
                    "requested_demand_vph", "served_demand_vph", "unserved_demand_vph", "unserved_rows",
                    "tstt", "delay", "avg_travel_time_min", "avg_delay_min", "delta_tstt", "delta_delay",
                )}
                rows.append({
                    "experiment": experiment, "status": status, **case,
                    "warnings": json.loads(row["warnings_json"]),
                })
    statuses = {row["status"] for row in rows}
    assert {"empty_configuration", "failed", "non_comparable_unserved", "comparable", "comparable_with_demand_change", "non_comparable_no_served_demand"} <= statuses
    return rows


first, second = map(Path, sys.argv[1:3])
a, reference = verify_baseline(first)
b, _ = verify_baseline(second)
for key in ("graph_id", "od_id", "bundle_artifacts", "demand", "solver", "kpis"):
    assert a[key] == b[key], key
comparison = verify_comparisons(first, reference)

settings.data_dir = first
try:
    load_baseline_reference(replace(reference.bundle, graph_id="incompatible"), reference.solver)
except ValueError as error:
    assert "graph identity or schema mismatch" in str(error)
else:
    raise AssertionError("Incompatible graph accepted")

try:
    load_baseline_reference(reference.bundle, replace(reference.solver, max_iterations=3))
except ValueError as error:
    assert "solver configuration mismatch" in str(error)
else:
    raise AssertionError("Incompatible solver accepted")

print(json.dumps({
    "baseline": a, "repeat_baseline": b["run"], "identical_graph_artifacts": True,
    "incompatible_graph_and_solver_rejected": True, "scenario_results": comparison,
}, indent=2, allow_nan=False, default=lambda value: None if pd.isna(value) else str(value)))
