from __future__ import annotations

import pandas as pd
import streamlit as st
from apps.components import show_network
from apps.corridors import CORRIDOR_SHARE, ranked_corridors, ranked_scope, top_three_share
from apps.executive import (
    apply_executive_style,
    decision_callout,
    executive_header,
    format_analysis_date,
    screening_notice,
)
from apps.research import current_reference, format_rate, reference_caption

from sxm_mobility.experiments.artifact_schema import BOTTLENECKS

st.set_page_config(page_title="Network Performance | SXM Mobility", page_icon="◈", layout="wide")
apply_executive_style()


def pressure_label(value: float) -> str:
    if pd.isna(value):
        return "Unavailable"
    if value >= 2:
        return "Very high"
    if value >= 1.2:
        return "High"
    if value >= 1:
        return "Elevated"
    return "Moderate"


view = current_reference()
if view.baseline is None:
    executive_header(
        eyebrow="Current performance",
        title="The network performance update needs a validated baseline",
        deck="Select a published reference to see corridor and journey findings.",
    )
    st.stop()

baseline = view.baseline
manifest = baseline.manifest
snapshot = manifest.analysis["kpis"]
bottlenecks = view.table(BOTTLENECKS)
edges = view.edges()
segments, corridors = ranked_corridors(bottlenecks, edges, snapshot["delay"])
share = top_three_share(corridors) if not edges.empty else None
avg_trip = snapshot["avg_travel_time_min"]
avg_delay = snapshot["avg_delay_min"]
modeled_demand = snapshot["served_demand_vph"]

executive_header(
    eyebrow=f"Current performance · {format_analysis_date(manifest.created_at)}",
    title="Network performance and ranked bottleneck segments",
    deck=(
        "Use the selected baseline to compare modeled travel time and congestion delay "
        "and locate the highest-ranked segments in the published sample."
    ),
)
reference_caption(view)
screening_notice()

metric_columns = st.columns(4)
metric_columns[0].metric("Served demand (veh/h)", format_rate(modeled_demand))
metric_columns[1].metric(
    "Mean travel time (served)", f"{avg_trip:.1f} min" if pd.notna(avg_trip) else "—"
)
metric_columns[2].metric(
    "Mean congestion delay (served)", f"{avg_delay:.1f} min" if pd.notna(avg_delay) else "—"
)
metric_columns[3].metric("Top 3 from ranked sample", f"{share:.0f}%" if share is not None else "—")

decision_callout(
    title="Use the ranked segments to guide fieldwork.",
    body=(
        "Targeted peak-hour counts, turning-movement surveys, queue observations, and measured travel times can validate "
        "the current findings and provide the evidence needed to develop practical interventions."
    ),
)

st.subheader("Ranked bottlenecks by road")
if not corridors.empty and not edges.empty:
    st.caption(ranked_scope(len(segments)))
    priority = corridors.head(5).copy()
    priority["Relative pressure"] = priority["peak_pressure"].map(pressure_label)
    st.dataframe(
        priority[["Corridor", CORRIDOR_SHARE, "Relative pressure"]],
        hide_index=True,
        width="stretch",
        column_config={CORRIDOR_SHARE: st.column_config.NumberColumn(format="%.1f%%")},
    )
elif bottlenecks.empty:
    st.info(
        "This baseline has no available ranked bottlenecks. The road network can still be viewed."
    )
else:
    st.info("Road labels are unavailable. See the directed segment IDs in the supporting table.")

st.subheader("Network view")
st.caption(
    "Highlights show up to 15 of the ranked directional segments by modeled congestion delay."
)
show_network(
    edges,
    crs=manifest.inputs.graph.crs,
    context="network-performance",
    bottlenecks=bottlenecks,
    top_n=15,
)

with st.expander("Supporting analysis and data notes"):
    st.markdown(
        f"""
        - **Data version:** `{baseline.run_id}`
        - **Study area:** {manifest.place_query}
        - **Total system travel time:** {snapshot["tstt"]:,.1f} vehicle-hours per model hour
        - **Total congestion delay:** {snapshot["delay"]:,.1f} vehicle-hours per model hour

        Relative pressure describes estimated flow divided by indicative capacity.
        """
    )
    if not segments.empty:
        technical_view = segments.nlargest(15, "delay").rename(
            columns={
                "u": "From node",
                "v": "To node",
                "key": "Edge key",
                "flow": "Estimated flow (veh/h)",
                "capacity": "Indicative capacity (veh/h)",
                "v_c": "Flow / capacity",
                "delay": "Delay (veh-h per model hour)",
            }
        )
        st.dataframe(
            technical_view[
                [
                    "Corridor",
                    "From node",
                    "To node",
                    "Edge key",
                    "Estimated flow (veh/h)",
                    "Indicative capacity (veh/h)",
                    "Flow / capacity",
                    "Delay (veh-h per model hour)",
                ]
            ],
            width="stretch",
            hide_index=True,
        )
