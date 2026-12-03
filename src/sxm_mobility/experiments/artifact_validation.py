"""Cross-file and cross-run checks over the Phase 2A analytical results."""

from __future__ import annotations

import json
import math
from dataclasses import asdict

import pandas as pd
from shapely import from_wkt

from sxm_mobility.assignment.msa import SolverConfig
from sxm_mobility.demand.contract import ODRow, od_fingerprint
from sxm_mobility.demand.od_generation import scale_od
from sxm_mobility.experiments.artifact_schema import (
    ANALYSIS_SCHEMA,
    BASELINE_KPI,
    BOTTLENECKS,
    BYPASS,
    BYPASS_CASES,
    BYPASS_GEOMETRY,
    CASES,
    DEMAND,
    DETAILS,
    EDGE_RESULTS,
    SCENARIOS,
    SOLVER_VERSION,
    SWEEP,
    ArtifactContractError,
    RunManifest,
)
from sxm_mobility.network.bundle import GraphBundle

SOLVER_STATUSES = {"converged", "iteration_limit", "fixed_iterations", "no_served_demand"}
COMPARISONS = {
    "comparable",
    "comparable_with_demand_change",
    "non_comparable_unserved",
    "non_comparable_no_served_demand",
    "non_comparable_solver_status",
    "failed",
}


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ArtifactContractError(reason)


def validate_solver(manifest: RunManifest) -> None:
    info = manifest.analysis
    require(info["schema_version"] == ANALYSIS_SCHEMA, "Unsupported analytical schema")
    require(info["solver_version"] == SOLVER_VERSION, "Unsupported solver version")
    solver = SolverConfig(**info["solver_config"])
    require(
        asdict(solver) == info["solver_config"]
        and (solver.max_iterations, solver.alpha, solver.beta)
        == (manifest.msa_iters, manifest.bpr_alpha, manifest.bpr_beta),
        "Solver configuration disagrees with manifest",
    )
    require(info["graph_id"] == manifest.inputs.graph.graph_id, "Analysis graph identity mismatch")


def same_rate(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=1e-12, abs_tol=1e-10)


def _diagnostics(row, solver: dict) -> None:
    status = row["status"]
    require(status in SOLVER_STATUSES, "Unknown solver status")
    require(
        type(row["converged"]) is bool and row["converged"] == (status == "converged"),
        "Inconsistent convergence flag",
    )
    n = row["iterations"]
    maximum = solver["max_iterations"]
    tolerance = solver["tolerance"]
    gap = row["relative_gap"]
    require(
        type(n) is int and 0 <= n <= maximum and 0 <= gap <= 1,
        "Invalid iteration count or relative gap",
    )
    if status == "converged":
        require(
            n > 0 and tolerance is not None and gap <= tolerance,
            "Converged solve exceeds tolerance",
        )
    elif status == "iteration_limit":
        require(
            n == maximum and tolerance is not None and gap > tolerance,
            "Inconsistent iteration-limit status",
        )
    elif status == "fixed_iterations":
        require(n == maximum and tolerance is None, "Inconsistent fixed-iteration status")
    else:
        require(n == gap == 0, "No-served-demand solve must have zero iterations and gap")
    require(
        0 <= row["max_node_residual_vph"] <= row["balance_tolerance_vph"],
        "Invalid flow balance diagnostics",
    )
    cost = row["system_cost_veh_seconds_per_hour"]
    shortest = row["shortest_path_cost_veh_seconds_per_hour"]
    if status == "no_served_demand":
        require(cost == shortest == 0, "No-served-demand diagnostics must have zero costs")
    require(0 <= shortest <= cost + max(1e-10, cost * 1e-12), "Invalid solver cost diagnostics")
    require(
        same_rate(gap, (cost - shortest) / cost if cost else 0),
        "Relative gap disagrees with cost totals",
    )


