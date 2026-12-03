from __future__ import annotations

import json
import math
from collections.abc import Callable
from dataclasses import asdict
from typing import Literal

import networkx as nx
import pandas as pd
from loguru import logger

from sxm_mobility.assignment.metrics import assignment_kpis
from sxm_mobility.assignment.msa import SolverConfig, solve_assignment
from sxm_mobility.demand.contract import ODRow, od_fingerprint, validate_od
from sxm_mobility.experiments.reference import BaselineReference
from sxm_mobility.network.bundle import json_fingerprint
from sxm_mobility.scenarios.catalog import Scenario

type PreparedCase = tuple[nx.MultiDiGraph, list[ODRow], dict[str, object] | None]
type ComparisonStatus = Literal[
    "failed",
    "non_comparable_unserved",
    "non_comparable_no_served_demand",
    "non_comparable_solver_status",
    "comparable_with_demand_change",
    "comparable",
]

COMPARISON_COLUMNS = [
    "parent_baseline_id",
    "parent_graph_id",
    "reference_od_id",
    "reference_solver_status",
    "reference_relative_gap",
    "reference_requested_demand_vph",
    "reference_served_demand_vph",
    "scenario_graph_id",
    "scenario_od_id",
    "solver_config_json",
    "scenario_definition_json",
    "comparison_status",
    "warnings_json",
    "error",
    "solver_status",
    "converged",
    "relative_gap",
    "iterations",
    "system_cost_veh_seconds_per_hour",
    "shortest_path_cost_veh_seconds_per_hour",
    "max_node_residual_vph",
    "balance_tolerance_vph",
    "requested_rows",
    "served_rows",
    "unserved_rows",
    "zero_demand_rows",
    "same_node_rows",
    "requested_demand_vph",
    "served_demand_vph",
    "unserved_demand_vph",
    "unserved_od_json",
    "tstt",
    "delay",
    "avg_travel_time_min",
    "avg_delay_min",
    "average_population",
    "baseline_tstt",
    "baseline_delay",
    "served_cohort_delta_tstt",
    "served_cohort_delta_delay",
    "delta_tstt",
    "delta_delay",
    "delay_improvement",
    "delay_improvement_pct",
]


def comparison_frame(rows: list[dict], specific_columns: list[str]) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=[*specific_columns, *COMPARISON_COLUMNS])
    for field in (
        "iterations",
        "requested_rows",
        "served_rows",
        "unserved_rows",
        "zero_demand_rows",
        "same_node_rows",
    ):
        frame[field] = frame[field].astype("Int64")
    for field in (
        "relative_gap",
        "max_node_residual_vph",
        "balance_tolerance_vph",
        "requested_demand_vph",
        "served_demand_vph",
        "unserved_demand_vph",
        "tstt",
        "delay",
        "avg_travel_time_min",
        "avg_delay_min",
        "delta_tstt",
        "delta_delay",
        "system_cost_veh_seconds_per_hour",
        "shortest_path_cost_veh_seconds_per_hour",
    ):
        frame[field] = frame[field].astype("Float64")
    frame["converged"] = frame["converged"].astype("boolean")
    return frame


def encode_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def _graph_id(reference: BaselineReference, graph: nx.MultiDiGraph) -> str:
    def links(g):
        return sorted(
            (u, v, key, d.get("length"), d["t0"], d["capacity"], d.get("closed", False))
            for u, v, key, d in g.edges(keys=True, data=True)
        )

    modified = links(graph)
    if modified == links(reference.bundle.graph):
        return reference.bundle.graph_id
    return json_fingerprint(
        {
            "parent_graph_id": reference.bundle.graph_id,
            "nodes": sorted(graph),
            "model_links": modified,
        }
    )


