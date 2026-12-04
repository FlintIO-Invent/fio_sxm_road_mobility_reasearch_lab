from __future__ import annotations

import pandas as pd
import streamlit as st
from apps.corridors import ranked_corridors, ranked_scope, top_three_share
from apps.executive import (
    apply_executive_style,
    decision_callout,
    deduplicate_connectors,
    executive_header,
    make_corridor_chart,
    option_card,
    screening_notice,
)
from apps.research import (
    current_reference,
    delay_change_label,
    eligible_bypass,
    eligible_demand,
    format_rate,
    matching_bypass,
    matching_demand,
    reference_caption,
)

from sxm_mobility.experiments.artifact_schema import BOTTLENECKS

st.set_page_config(page_title="SXM Mobility Strategy Brief", page_icon="◈", layout="wide")
apply_executive_style()


view = current_reference()
if view.baseline is None:
    executive_header(
        eyebrow="Sint Maarten mobility strategy",
        title="The executive summary is awaiting a validated baseline",
        deck="Publish a baseline or select an available reference in the sidebar.",
    )
    st.stop()

kpi = view.baseline.manifest.analysis["kpis"]
baseline_bottlenecks = view.table(BOTTLENECKS)
edges = view.edges()
modeled_demand = kpi["served_demand_vph"]
avg_trip = kpi["avg_travel_time_min"]
avg_delay = kpi["avg_delay_min"]
_, corridors = ranked_corridors(baseline_bottlenecks, edges, kpi["delay"])
share = top_three_share(corridors) if not edges.empty else None
top_corridor_names = corridors.head(3)["Corridor"].tolist() if not edges.empty else []

demand_run, demand_results = matching_demand(view)
demand_improvement = None
demand_case_delay = None
demand_level = None
if demand_run is not None:
    available = eligible_demand(demand_results)
    if not available.empty and pd.notna(avg_delay) and avg_delay > 0:
        chosen = available.loc[(available["reduction_pct"] - 20).abs().idxmin()]
        demand_level = float(chosen["reduction_pct"])
        demand_case_delay = float(chosen["avg_delay_min"])
        demand_improvement = (avg_delay - demand_case_delay) / avg_delay * 100

connector_run, connector_results = matching_bypass(view)
if connector_run is not None:
    connector_results = eligible_bypass(connector_results)
unique_connectors = deduplicate_connectors(connector_results)
best_connector = unique_connectors.iloc[0] if not unique_connectors.empty else None
connector_improvement = (
    float(best_connector["improve_delay_pct"]) if best_connector is not None else None
)
connector_area = (
    str(
        best_connector.get(
            "source_labels",
            str(best_connector.get("connector_name", "leading pressure corridor")).replace(
                "Bypass near ", ""
            ),
        )
    )
    if best_connector is not None
    else "the leading pressure corridor"
)

executive_header(
    eyebrow="Sint Maarten mobility strategy · Executive summary",
    title="How Sint Maarten moves, where pressure builds, and where action can have the greatest impact",
    deck=(
        f"The selected synthetic baseline served {format_rate(modeled_demand)} vehicles per modeled hour."
        + (
            f" Average travel time was {avg_trip:.1f} minutes, including {avg_delay:.1f} minutes of delay."
            if pd.notna(avg_trip) and pd.notna(avg_delay)
            else " No average is available without served demand."
        )
    ),
)
reference_caption(view)

screening_notice(
    "Decision-use note — These analyses are designed to guide planning decisions by identifying the areas and strategies that warrant further investigation. They are not intended to represent a final investment ranking."
)

metric_columns = st.columns(4)
metric_columns[0].metric("Served demand (veh/h)", format_rate(modeled_demand))
metric_columns[1].metric(
    "Mean travel time (served)", f"{avg_trip:.1f} min" if pd.notna(avg_trip) else "—"
)
metric_columns[2].metric(
    "Mean congestion delay (served)", f"{avg_delay:.1f} min" if pd.notna(avg_delay) else "—"
)
metric_columns[3].metric(
    "Top 3 from ranked sample",
    f"{share:.0f}%" if share is not None else "—",
)

if top_corridor_names:
    corridor_phrase = ", ".join(top_corridor_names)
else:
    corridor_phrase = "the leading pressure corridors"

decision_callout(
    title="Confirm the priority corridors and develop a balanced response.",
    body=(
        f"Focus data collection and junction reviews on {corridor_phrase}. Review matched strategy results alongside their assumptions."
    ),
)

st.subheader("Strategic response at a glance")
left, right = st.columns(2, gap="large")
with left:
    if demand_improvement is not None and demand_case_delay is not None:
        option_card(
            label="Operational strategy · Peak-hour demand",
            title=f"{demand_level:g}% lower demand · Mean delay {delay_change_label(demand_improvement)}",
            body=(
                f"The matched case estimates {demand_case_delay:.1f} minutes of delay per served vehicle."
            ),
        )
    else:
        option_card(
            label="Operational strategy · Peak-hour demand",
            title="Comparison results pending",
            body="No comparable demand result is available for the selected baseline.",
        )
    st.page_link(
        "pages/experiments/1_run_demand_reduction.py",
        label="Review peak-hour demand strategy",
        icon=":material/arrow_forward:",
    )

with right:
    if connector_improvement is not None:
        option_card(
            label="Infrastructure strategy · Network improvement",
            title=f"Leading concept · Total congestion delay {delay_change_label(connector_improvement)}",
            body=(
                f"The leading matched concept is near {connector_area}. "
                "It warrants professional feasibility review before any route or alignment is considered."
            ),
            accent="violet",
        )
    else:
        option_card(
            label="Infrastructure strategy · Network improvement",
            title="Concept comparison pending",
            body="No comparable network improvement result is available for the selected baseline.",
            accent="violet",
        )
    st.page_link(
        "pages/experiments/2_run_bottleneck_bypass.py",
        label="Review network improvements",
        icon=":material/arrow_forward:",
    )

if share is not None:
    st.subheader("Where network pressure is concentrated")
    st.caption(ranked_scope(len(baseline_bottlenecks)))
    st.plotly_chart(make_corridor_chart(corridors.head(5)), width="stretch")

st.subheader("Recommended next steps")
next_columns = st.columns(3, gap="medium")
with next_columns[0]:
    option_card(
        label="01 · Confirm",
        title="Strengthen the evidence base",
        body="Validate the model findings with counts, turning-movement observations, and measured travel times along the highest-priority corridors.",
    )
with next_columns[1]:
    option_card(
        label="02 · Develop",
        title="Turn findings into viable options",
        body="Use the demand scenarios as planning bounds and develop the strongest network concepts into comparable options, incorporating engineering, safety, land, cost, and delivery considerations.",
    )
with next_columns[2]:
    option_card(
        label="03 · Decide",
        title="Build an investment-ready shortlist",
        body="Combine the modelling results with local evidence and feasibility findings to identify the options best suited for detailed assessment, approval, and potential delivery.",
        accent="violet",
    )