def _numeric_contract(row) -> None:
    requested, served, unserved = (
        row["requested_demand_vph"],
        row["served_demand_vph"],
        row["unserved_demand_vph"],
    )
    require(
        requested >= 0
        and served >= 0
        and unserved >= 0
        and same_rate(requested, served + unserved),
        "Demand rates do not reconcile",
    )
    require(row["average_population"] == "served_demand", "Unsupported KPI population")
    for total, average in (("tstt", "avg_travel_time_min"), ("delay", "avg_delay_min")):
        value = row[average]
        require(row[total] >= 0, f"Negative {total}")
        if served:
            require(
                not pd.isna(value) and same_rate(value, row[total] / served * 60),
                f"{average} does not use the served-demand denominator",
            )
        else:
            require(
                pd.isna(value) and row[total] == 0, f"Invalid {total} or {average} for zero service"
            )


def _row_counts(row) -> None:
    requested, served, unserved = (
        row[f"{kind}_rows"] for kind in ("requested", "served", "unserved")
    )
    require(
        0 <= served <= requested
        and 0 <= unserved <= requested
        and requested == served + unserved
        and 0 <= row["zero_demand_rows"] <= served
        and 0 <= row["same_node_rows"] <= served,
        "OD row accounting does not reconcile",
    )


def validate_baseline(
    manifest: RunManifest, tables: dict[str, pd.DataFrame], graph: GraphBundle, od: list[ODRow]
) -> None:
    info = manifest.analysis
    demand, kpis, diagnostics = info["demand"], info["kpis"], info["solver_diagnostics"]
    _diagnostics(diagnostics, info["solver_config"])
    _row_counts(demand)
    generation = info["od_generation"]
    require(
        info["demand_is_synthetic"] is True
        and type(info["od_seed"]) is int
        and type(generation["rows"]) is int
        and generation["rows"] == len(od)
        and generation["mode"] == "weighted_total"
        and same_rate(generation["target_veh_per_hour"], manifest.total_demand_vph),
        "Baseline synthetic demand settings are invalid",
    )
    requested = math.fsum(q for _, _, q in od)
    require(
        manifest.n_pairs == demand["requested_rows"] == demand["served_rows"] == len(od)
        and demand["unserved_rows"] == 0
        and demand["unserved_demand_vph"] == 0
        and demand["unserved"] == []
        and same_rate(requested, manifest.total_demand_vph)
        and same_rate(requested, demand["requested_demand_vph"])
        and same_rate(requested, demand["served_demand_vph"])
        and info["od_id"] == manifest.inputs.od_id,
        "Baseline OD identity or baseline demand accounting mismatch",
    )

    baseline = tables[BASELINE_KPI]
    require(len(baseline) == 1, "Baseline KPI table requires one row")
    row = baseline.iloc[0]
    for name in (
        "requested_demand_vph",
        "served_demand_vph",
        "unserved_demand_vph",
        "tstt",
        "delay",
        "avg_travel_time_min",
        "avg_delay_min",
        "average_population",
    ):
        expected = kpis[name]
        require(
            bool(pd.isna(row[name])) if expected is None else row[name] == expected,
            f"Baseline KPI {name} differs from the manifest",
        )
    require(
        row["nodes"] == len(graph.graph)
        and row["edges"] == graph.graph.number_of_edges()
        and row["od_pairs"] == len(od)
        and row["solver_status"] == diagnostics["status"]
        and row["relative_gap"] == diagnostics["relative_gap"]
        and (row["msa_iters"], row["bpr_alpha"], row["bpr_beta"])
        == (manifest.msa_iters, manifest.bpr_alpha, manifest.bpr_beta)
        and (row["place_query"], row["network_type"])
        == (manifest.place_query, manifest.network_type)
        and same_rate(row["total_demand_vph"], requested)
        and same_rate(row["requested_demand_vph"], requested)
        and same_rate(row["served_demand_vph"], requested)
        and row["unserved_demand_vph"] == 0,
        "Baseline KPIs are incompatible with the selected graph, OD or solver",
    )
    _numeric_contract(row)

    links = tables[EDGE_RESULTS].set_index(["u", "v", "key"])
    require(
        links.index.is_unique and set(links.index) == set(graph.graph.edges(keys=True)),
        "Baseline link result keys differ from the graph",
    )
    require(
        not links["closed"].any() and (links["flow"] >= 0).all(),
        "Baseline has invalid directed link flows",
    )
    require(
        same_rate(float(links["tstt"].sum()), row["tstt"])
        and same_rate(float(links["delay"].sum()), row["delay"]),
        "Baseline link measures disagree with the aggregate KPIs",
    )
    bottlenecks = tables[BOTTLENECKS].set_index(["u", "v", "key"])
    require(
        bottlenecks.index.is_unique
        and set(bottlenecks.index) <= set(links.index)
        and links.loc[bottlenecks.index, list(bottlenecks.columns)].equals(bottlenecks),
        "Bottleneck inventory does not match the baseline link results",
    )


