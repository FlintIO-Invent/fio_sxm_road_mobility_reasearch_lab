"""Prepare compatible analytical inputs and the shared publication metadata."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from sxm_mobility.assignment.metrics import AssignmentKPIs, assignment_kpis
from sxm_mobility.assignment.msa import AssignmentResult, SolverConfig
from sxm_mobility.config import settings
from sxm_mobility.demand.contract import ODRow
from sxm_mobility.experiments.artifact_schema import (
    ANALYSIS_SCHEMA,
    SOLVER_VERSION,
    RunInputs,
)
from sxm_mobility.experiments.publication import RunPublication
from sxm_mobility.experiments.repository import (
    ArtifactContractError,
    ArtifactRepository,
    RunRecord,
    describe_graph,
)
from sxm_mobility.network.bundle import GraphBundle


@dataclass(frozen=True)
class BaselineReference:
    record: RunRecord
    bundle: GraphBundle
    solver: SolverConfig
    od: list[ODRow]
    od_id: str
    kpis: AssignmentKPIs
    back_reference: dict

    @property
    def run_path(self) -> Path:
        return self.record.path


def solver_from_settings() -> SolverConfig:
    return SolverConfig(
        settings.msa_iters,
        settings.bpr_alpha,
        settings.bpr_beta,
        None if settings.msa_fixed_iterations else settings.msa_tolerance,
    )


def analysis_metadata(result: AssignmentResult) -> dict:
    return {
        "demand": asdict(result.demand),
        "solver_diagnostics": asdict(result.diagnostics),
        "kpis": assignment_kpis(result),
    }


def publish_manifest(
    publication: RunPublication,
    bundle: GraphBundle,
    solver: SolverConfig,
    *,
    requested_demand_vph: float,
    requested_rows: int,
    analysis: dict,
    reference: BaselineReference | None = None,
) -> RunRecord:
    if reference is None:
        inputs = RunInputs(
            graph=describe_graph(bundle),
            od_id=analysis["od_id"],
        )
    else:
        parent = reference.record
        inputs = RunInputs(
            graph=parent.manifest.inputs.graph,
            od_id=reference.od_id,
            parent_baseline_id=parent.run_id,
            parent_manifest_sha256=parent.manifest_sha256,
        )
    construction = bundle.metadata["construction"]
    return publication.publish(
        place_query=construction["place_query"],
        network_type=construction["network_type"],
        od_mode="synthetic_weighted_total" if reference is None else "from_synthetic_baseline",
        total_demand_vph=requested_demand_vph,
        n_pairs=requested_rows,
        msa_iters=solver.max_iterations,
        bpr_alpha=solver.alpha,
        bpr_beta=solver.beta,
        inputs=inputs,
        analysis={
            **analysis,
            "schema_version": ANALYSIS_SCHEMA,
            "graph_id": bundle.graph_id,
            "solver_version": SOLVER_VERSION,
            "solver_config": asdict(solver),
        },
    )


def load_baseline_reference(
    bundle: GraphBundle | None,
    solver: SolverConfig,
    *,
    repository: ArtifactRepository | None = None,
) -> BaselineReference:
    store = repository if repository is not None else ArtifactRepository(settings.data_dir)
    if settings.baseline_run is None:
        candidates = store.published("baseline")
        if not candidates:
            raise ArtifactContractError(
                "No requested baseline found. Publish a Phase 2B baseline or set SXM_BASELINE_RUN."
            )
        record = candidates[0]
    else:
        try:
            record = store.load(settings.baseline_run)
        except ArtifactContractError as error:
            raise ArtifactContractError(
                f"No requested baseline found or usable: {error}"
            ) from error

    manifest = record.manifest
    metadata = manifest.analysis
    if manifest.experiment != "baseline":
        raise ArtifactContractError("Selected run must be a baseline")
    if bundle is not None and bundle.graph_id != manifest.inputs.graph.graph_id:
        raise ArtifactContractError("Incompatible baseline graph identity or schema mismatch")
    if metadata["solver_version"] != SOLVER_VERSION or metadata["solver_config"] != asdict(solver):
        raise ArtifactContractError(
            "Incompatible baseline solver configuration mismatch; use the baseline's solver settings."
        )
    graph = store.graph_for(record)
    od, od_id = store.demand_for(record, graph)
    return BaselineReference(
        record,
        graph,
        solver,
        od,
        od_id,
        metadata["kpis"],
        {
            "parent_baseline_id": record.run_id,
            "parent_graph_id": graph.graph_id,
            "reference_od_id": od_id,
            "reference_solver_status": metadata["solver_diagnostics"]["status"],
            "reference_relative_gap": metadata["solver_diagnostics"]["relative_gap"],
            "reference_requested_demand_vph": metadata["demand"]["requested_demand_vph"],
            "reference_served_demand_vph": metadata["demand"]["served_demand_vph"],
        },
    )
