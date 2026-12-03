from __future__ import annotations

from dataclasses import asdict
from functools import partial

import networkx as nx
import pandas as pd
from loguru import logger

from sxm_mobility.config import settings
from sxm_mobility.experiments.artifact_schema import BOTTLENECKS, write_table
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.reference import (
    BaselineReference,
    load_baseline_reference,
    publish_manifest,
    solver_from_settings,
)
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.experiments.run_manager import (
    bottleneck_bypass_edge_experiment_path,
    bottleneck_bypass_experiment_path,
)
from sxm_mobility.scenarios.catalog import (
    ConnectorSpec,
    apply_connector,
    propose_connector_near_edge,
)
from sxm_mobility.scenarios.runner import compare_case, comparison_frame, encode_json


def _build_node_lookup(nodes: pd.DataFrame) -> dict[str, tuple[float, float]]:
    required = {"osmid", "x", "y"}
    missing = required - set(nodes.columns)
    if missing:
        raise KeyError(f"nodes.parquet missing columns: {sorted(missing)}")

    out: dict[str, tuple[float, float]] = {}
    for r in nodes.itertuples(index=False):
        out[str(r.osmid)] = (float(r.x), float(r.y))
    return out


def _edge_label(edges_df: pd.DataFrame, u: int, v: int, key: int) -> str:
    if edges_df.empty:
        return f"Edge {u}->{v}"

    hit = edges_df.loc[(edges_df["u"] == u) & (edges_df["v"] == v) & (edges_df["key"] == key)]
    if hit.empty:
        return f"Edge {u}->{v}"

    r = hit.iloc[0]
    name = r.get("name", None)
    highway = r.get("highway", None)

    def _to_str(x) -> str | None:
        if x is None or (isinstance(x, float) and pd.isna(x)):
            return None
        if isinstance(x, list):
            return ", ".join(map(str, x))
        return str(x)

    name_s = _to_str(name)
    highway_s = _to_str(highway)

    if name_s and name_s.lower() != "nan":
        return name_s
    if highway_s and highway_s.lower() != "nan":
        return highway_s
    return f"Edge {u}->{v}"


def _connector_edges_row(
    node_lookup: dict[str, tuple[float, float]],
    a: int,
    b: int,
    *,
    scenario_id: str,
    base_u: int,
    base_v: int,
    connector_name: str,
    baseline_edge_name: str,
    length_m: float,
    speed_kph: float,
    lanes: float,
    capacity: float,
    t0: float,
    status: str,
    connector_key: int,
    improve_delay_veh_hours: float | None,
    improve_delay_pct: float | None,
) -> dict:
    lon1, lat1 = node_lookup[str(a)]
    lon2, lat2 = node_lookup[str(b)]
    wkt = f"LINESTRING ({lon1} {lat1}, {lon2} {lat2})"

    return {
        "scenario_id": scenario_id,
        "baseline_bottleneck_u": base_u,
        "baseline_bottleneck_v": base_v,
        "u": a,
        "v": b,
        "key": connector_key,
        "name": connector_name,  # <-- used on map hover
        "connector_name": connector_name,  # <-- used in table/choices
        "baseline_edge_name": baseline_edge_name,
        "highway": "proposed_connector",
        "geometry_wkt": wkt,
        "length": float(length_m),
        "lanes": float(lanes),
        "maxspeed": float(speed_kph),
        "capacity": float(capacity),
        "t0": float(t0),
        "time": float(t0),
        "status": status,
        "improve_delay_veh_hours": improve_delay_veh_hours,
        "improve_delay_pct": None if improve_delay_pct is None else float(improve_delay_pct),
    }


BYPASS_FIELDS = [
    "scenario_id",
    "status",
    "baseline_edge_name",
    "baseline_bottleneck_u",
    "baseline_bottleneck_v",
    "connector_a",
    "connector_b",
    "connector_name",
    "connector_length_m",
    "connector_speed_kph",
    "connector_lanes",
    "baseline_tstt_veh_hours",
    "baseline_delay_veh_hours",
    "scenario_tstt_veh_hours",
    "scenario_delay_veh_hours",
    "delta_tstt_veh_hours",
    "delta_delay_veh_hours",
    "improve_delay_veh_hours",
    "improve_delay_pct",
]
GEOMETRY_FIELDS = [
    "scenario_id",
    "baseline_bottleneck_u",
    "baseline_bottleneck_v",
    "u",
    "v",
    "key",
    "name",
    "connector_name",
    "baseline_edge_name",
    "highway",
    "geometry_wkt",
    "length",
    "lanes",
    "maxspeed",
    "capacity",
    "t0",
    "time",
    "status",
    "improve_delay_veh_hours",
    "improve_delay_pct",
]


def _prepare(reference: BaselineReference, spec: ConnectorSpec):
    graph = reference.bundle.graph.copy()
    apply_connector(graph, spec)
    return graph, reference.od, None