def validate_cases(
    manifest: RunManifest,
    tables: dict[str, pd.DataFrame],
    parent: RunManifest,
    od: list[ODRow],
    graph: GraphBundle,
) -> None:
    name = {SCENARIOS: CASES, DEMAND: SWEEP, BYPASS: BYPASS_CASES}[manifest.experiment]
    rows = tables[name]
    info = manifest.analysis
    expected_ref = {
        "parent_baseline_id": parent.run_name,
        "parent_graph_id": parent.inputs.graph.graph_id,
        "reference_od_id": parent.inputs.od_id,
        "reference_solver_status": parent.analysis["solver_diagnostics"]["status"],
        "reference_relative_gap": parent.analysis["solver_diagnostics"]["relative_gap"],
        "reference_requested_demand_vph": parent.total_demand_vph,
        "reference_served_demand_vph": parent.analysis["demand"]["served_demand_vph"],
    }
    require(
        manifest.inputs.graph == parent.inputs.graph
        and manifest.inputs.od_id == parent.inputs.od_id
        and manifest.n_pairs == parent.n_pairs
        and manifest.total_demand_vph == parent.total_demand_vph
        and info["solver_config"] == parent.analysis["solver_config"]
        and all(info[key] == value for key, value in expected_ref.items()),
        "Comparison parent, graph, OD or effective solver mismatch",
    )
    require(
        info["cases"] == len(rows)
        and info["status"] == ("empty_configuration" if rows.empty else "completed")
        and info["case_status_counts"] == rows["comparison_status"].value_counts().to_dict(),
        "Comparison batch status or count disagrees with its table",
    )

    for row in rows.to_dict("records"):
        status = row["comparison_status"]
        require(status in COMPARISONS, f"Unknown comparison status {status}")
        require(
            all(row[key] == value for key, value in expected_ref.items())
            and json.loads(row["solver_config_json"]) == info["solver_config"]
            and row["baseline_tstt"] == parent.analysis["kpis"]["tstt"]
            and row["baseline_delay"] == parent.analysis["kpis"]["delay"],
            "Comparison row does not refer to its declared baseline and solver",
        )
        definition = json.loads(row["scenario_definition_json"])
        warnings = json.loads(row["warnings_json"])
        require(
            isinstance(definition, dict)
            and isinstance(warnings, list)
            and all(isinstance(message, str) for message in warnings),
            "Invalid case definition or warnings",
        )

        if status == "failed":
            require(
                bool(row["error"])
                and pd.isna(row["delay_improvement"])
                and pd.isna(row["delta_tstt"]),
                "Failure rows must have a diagnostic and no comparison delta",
            )
            continue
        for field in (
            "iterations",
            "requested_rows",
            "served_rows",
            "unserved_rows",
            "zero_demand_rows",
            "same_node_rows",
        ):
            require(
                not pd.isna(row[field]) and row[field] == int(row[field]),
                f"Invalid case count {field}",
            )
        require(row["requested_rows"] == len(od), "Comparison modified the OD cohort size")
        _row_counts(row)
        _numeric_contract(row)
        _diagnostics(
            {**row, "status": row["solver_status"], "iterations": int(row["iterations"])},
            info["solver_config"],
        )
        require(
            same_rate(row["tstt"] * 3600, row["system_cost_veh_seconds_per_hour"]),
            "Comparison TSTT differs from assignment cost",
        )
        require(
            all(
                isinstance(row[key], str)
                and len(row[key]) == 64
                and all(c in "0123456789abcdef" for c in row[key])
                for key in ("scenario_graph_id", "scenario_od_id")
            ),
            "Missing scenario graph or OD fingerprint",
        )
        unserved = json.loads(row["unserved_od_json"])
        require(
            isinstance(unserved, list)
            and len(unserved) == row["unserved_rows"]
            and same_rate(
                math.fsum(item["demand_vph"] for item in unserved), row["unserved_demand_vph"]
            )
            and len({item["row"] for item in unserved}) == len(unserved)
            and all(
                type(item["row"]) is int
                and 0 <= item["row"] < len(od)
                and [item["origin"], item["destination"]] == list(od[item["row"]][:2])
                and item["reason"] == "unreachable"
                and item["demand_vph"] > 0
                for item in unserved
            ),
            "Unserved rates or row details disagree with the reference OD cohort",
        )
        if manifest.experiment == DEMAND:
            factor = row["factor"]
            require(
                0 <= factor <= 1
                and same_rate(row["reduction_pct"], (1 - factor) * 100)
                and definition["type"] == "UniformDemandReduction"
                and definition["factor"] == factor
                and same_rate(definition["reduction_fraction"], 1 - factor)
                and row["scenario_graph_id"] == parent.inputs.graph.graph_id
                and row["scenario_od_id"]
                == od_fingerprint(scale_od(od, factor), parent.inputs.graph.graph_id)
                and same_rate(row["requested_demand_vph"], factor * parent.total_demand_vph),
                "Demand-reduction case does not match its declared scaled OD",
            )
        else:
            require(
                row["scenario_od_id"] == parent.inputs.od_id
                and same_rate(row["requested_demand_vph"], parent.total_demand_vph),
                "Network scenario changed the reference OD",
            )
        served = row["served_demand_vph"]
        reference_served = expected_ref["reference_served_demand_vph"]
        if row["unserved_rows"]:
            expected_status = "non_comparable_unserved"
        elif not served or not reference_served:
            expected_status = "non_comparable_no_served_demand"
        elif row["solver_status"] != "converged" or row["reference_solver_status"] != "converged":
            expected_status = "non_comparable_solver_status"
        elif not math.isclose(served, reference_served, rel_tol=1e-12, abs_tol=1e-9):
            expected_status = "comparable_with_demand_change"
        else:
            expected_status = "comparable"
        require(
            status == expected_status, "Case status disagrees with demand and convergence evidence"
        )
        if status.startswith("non_comparable"):
            require(
                bool(warnings)
                and all(
                    pd.isna(row[key]) for key in ("delta_tstt", "delta_delay", "delay_improvement")
                ),
                "A non-comparable case requires a warning and null comparison deltas",
            )
        else:
            require(
                row["unserved_rows"] == 0
                and row["solver_status"] == row["reference_solver_status"] == "converged"
                and same_rate(row["delta_tstt"], row["tstt"] - row["baseline_tstt"])
                and same_rate(row["delta_delay"], row["delay"] - row["baseline_delay"]),
                "Comparable case has incomplete demand, solver or KPI evidence",
            )

    if manifest.experiment == SCENARIOS:
        keys = ["scenario_name", "scenario_type", "comparison_status", "error"]
        details = tables[DETAILS].rename(columns={"params_json": "scenario_definition_json"})
        require(
            rows[keys + ["scenario_definition_json"]].equals(
                details[keys + ["scenario_definition_json"]]
            ),
            "Scenario definitions and result rows disagree",
        )
    if manifest.experiment == BYPASS:
        geometry = tables[BYPASS_GEOMETRY]
        successful = rows[rows["comparison_status"] != "failed"].set_index("scenario_id")
        require(
            rows["scenario_id"].is_unique
            and geometry["scenario_id"].is_unique
            and set(geometry["scenario_id"]) == set(successful.index),
            "Bypass geometry and scenario identities disagree",
        )
        for geometry_row in geometry.itertuples(index=False):
            case = successful.loc[geometry_row.scenario_id]
            line = from_wkt(geometry_row.geometry_wkt)
            require(
                geometry_row.u in graph.graph
                and geometry_row.v in graph.graph
                and (geometry_row.u, geometry_row.v) == (case["connector_a"], case["connector_b"])
                and line.geom_type == "LineString"
                and not line.is_empty
                and line.is_valid
                and not line.has_z
                and all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in line.coords),
                "Invalid geometry or node identity in bypass overlay",
            )
