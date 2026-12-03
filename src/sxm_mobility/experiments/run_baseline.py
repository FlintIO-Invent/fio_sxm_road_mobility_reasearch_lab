from __future__ import annotations

import pandas as pd
from loguru import logger

from sxm_mobility.assignment.metrics import edge_metrics, top_bottlenecks
from sxm_mobility.assignment.msa import solve_assignment
from sxm_mobility.config import settings
from sxm_mobility.demand.contract import write_bound_od
from sxm_mobility.demand.od_generation import generate_od_weighted_total
from sxm_mobility.experiments.artifact_schema import write_table
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.reference import (
    analysis_metadata,
    publish_manifest,
    solver_from_settings,
)
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.experiments.run_manager import (
    baseline_bottlenecks_path,
    baseline_kpi_path,
    od_path,
)

BOTTLENECK_COLUMNS = ["u", "v", "key", "flow", "capacity", "v_c", "delay"]


def _run(publication: RunPublication) -> None:
    bundle = publication.capture_graph()
    config = solver_from_settings()
    if settings.od_mode != "weighted_total":
        raise ValueError("The reference baseline supports only synthetic weighted_total OD")
    od = generate_od_weighted_total(
        bundle.graph, settings.od_n_pairs, settings.od_total_demand_vph, settings.od_seed
    )
    result = solve_assignment(bundle.graph.copy(), od, config)
    metadata = analysis_metadata(result)
    bottlenecks = top_bottlenecks(result.graph, n=settings.baseline_top_n_bottlenecks)
    run = publication.work
    identity = write_bound_od(od_path(run), bundle.graph, bundle.graph_id, od)
    construction = bundle.metadata["construction"]
    kpi = metadata["kpis"]
    kpi_frame = pd.DataFrame(
        [
            {
                "place_query": construction["place_query"],
                "network_type": construction["network_type"],
                "total_demand_vph": result.demand.requested_demand_vph,
                "od_pairs": result.demand.requested_rows,
                "nodes": bundle.graph.number_of_nodes(),
                "edges": bundle.graph.number_of_edges(),
                "msa_iters": config.max_iterations,
                "bpr_alpha": config.alpha,
                "bpr_beta": config.beta,
                **kpi,
                "solver_status": result.diagnostics.status,
                "relative_gap": result.diagnostics.relative_gap,
            }
        ]
    )
    write_table(baseline_kpi_path(run), kpi_frame)
    write_table(
        baseline_bottlenecks_path(run), pd.DataFrame(bottlenecks, columns=BOTTLENECK_COLUMNS)
    )
    write_table(run / "edge_results.parquet", pd.DataFrame(edge_metrics(result.graph)))
    record = publish_manifest(
        publication,
        bundle,
        config,
        requested_demand_vph=result.demand.requested_demand_vph,
        requested_rows=result.demand.requested_rows,
        analysis={
            **metadata,
            "od_id": identity,
            "demand_is_synthetic": True,
            "od_seed": settings.od_seed,
            "experiment_parameters": {"bottleneck_limit": settings.baseline_top_n_bottlenecks},
            "od_generation": {
                "mode": "weighted_total",
                "rows": settings.od_n_pairs,
                "target_veh_per_hour": settings.od_total_demand_vph,
            },
        },
    )
    logger.info(
        "Baseline {} graph {} status {} gap {:.6g}",
        record.run_id,
        bundle.graph_id,
        result.diagnostics.status,
        result.diagnostics.relative_gap,
    )


def main() -> None:
    repository = ArtifactRepository(settings.data_dir)
    with RunPublication(repository, "baseline", project_root=settings.project_root) as publication:
        _run(publication)


if __name__ == "__main__":
    main()
