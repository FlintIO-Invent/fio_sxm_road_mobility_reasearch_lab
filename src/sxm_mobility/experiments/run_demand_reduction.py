from __future__ import annotations

from functools import partial

from loguru import logger

from sxm_mobility.assignment.bpr import finite_value
from sxm_mobility.config import settings
from sxm_mobility.demand.od_generation import scale_od
from sxm_mobility.experiments.artifact_schema import write_table
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.reference import (
    BaselineReference,
    load_baseline_reference,
    publish_manifest,
    solver_from_settings,
)
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.experiments.run_manager import solution_experiment_path
from sxm_mobility.scenarios.runner import PreparedCase, compare_case, comparison_frame


def demand_cases(
    reductions: tuple[float, ...], extra_remaining: float
) -> list[tuple[float, float]]:
    """Return (reduction fraction, remaining fraction) relative to the same baseline."""
    extra = finite_value(extra_remaining, "SXM_OD_FACTOR")
    if extra > 1:
        raise ValueError("SXM_OD_FACTOR must be in [0, 1]")
    cases = {}
    for reduction in reductions:
        value = finite_value(reduction, "demand reduction fraction")
        if value > 1:
            raise ValueError("Demand reduction fractions must be in [0, 1]")
        cases[1.0 - value] = value
    if extra != 1:
        cases.setdefault(extra, 1.0 - extra)
    return sorted((reduction, factor) for factor, reduction in cases.items())


def _prepare(reference: BaselineReference, factor: float) -> PreparedCase:
    return reference.bundle.graph, scale_od(reference.od, factor), None


def _run(publication: RunPublication) -> None:
    reference = load_baseline_reference(
        None, solver_from_settings(), repository=publication.repository
    )
    bundle = reference.bundle
    rows = []
    sweep = demand_cases(settings.demand_reductions, settings.od_factor)
    for reduction, factor in sweep:
        definition = {
            "type": "UniformDemandReduction",
            "reduction_fraction": reduction,
            "factor": factor,
        }
        row = compare_case(
            reference, definition, partial(_prepare, reference, factor), modifies_demand=True
        )
        average = row.get("avg_delay_min")
        baseline_average = reference.kpis["avg_delay_min"]
        delta_avg = (
            average - baseline_average
            if row.get("delta_delay") is not None
            and average is not None
            and baseline_average is not None
            else None
        )
        rows.append(
            {
                "reduction_pct": round(reduction * 100, 12),
                "factor": factor,
                "total_demand_vph": row.get("requested_demand_vph"),
                "tstt_veh_hours": row.get("tstt"),
                "delay_veh_hours": row.get("delay"),
                "delta_delay_veh_hours": row.get("delta_delay"),
                "delta_avg_delay_min": delta_avg,
                **row,
            }
        )
    run = publication.work
    results = comparison_frame(
        rows,
        [
            "reduction_pct",
            "factor",
            "total_demand_vph",
            "tstt_veh_hours",
            "delay_veh_hours",
            "delta_delay_veh_hours",
            "delta_avg_delay_min",
        ],
    )
    write_table(solution_experiment_path(run), results)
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
                "reduction_fractions": [reduction for reduction, _ in sweep],
                "additional_remaining_factor": settings.od_factor,
            },
            "case_status_counts": results["comparison_status"].value_counts().to_dict(),
        },
    )
    logger.info("Saved {} demand cases to {}", len(rows), record.path)


def main() -> None:
    repository = ArtifactRepository(settings.data_dir)
    with RunPublication(
        repository, "demand_reduction", project_root=settings.project_root
    ) as publication:
        _run(publication)


if __name__ == "__main__":
    main()