def _run(publication: RunPublication) -> None:
    reference = load_baseline_reference(
        None, solver_from_settings(), repository=publication.repository
    )
    bundle = reference.bundle
    if settings.max_to_test < 0:
        raise ValueError("SXM_MAX_TO_TEST must be nonnegative")
    nodes = publication.repository.graph_nodes(reference.record)
    edges = publication.repository.graph_edges(reference.record)
    lookup = _build_node_lookup(nodes)
    bottlenecks = publication.repository.table(reference.record, BOTTLENECKS)

    k_hops, max_straight_m = 6, 1200.0
    rows = []
    geometry = []
    for index, bottleneck in enumerate(
        bottlenecks.head(settings.max_to_test).itertuples(index=False), 1
    ):
        u, v, key = map(int, (bottleneck.u, bottleneck.v, bottleneck.key))
        name = _edge_label(edges, u, v, key)
        case_id = f"bb_{index:04d}_u{u}_v{v}"
        connector_name = f"Bypass near {name}"
        definition = {
            "type": "BottleneckBypass",
            "bottleneck": [u, v, key],
            "k_hops": k_hops,
            "max_straight_m": max_straight_m,
        }
        row = {
            "scenario_id": case_id,
            "baseline_edge_name": name,
            "baseline_bottleneck_u": u,
            "baseline_bottleneck_v": v,
            "connector_name": connector_name,
            "baseline_tstt_veh_hours": reference.kpis["tstt"],
            "baseline_delay_veh_hours": reference.kpis["delay"],
        }
        try:
            spec = propose_connector_near_edge(
                bundle.graph, nodes, u, v, k_hops=k_hops, max_straight_m=max_straight_m
            )
        except (ValueError, TypeError, KeyError, ArithmeticError, nx.NetworkXException) as error:
            rows.append(
                {
                    **row,
                    **reference.back_reference,
                    "status": "Failed",
                    "comparison_status": "failed",
                    "error": str(error),
                    "warnings_json": "[]",
                    "scenario_definition_json": encode_json(definition),
                    "solver_config_json": encode_json(asdict(reference.solver)),
                }
            )
            continue

        result = compare_case(
            reference, {**definition, "connector": asdict(spec)}, partial(_prepare, reference, spec)
        )
        improvement = result.get("delay_improvement")
        status = "Failed" if result["comparison_status"] == "failed" else "Non-comparable"
        if improvement is not None:
            status = (
                "Improves delay"
                if improvement > 0
                else ("Worsens delay" if improvement < 0 else "No delay change")
            )
        rows.append(
            {
                **row,
                **result,
                "status": status,
                "connector_a": spec.a,
                "connector_b": spec.b,
                "connector_length_m": spec.length_m,
                "connector_speed_kph": spec.speed_kph,
                "connector_lanes": spec.lanes,
                "scenario_tstt_veh_hours": result.get("tstt"),
                "scenario_delay_veh_hours": result.get("delay"),
                "delta_tstt_veh_hours": result.get("delta_tstt"),
                "delta_delay_veh_hours": result.get("delta_delay"),
                "improve_delay_veh_hours": improvement,
                "improve_delay_pct": result.get("delay_improvement_pct"),
            }
        )
        if result["comparison_status"] != "failed":
            geometry.append(
                _connector_edges_row(
                    lookup,
                    spec.a,
                    spec.b,
                    scenario_id=case_id,
                    base_u=u,
                    base_v=v,
                    connector_name=connector_name,
                    baseline_edge_name=name,
                    length_m=spec.length_m,
                    speed_kph=spec.speed_kph,
                    lanes=spec.lanes,
                    capacity=900.0 * spec.lanes,
                    t0=spec.length_m * 3.6 / spec.speed_kph,
                    status=status,
                    connector_key=bundle.graph.new_edge_key(spec.a, spec.b),
                    improve_delay_veh_hours=improvement,
                    improve_delay_pct=result.get("delay_improvement_pct"),
                )
            )

    run = publication.work
    results = comparison_frame(rows, BYPASS_FIELDS)
    write_table(bottleneck_bypass_experiment_path(run), results)
    write_table(
        bottleneck_bypass_edge_experiment_path(run), pd.DataFrame(geometry, columns=GEOMETRY_FIELDS)
    )
    record = publish_manifest(
        publication,
        bundle,
        reference.solver,
        requested_demand_vph=reference.kpis["requested_demand_vph"],
        requested_rows=len(reference.od),
        reference=reference,
        analysis={
            **reference.back_reference,
            "status": "completed" if rows else "empty_configuration",
            "cases": len(rows),
            "experiment_parameters": {
                "max_to_test": settings.max_to_test,
                "k_hops": k_hops,
                "max_straight_m": max_straight_m,
            },
            "case_status_counts": results["comparison_status"].value_counts().to_dict(),
        },
    )
    logger.info("Saved {} bypass cases to {}", len(rows), record.path)


def main() -> None:
    repository = ArtifactRepository(settings.data_dir)
    with RunPublication(
        repository, "bottleneck_bypass", project_root=settings.project_root
    ) as publication:
        _run(publication)


if __name__ == "__main__":
    main()
