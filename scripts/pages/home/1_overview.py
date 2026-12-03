from __future__ import annotations

import pandas as pd
import streamlit as st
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
    eligible_bypass,
    eligible_demand,
    matching_bypass,
    matching_demand,
    reference_caption,
)

from sxm_mobility.experiments.artifact_schema import BASELINE_KPI, BOTTLENECKS
from sxm_mobility.helpers import clean_osm_value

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

kpi = view.table(BASELINE_KPI).iloc[0]
baseline_bottlenecks = view.table(BOTTLENECKS)
edges = view.edges()
modeled_demand = float(kpi["served_demand_vph"])
avg_trip = kpi["avg_travel_time_min"]
avg_delay = kpi["avg_delay_min"]
island_delay = float(kpi["delay"])
corridors = pd.DataFrame()
if not baseline_bottlenecks.empty and not edges.empty:
    join_keys = ["u", "v", "key"]
    for column in join_keys:
        baseline_bottlenecks[column] = pd.to_numeric(
            baseline_bottlenecks[column], errors="coerce"
        ).astype("Int64")
        edges[column] = pd.to_numeric(edges[column], errors="coerce").astype("Int64")

    corridor_segments = baseline_bottlenecks.merge(edges, on=join_keys, how="left")
    corridor_segments["Corridor"] = corridor_segments.get("name", pd.Series(dtype=object)).map(
        clean_osm_value
    )
    corridor_segments["Corridor"] = corridor_segments["Corridor"].fillna(
        corridor_segments.get("highway", pd.Series(dtype=object)).map(clean_osm_value)
    )
    corridor_segments["Corridor"] = corridor_segments["Corridor"].fillna("Unnamed corridor")
    corridors = (
        corridor_segments.groupby("Corridor", as_index=False)
        .agg(delay=("delay", "sum"), peak_pressure=("v_c", "max"))
        .sort_values("delay", ascending=False)
    )
    denominator = island_delay if island_delay > 0 else float(corridors["delay"].sum())
    corridors["Share of island delay"] = (
        corridors["delay"] / denominator * 100 if denominator else 0.0
    )

top_three_share = (
    float(corridors.head(3)["Share of island delay"].sum()) if not corridors.empty else 0
)
top_corridor_names = corridors.head(3)["Corridor"].tolist()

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
    float(best_connector.get("improve_delay_pct", 0)) if best_connector is not None else None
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
        f"The selected synthetic baseline served {modeled_demand:,.0f} trips per modeled hour."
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
metric_columns[0].metric("Chosen trip estimate", f"{modeled_demand:,.0f}")
metric_columns[1].metric(
    "Chosen journey estimate", f"{avg_trip:.1f} min" if pd.notna(avg_trip) else "—"
)
metric_columns[2].metric(
    "Chosen delay estimate", f"{avg_delay:.1f} min" if pd.notna(avg_delay) else "—"
)
metric_columns[3].metric(
    "Top-3 estimate",
    f"{top_three_share:.0f}%" if top_three_share else "—",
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
            title=f"{demand_level:g}% fewer trips · {demand_improvement:+.0f}% estimated delay reduction",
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
            title=f"Leading concept · {connector_improvement:+.0f}% estimated delay reduction",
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

if not corridors.empty:
    st.subheader("Where network pressure is concentrated")
    st.caption(
        "A relatively small number of corridors account for a substantial share of the estimated network-wide delay, helping identify where further investigation and targeted intervention may have the greatest value."
    )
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
