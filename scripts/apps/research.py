"""Presentation adapters for the shared filesystem artifact reader."""

from __future__ import annotations

from dataclasses import dataclass
from logging import getLogger

import pandas as pd
import streamlit as st

from sxm_mobility.config import settings
from sxm_mobility.experiments.artifact_schema import BASELINE, BYPASS_CASES, SWEEP, TABLES
from sxm_mobility.experiments.repository import (
    ArtifactContractError,
    ArtifactRepository,
    ArtifactStatus,
    RunRecord,
)

logger = getLogger(__name__)

_SELECTION = "research_baseline"
_VIEW = "research_view"


@dataclass(frozen=True)
class ReferenceView:
    repository: ArtifactRepository
    baseline: RunRecord | None

    def table(self, filename: str, run: RunRecord | None = None) -> pd.DataFrame:
        selected = run if run is not None else self.baseline
        if selected is None:
            return pd.DataFrame(columns=TABLES[filename].names)
        try:
            return self.repository.table(selected, filename)
        except ArtifactContractError as error:
            logger.warning("Result %s for %s: %s", filename, selected.run_id, error)
            st.warning(f"Research table unavailable. {diagnostic_summary(str(error))}")
            return pd.DataFrame(columns=TABLES[filename].names)

    def edges(self) -> pd.DataFrame:
        if self.baseline is None:
            return pd.DataFrame()
        try:
            return self.repository.graph_edges(self.baseline)
        except (ArtifactContractError, OSError, ValueError) as error:
            logger.warning("Graph for %s: %s", self.baseline.run_id, error)
            st.warning("Selected graph unavailable. Check the published graph bundle.")
            return pd.DataFrame()

    def related(self, experiment: str) -> RunRecord | None:
        if self.baseline is None:
            return None
        try:
            entries = self.repository.related(self.baseline, experiment)
        except (ArtifactContractError, OSError, ValueError) as error:
            logger.warning("Comparisons for %s: %s", self.baseline.run_id, error)
            st.warning("Comparisons unavailable. Check the selected baseline publication.")
            return None
        for entry in entries:
            if entry.record is None:
                logger.warning("Comparison %s: %s", entry.run_id, entry.diagnostic)
                st.warning(
                    f"Comparison {entry.run_id} is {entry.status}. "
                    f"{diagnostic_summary(entry.diagnostic)}"
                )
        return next((entry.record for entry in entries if entry.record is not None), None)


def diagnostic_summary(reason: str) -> str:
    text = reason.lower()
    if "checksum" in text or "digest" in text:
        return "Checksum or parent reference changed. Restore or republish the validated run."
    if "schema" in text:
        return "Check the artifact schema version and use a compatible published run."
    return "Check required files and the local application log, then restore or republish the run."


def select_reference() -> None:
    repository = ArtifactRepository(settings.data_dir)
    baseline = None
    try:
        entries = repository.inspect(BASELINE)
        records = {entry.run_id: entry.record for entry in entries if entry.record is not None}
        legacy = sum(entry.status == ArtifactStatus.LEGACY for entry in entries)
        for entry in entries:
            if entry.status not in {ArtifactStatus.PUBLISHED, ArtifactStatus.LEGACY}:
                logger.warning("Baseline %s: %s", entry.run_id, entry.diagnostic)
                st.sidebar.warning(
                    f"{entry.run_id} is {entry.status}. {diagnostic_summary(entry.diagnostic)}"
                )
        if legacy:
            st.sidebar.caption(
                f"Legacy research · {legacy} unsealed historical baselines excluded from validated selection."
            )
        if records:
            options = list(records)
            previous = st.session_state.get(_SELECTION)
            if previous is not None and previous not in records:
                st.sidebar.warning(
                    "The selected baseline is unavailable. Select another validated baseline."
                )
            index = (
                options.index(previous)
                if previous in records
                else (0 if previous is None else None)
            )

            def label(run_id):
                manifest = records[run_id].manifest
                return f"{manifest.total_demand_vph:,.0f} veh/h · seed {manifest.analysis['od_seed']} · {run_id[-6:]}"

            choice = st.sidebar.selectbox(
                "Research baseline",
                options,
                index=index,
                format_func=label,
                placeholder="Select a validated baseline",
            )
            if choice is not None:
                st.session_state[_SELECTION] = choice
                baseline = records[choice]
            if baseline is not None:
                st.sidebar.caption("Validated publication · synthetic demand")
        else:
            st.sidebar.info("No validated baseline is available in this data root.")
    except (ArtifactContractError, OSError, ValueError) as error:
        logger.warning("Research artifact directory unavailable: %s", error)
        st.sidebar.error("Research files are unavailable. Check the local data directory.")
    try:
        unpublished = repository.unpublished()
        if unpublished:
            failed = sum(entry.status == ArtifactStatus.FAILED for entry in unpublished)
            for entry in unpublished:
                logger.info(
                    "Unpublished run %s (%s): %s", entry.run_id, entry.status, entry.diagnostic
                )
            st.sidebar.caption(
                f"Unpublished research · {failed} failed, {len(unpublished) - failed} incomplete. "
                "Review the local run journal."
            )
    except (ArtifactContractError, OSError, ValueError) as error:
        logger.warning("Publication journals unavailable: %s", error)
    st.session_state[_VIEW] = ReferenceView(repository, baseline)


