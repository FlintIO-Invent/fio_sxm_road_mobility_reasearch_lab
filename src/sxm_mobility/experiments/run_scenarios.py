from __future__ import annotations

import json
from dataclasses import asdict
from functools import partial

from loguru import logger

from sxm_mobility.config import settings
from sxm_mobility.demand.contract import write_bound_od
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
    od_path,
    scenario_details_path,
    scenarios_path,
)
from sxm_mobility.scenarios.catalog import AddConnector, Closure, IncreaseCapacity
from sxm_mobility.scenarios.runner import PreparedCase, compare_case, comparison_frame

SCENARIO_TYPES = {
    "IncreaseCapacity": IncreaseCapacity,
    "Closure": Closure,
    "AddConnector": AddConnector,
}


def scenario_definitions(
    reference: BaselineReference, repository: ArtifactRepository
) -> list[object]:
    if not settings.scenarios_enabled:
        return []
    if settings.scenarios_json is not None:
        definitions = json.loads(settings.scenarios_json)
        if not isinstance(definitions, list):
            raise ValueError("SXM_SCENARIOS_JSON must contain a JSON array")
        return definitions
    if settings.scenarios_cap_top_k < 0:
        raise ValueError("SXM_SCENARIOS_CAP_TOP_K must be nonnegative")
    bottlenecks = repository.table(reference.record, BOTTLENECKS)
    edges = bottlenecks[["u", "v", "key"]].to_dict("records")
    results = [
        {
            "type": "IncreaseCapacity",
            "name": f"Capacity increase at ranked edge {i}",
            "pct": settings.scenarios_cap_pct,
            **keys,
        }
        for i, keys in enumerate(edges[: settings.scenarios_cap_top_k], start=1)
    ]
    if settings.scenarios_do_closure and edges:
        results.append({"type": "Closure", "name": "Closure at highest ranked edge", **edges[0]})
    return list(results)


def _prepare(reference: BaselineReference, definition: object, label: str) -> PreparedCase:
    if not isinstance(definition, dict) or not isinstance(definition.get("type"), str):
        raise ValueError("A scenario definition must be an object with a string type")
    kind = definition["type"]
    if kind not in SCENARIO_TYPES:
        raise ValueError(f"Unknown scenario type: {kind}")
    fields = {key: value for key, value in definition.items() if key != "type"}
    fields.setdefault("name", label)
    fields.setdefault("description", "")
    if not isinstance(fields["name"], str) or not isinstance(fields["description"], str):
        raise ValueError("Scenario name and description must be strings")
    scenario = SCENARIO_TYPES[kind](**fields)
    return scenario.apply(reference.bundle.graph), reference.od, {"type": kind, **asdict(scenario)}


def _run(publication: RunPublication) -> None:
    reference = load_baseline_reference(
        None, solver_from_settings(), repository=publication.repository
    )
    bundle = reference.bundle
    rows = []
    for index, definition in enumerate(scenario_definitions(reference, publication.repository), 1):
        label = f"Scenario {index}"
        name = definition.get("name", label) if isinstance(definition, dict) else label
        kind = definition.get("type", "invalid") if isinstance(definition, dict) else "invalid"
        row = compare_case(reference, definition, partial(_prepare, reference, definition, label))
        rows.append(
            {
                "scenario_name": name if isinstance(name, str) else label,
                "scenario_type": kind if isinstance(kind, str) else "invalid",
                **row,
            }
        )

    run = publication.work
    results = comparison_frame(rows, ["scenario_name", "scenario_type"])
    write_table(scenarios_path(run), results)
    details = results[
        ["scenario_name", "scenario_type", "scenario_definition_json", "comparison_status", "error"]
    ].rename(columns={"scenario_definition_json": "params_json"})
    write_table(scenario_details_path(run), details)
    write_bound_od(od_path(run), bundle.graph, bundle.graph_id, reference.od)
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
                "enabled": settings.scenarios_enabled,
                "selection": (
                    "explicit" if settings.scenarios_json is not None else "ranked_bottlenecks"
                ),
                **(
                    {
                        "capacity_top_k": settings.scenarios_cap_top_k,
                        "capacity_fraction": settings.scenarios_cap_pct,
                        "close_top_edge": settings.scenarios_do_closure,
                    }
                    if settings.scenarios_enabled and settings.scenarios_json is None
                    else {}
                ),
            },
            "case_status_counts": results["comparison_status"].value_counts().to_dict(),
        },
    )
    logger.info("Saved {} matched network cases to {}", len(rows), record.path)


def main() -> None:
    repository = ArtifactRepository(settings.data_dir)
    with RunPublication(repository, "scenarios", project_root=settings.project_root) as publication:
        _run(publication)


if __name__ == "__main__":
    main()
