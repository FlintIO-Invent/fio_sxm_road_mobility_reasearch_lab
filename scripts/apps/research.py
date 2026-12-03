"""Presentation adapters for the shared filesystem artifact reader."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from sxm_mobility.config import settings
from sxm_mobility.experiments.artifact_schema import BASELINE, BYPASS_CASES, SWEEP
from sxm_mobility.experiments.repository import (
    ArtifactContractError,
    ArtifactRepository,
    ArtifactStatus,
    RunRecord,
)

_SELECTION = "research_baseline"
_VIEW = "research_view"


@dataclass(frozen=True)
class ReferenceView:
    repository: ArtifactRepository
    baseline: RunRecord | None

    def table(self, filename: str, run: RunRecord | None = None) -> pd.DataFrame:
        selected = run if run is not None else self.baseline
        if selected is None:
            return pd.DataFrame()
        try:
            return self.repository.table(selected, filename)
        except ArtifactContractError as error:
            st.error(f"Research artifact unavailable. {error}")
            st.stop()

    def edges(self) -> pd.DataFrame:
        if self.baseline is None:
            return pd.DataFrame()
        try:
            return self.repository.graph_edges(self.baseline)
        except (ArtifactContractError, OSError, ValueError) as error:
            st.error(f"Selected graph is unavailable. {error}")
            st.stop()

    def related(self, experiment: str) -> RunRecord | None:
        if self.baseline is None:
            return None
        try:
            entries = self.repository.related(self.baseline, experiment)
        except (ArtifactContractError, OSError, ValueError) as error:
            st.error(f"Cannot load comparisons for the selected baseline. {error}")
            return None
        for entry in entries:
            if entry.record is None:
                st.warning(f"Comparison {entry.run_id} is {entry.status}. {entry.diagnostic}")
        return next((entry.record for entry in entries if entry.record is not None), None)


def select_reference() -> None:
    repository = ArtifactRepository(settings.data_dir)
    baseline = None
    try:
        entries = repository.inspect(BASELINE)
        records = {entry.run_id: entry.record for entry in entries if entry.record is not None}
        legacy = sum(entry.status == ArtifactStatus.LEGACY for entry in entries)
        for entry in entries:
            if entry.status not in {ArtifactStatus.PUBLISHED, ArtifactStatus.LEGACY}:
                st.sidebar.warning(f"{entry.run_id} is {entry.status}. {entry.diagnostic}")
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
        st.sidebar.error(f"Research artifact directory unavailable. {error}")
    st.session_state[_VIEW] = ReferenceView(repository, baseline)


def current_reference() -> ReferenceView:
    if _VIEW not in st.session_state:
        select_reference()
    return st.session_state[_VIEW]


def reference_caption(view: ReferenceView) -> None:
    if view.baseline is None:
        return
    manifest = view.baseline.manifest
    demand = manifest.analysis["demand"]
    diagnostics = manifest.analysis["solver_diagnostics"]
    st.caption(
        f"Baseline `{view.baseline.run_id}` · Synthetic demand · "
        f"{demand['requested_demand_vph']:,.0f} requested / {demand['served_demand_vph']:,.0f} served / "
        f"{demand['unserved_demand_vph']:,.0f} unserved veh/h · "
        f"{diagnostics['status'].replace('_', ' ')} · Gap {diagnostics['relative_gap']:.2%}"
    )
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
    with st.expander("Comparison status and demand accounting"):
        st.dataframe(
            results[
                [
                    "comparison_status",
                    "solver_status",
                    "requested_demand_vph",
                    "served_demand_vph",
                    "unserved_demand_vph",
                    "relative_gap",
                    "warnings_json",
                    "error",
                ]
            ],
            hide_index=True,
        )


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
