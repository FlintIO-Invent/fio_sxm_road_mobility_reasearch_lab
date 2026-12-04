from __future__ import annotations

import streamlit as st
from apps.components import show_network
from apps.executive import (
    apply_executive_style,
    decision_callout,
    deduplicate_connectors,
    executive_header,
    format_analysis_date,
    screening_notice,
)
from apps.research import (
    comparison_caption,
    current_reference,
    delay_change_label,
    eligible_bypass,
    matching_bypass,
    reference_caption,
)

from sxm_mobility.experiments.artifact_schema import BYPASS_GEOMETRY

st.set_page_config(page_title="Network Improvements | SXM Mobility", page_icon="◈", layout="wide")
apply_executive_style()

view = current_reference()
run, all_cases = matching_bypass(view)
if run is None or view.baseline is None:
    executive_header(
        eyebrow="Strategic option · Network improvements",
        title="No matched network improvement assessment is available",
        deck="Publish a bypass experiment for the selected validated baseline.",
    )
    reference_caption(view)
    st.stop()

results = deduplicate_connectors(eligible_bypass(all_cases)).reset_index(drop=True)
results["Concept"] = [f"Concept {index + 1}" for index in range(len(results))]
result_labels: dict[str, str] = {}
deck = "Explore schematic connections evaluated against the selected baseline."
if not results.empty:
    results["Nearby road labels"] = results["source_labels"].replace({"": "Unnamed road"})
    results["Total congestion delay vs baseline"] = results["improve_delay_pct"].map(
        delay_change_label
    )
    result_labels = dict(zip(results["scenario_id"], results["Concept"], strict=True))
    best = results.iloc[0]
    deck = (
        f"The leading comparable case is a schematic connection of {best['connector_length_m']:.0f} metres "
        f"near {best['Nearby road labels']}. Its modeled total congestion delay is "
        f"{delay_change_label(best['improve_delay_pct']).lower()} relative to the selected baseline."
    )

executive_header(
    eyebrow=f"Strategic option · Network improvements · {format_analysis_date(run.manifest.created_at)}",
    title="Modeled delay changes for matched network concepts",
    deck=deck,
)
reference_caption(view)
comparison_caption(run, all_cases)
screening_notice(
    "Straight-line concepts represent modeled endpoints. Alignment, cost, safety and constructability require separate engineering review."
)

if not results.empty:
    metric_columns = st.columns(4)
    metric_columns[0].metric("Comparable concepts shown", f"{len(results)}")
    metric_columns[1].metric(
        "Leading total delay change", delay_change_label(best["improve_delay_pct"])
    )
    metric_columns[2].metric("Straight-line distance", f"{best['connector_length_m']:.0f} m")
    metric_columns[3].metric("Next review stage", "Feasibility")

    decision_callout(
        title="Review indicative concepts for feasibility.",
        body="Assess alignment, ownership, junction safety, environmental constraints, constructability and indicative cost.",
    )
    st.subheader("Comparable connectivity concepts")
    shortlist = results.head(5).rename(
        columns={
            "connector_length_m": "Straight-line distance (m)",
            "delta_tstt_veh_hours": "Change in total travel time (veh-h per model hour)",
        }
    )
    st.dataframe(
        shortlist[
            [
                "Concept",
                "Nearby road labels",
                "Total congestion delay vs baseline",
                "Change in total travel time (veh-h per model hour)",
                "Straight-line distance (m)",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
else:
    st.info(
        "This matched assessment has no comparable connector results with a defined delay percentage."
    )

st.subheader("Explore the concepts on the network")
st.caption("The highlighting shows an illustrative straight line between modeled endpoints.")
connector_edges = view.table(BYPASS_GEOMETRY, run)
selected_edge = None
if not connector_edges.empty:
    candidates = set(connector_edges["scenario_id"])
    choices = {}
    for row in all_cases.itertuples(index=False):
        if row.scenario_id in candidates:
            label = result_labels.get(row.scenario_id, row.scenario_id)
            choices[row.scenario_id] = f"{label} · {row.comparison_status.replace('_', ' ')}"
    selected_id = st.selectbox(
        "Connection to display",
        list(choices),
        format_func=choices.__getitem__,
        key=f"connector-{run.run_id}",
    )
    if selected_id is not None:
        selected_edge = connector_edges.loc[connector_edges["scenario_id"] == selected_id]
        st.caption(f"Map shows case `{selected_id}`.")
else:
    st.info(
        "No connector geometry is available. The road network and comparison results remain available."
    )

show_network(
    view.edges(),
    crs=view.baseline.manifest.inputs.graph.crs,
    context="network-improvements",
    connectors=selected_edge,
)

with st.expander("Supporting analysis and data notes"):
    st.markdown(
        f"""
        - **Data version:** `{run.run_id}`
        - **Original matched cases:** {len(all_cases)}
        - **Distinct comparable concepts shown:** {len(results)}

        The shortlist retains the highest reported comparable result when cases share the same
        endpoint pair. Speed and lane count are calculation assumptions.
        """
    )
    if selected_edge is not None and not selected_edge.empty:
        technical = selected_edge.rename(
            columns={
                "scenario_id": "Case ID",
                "u": "From node",
                "v": "To node",
                "length": "Straight-line distance (m)",
                "maxspeed": "Assumed speed (km/h)",
                "lanes": "Assumed lanes",
            }
        )
        st.dataframe(
            technical[
                [
                    "Case ID",
                    "From node",
                    "To node",
                    "Straight-line distance (m)",
                    "Assumed speed (km/h)",
                    "Assumed lanes",
                ]
            ],
            width="stretch",
            hide_index=True,
        )