def current_reference() -> ReferenceView:
    if _VIEW not in st.session_state:
        select_reference()
    return st.session_state[_VIEW]


def format_rate(value: float) -> str:
    return "<0.01" if 0 < value < 0.01 else f"{value:,.2f}".rstrip("0").rstrip(".")


def reference_caption(view: ReferenceView) -> None:
    if view.baseline is None:
        return
    manifest = view.baseline.manifest
    demand = manifest.analysis["demand"]
    diagnostics = manifest.analysis["solver_diagnostics"]
    st.caption(
        f"Baseline `{view.baseline.run_id}` · Synthetic demand · "
        f"{format_rate(demand['requested_demand_vph'])} requested / "
        f"{format_rate(demand['served_demand_vph'])} served / "
        f"{format_rate(demand['unserved_demand_vph'])} unserved veh/h · "
        f"{diagnostics['status'].replace('_', ' ')} · Gap {diagnostics['relative_gap']:.2%}"
    )
    if demand["unserved_demand_vph"] > 0:
        st.warning("Some requested trips were unserved. Reported average times use served demand.")
    if diagnostics["status"] == "no_served_demand":
        st.info("No demand was served. Average travel time and delay are unavailable.")
    elif not diagnostics["converged"]:
        st.warning("Solver convergence was not established. Treat these results as diagnostic.")
    source = manifest.inputs.graph.source
    with st.expander("Reference data identities"):
        st.write(f"Graph `{manifest.inputs.graph.graph_id}` · {manifest.inputs.graph.crs}")
        st.write(f"OD `{manifest.inputs.od_id}` · synthetic · seed {manifest.analysis['od_seed']}")
        st.write(f"OSM source snapshot {source.get('osm_base_timestamp', 'date unavailable')}")


def comparison_caption(record: RunRecord, results: pd.DataFrame) -> None:
    st.caption(
        f"Comparison `{record.run_id}` · Parent `{record.manifest.inputs.parent_baseline_id}`"
    )
    if results.empty:
        st.info("The matched experiment contains no cases.")
        return
    unserved = results["unserved_demand_vph"].fillna(0).gt(0)
    if unserved.any():
        st.warning(
            "Some cases leave trips unserved. Lower delay is not evidence of a benefit for those cases."
        )
    if results["solver_status"].isin(["iteration_limit", "fixed_iterations"]).any():
        st.warning(
            "Solver convergence was not established for some cases. Review the comparison status."
        )
    withheld = ~results["comparison_status"].isin(["comparable", "comparable_with_demand_change"])
    if withheld.any():
        st.info("Benefits are withheld for failed and non-comparable cases.")
    fields = [
        "comparison_status",
        "solver_status",
        "requested_demand_vph",
        "served_demand_vph",
        "unserved_demand_vph",
        "relative_gap",
        "warnings_json",
        "error",
    ]
    labels = [name for name in ("reduction_pct", "scenario_name", "scenario_id") if name in results]
    table = results[labels + fields].copy()
    table["comparison_status"] = table["comparison_status"].str.replace("_", " ")
    table["solver_status"] = table["solver_status"].str.replace("_", " ")
    table = table.rename(
        columns={
            "reduction_pct": "Demand reduction (%)",
            "scenario_name": "Scenario",
            "scenario_id": "Case ID",
            "comparison_status": "Comparison status",
            "solver_status": "Solver status",
            "requested_demand_vph": "Requested (veh/h)",
            "served_demand_vph": "Served (veh/h)",
            "unserved_demand_vph": "Unserved (veh/h)",
            "relative_gap": "Relative gap (fraction)",
            "warnings_json": "Interpretation notes",
            "error": "Problem",
        }
    )
    with st.expander("Comparison status and demand accounting"):
        st.dataframe(table, hide_index=True, width="stretch")


def eligible_demand(rows: pd.DataFrame) -> pd.DataFrame:
    return rows.loc[
        rows["comparison_status"].isin(["comparable", "comparable_with_demand_change"])
        & rows["avg_delay_min"].notna()
    ].copy()


def eligible_bypass(rows: pd.DataFrame) -> pd.DataFrame:
    return rows.loc[
        rows["comparison_status"].eq("comparable") & rows["improve_delay_pct"].notna()
    ].copy()


def matching_demand(view: ReferenceView) -> tuple[RunRecord | None, pd.DataFrame]:
    run = view.related("demand_reduction")
    return run, view.table(SWEEP, run) if run is not None else pd.DataFrame()


def matching_bypass(view: ReferenceView) -> tuple[RunRecord | None, pd.DataFrame]:
    run = view.related("bottleneck_bypass")
    return run, view.table(BYPASS_CASES, run) if run is not None else pd.DataFrame()


def delay_change_label(reduction: float | None, digits: int = 1) -> str:
    """Describe a signed percent reduction without treating a worsening as a benefit."""
    if reduction is None or pd.isna(reduction):
        return "Unavailable"
    magnitude = f"{abs(reduction):.{digits}f}"
    if not float(magnitude):
        return "No change at shown precision"
    return f"{magnitude}% {'lower' if reduction > 0 else 'higher'}"