def compare_case(
    reference: BaselineReference,
    definition: object,
    prepare: Callable[[], PreparedCase],
    *,
    modifies_demand: bool = False,
) -> dict:
    """Evaluate one case, preserving diagnostics even when it cannot be compared."""
    row = {
        **reference.back_reference,
        "solver_config_json": encode_json(asdict(reference.solver)),
        "baseline_tstt": reference.kpis["tstt"],
        "baseline_delay": reference.kpis["delay"],
    }
    try:
        row["scenario_definition_json"] = encode_json(definition)
        graph, od, effective_definition = prepare()
        if effective_definition is not None:
            row["scenario_definition_json"] = encode_json(effective_definition)
        if set(graph) != set(reference.bundle.graph):
            raise ValueError("Scenarios must retain the reference node identities")
        od = validate_od(od, reference.bundle.graph, canonical_ids=True)
        row["scenario_od_id"] = od_fingerprint(od, reference.bundle.graph_id)
        if not modifies_demand and row["scenario_od_id"] != reference.od_id:
            raise ValueError("Network scenario OD differs from the baseline")
        result = solve_assignment(graph.copy(), od, reference.solver, allow_unserved=True)
        row["scenario_graph_id"] = _graph_id(reference, graph)
        if modifies_demand and row["scenario_graph_id"] != reference.bundle.graph_id:
            raise ValueError("Demand scenario modified the reference graph")
    except (ArithmeticError, KeyError, TypeError, ValueError, nx.NetworkXException) as error:
        logger.warning("Scenario failed: {}", error)
        row.setdefault(
            "scenario_definition_json", encode_json({"invalid_definition": repr(definition)})
        )
        return {**row, "comparison_status": "failed", "error": str(error), "warnings_json": "[]"}

    demand = asdict(result.demand)
    solved = asdict(result.diagnostics)
    kpis = assignment_kpis(result)
    reference_status = reference.back_reference["reference_solver_status"]
    warnings = []
    if reference_status != "converged" or not result.diagnostics.converged:
        warnings.append(
            f"Convergence not established for both runs ({reference_status}, {solved['status']})."
        )
    if result.demand.unserved_rows:
        warnings.append(
            "Scenario lost mobility. Lower congestion is not an unqualified improvement."
        )
    demand_changed = not math.isclose(
        reference.kpis["served_demand_vph"],
        result.demand.served_demand_vph,
        rel_tol=1e-12,
        abs_tol=1e-9,
    )
    if demand_changed:
        warnings.append("Served demand differs. System totals reflect a different trip population.")

    if result.demand.unserved_rows:
        status: ComparisonStatus = "non_comparable_unserved"
    elif result.demand.served_demand_vph == 0 or reference.kpis["served_demand_vph"] == 0:
        status = "non_comparable_no_served_demand"
    elif reference_status != "converged" or not result.diagnostics.converged:
        status = "non_comparable_solver_status"
    else:
        status = "comparable_with_demand_change" if demand_changed else "comparable"

    delta_tstt = kpis["tstt"] - reference.kpis["tstt"]
    delta_delay = kpis["delay"] - reference.kpis["delay"]
    comparable = status in {"comparable", "comparable_with_demand_change"}
    baseline_delay = reference.kpis["delay"]
    return {
        **row,
        **kpis,
        **{key: value for key, value in demand.items() if key != "unserved"},
        "unserved_od_json": encode_json(demand["unserved"]),
        "solver_status": solved["status"],
        "converged": solved["converged"],
        "relative_gap": solved["relative_gap"],
        "iterations": solved["iterations"],
        "system_cost_veh_seconds_per_hour": solved["system_cost_veh_seconds_per_hour"],
        "shortest_path_cost_veh_seconds_per_hour": solved[
            "shortest_path_cost_veh_seconds_per_hour"
        ],
        "max_node_residual_vph": solved["max_node_residual_vph"],
        "balance_tolerance_vph": solved["balance_tolerance_vph"],
        "comparison_status": status,
        "warnings_json": encode_json(warnings),
        "served_cohort_delta_tstt": delta_tstt,
        "served_cohort_delta_delay": delta_delay,
        "delta_tstt": delta_tstt if comparable else None,
        "delta_delay": delta_delay if comparable else None,
        "delay_improvement": -delta_delay if status == "comparable" else None,
        "delay_improvement_pct": (
            -100 * delta_delay / baseline_delay
            if status == "comparable" and baseline_delay
            else None
        ),
    }


def run_scenario(
    base_graph: nx.MultiDiGraph,
    od: list[ODRow],
    scenario: Scenario,
    iters: int,
    alpha: float,
    beta: float,
) -> dict:
    """Run a standalone fixed-iteration scenario on an in-memory graph."""
    result = solve_assignment(
        scenario.apply(base_graph), od, SolverConfig(iters, alpha, beta, None), allow_unserved=True
    )
    return {
        "scenario": asdict(scenario),
        "scores": assignment_kpis(result),
        "demand": asdict(result.demand),
        "solver_diagnostics": asdict(result.diagnostics),
    }
