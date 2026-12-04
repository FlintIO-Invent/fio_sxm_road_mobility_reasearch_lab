from __future__ import annotations

import streamlit as st
from apps.executive import (
    apply_executive_style,
    decision_callout,
    executive_header,
    format_analysis_date,
    make_demand_curve,
    option_card,
    screening_notice,
)
from apps.research import (
    comparison_caption,
    current_reference,
    delay_change_label,
    eligible_demand,
    matching_demand,
    reference_caption,
)

st.set_page_config(page_title="Peak-Hour Demand | SXM Mobility", page_icon="◈", layout="wide")
apply_executive_style()

view = current_reference()
run, all_cases = matching_demand(view)
if run is None or view.baseline is None:
    executive_header(
        eyebrow="Strategic option · Peak-hour demand",
        title="No matched demand assessment is available",
        deck="Publish a demand experiment for the selected validated baseline.",
    )
    reference_caption(view)
    st.stop()

results = eligible_demand(all_cases)
baseline_delay = view.baseline.manifest.analysis["kpis"]["avg_delay_min"]
if results.empty or baseline_delay is None:
    executive_header(
        eyebrow="Strategic option · Peak-hour demand",
        title="No comparable average delay is available",
        deck="Review the matched case outcomes and their demand and solver diagnostics.",
    )
    reference_caption(view)
    comparison_caption(run, all_cases)
    st.info("The matched experiment has no comparable demand cases with a defined average delay.")
    st.stop()

manifest = run.manifest.model_dump(mode="json")
focus = results.loc[(results["reduction_pct"] - 20).abs().idxmin()]
reduction = float(focus["reduction_pct"])
focus_delay = float(focus["avg_delay_min"])
executive_header(
    eyebrow=f"Strategic option · Peak-hour demand · {format_analysis_date(manifest['created_at'])}",
    title="How modeled delay responds to reduced peak-hour demand",
    deck=(
        f"For the {reduction:g}% matched case, average delay is {focus_delay:.1f} minutes per served vehicle "
        f"against {baseline_delay:.1f} minutes in the selected baseline."
    ),
)
reference_caption(view)
comparison_caption(run, all_cases)
screening_notice()

metric_columns = st.columns(4)
metric_columns[0].metric("Baseline mean delay (served)", f"{baseline_delay:.1f} min")
for column, case in zip(
    metric_columns[1:],
    results.sort_values("reduction_pct").head(3).itertuples(index=False),
    strict=False,
):
    delta = (case.avg_delay_min / baseline_delay - 1) * 100 if baseline_delay else None
    column.metric(
        f"{case.reduction_pct:g}% lower demand",
        f"{case.avg_delay_min:.1f} min",
        f"Delay {delay_change_label(-delta)}" if delta is not None else None,
        delta_color="inverse",
    )

decision_callout(
    title="Interpret each scenario alongside its trip population.",
    body="Use observed travel and participation data to assess which demand levels could be achieved.",
)

st.subheader("How estimated delay changes as peak-hour demand falls")
st.caption(
    "The curve compares mean congestion delay per served vehicle. Each demand level represents a different trip population."
)
st.plotly_chart(make_demand_curve(results, baseline_delay), width="stretch")

st.subheader("Potential demand-management measures")
st.caption(
    "These measures are illustrative options for further assessment. Their individual impacts have not been modelled in this analysis."
)
policy_columns = st.columns(3, gap="medium")
with policy_columns[0]:
    option_card(
        label="FOR FURTHER ASSESSMENT",
        title="Targeted shared transport",
        body="Use observed origin, destination, and time-of-day patterns to identify where shared transport services could reduce peak-hour vehicle demand most effectively.",
    )
with policy_columns[1]:
    option_card(
        label="FOR FURTHER ASSESSMENT",
        title="Flexible and staggered schedules",
        body="Work with major employers and schools to test whether selected journeys can be shifted outside the busiest travel periods",
    )
with policy_columns[2]:
    option_card(
        label="FOR FURTHER ASSESSMENT",
        title="Higher-occupancy travel incentives",
        body="Explore corridor-specific measures that encourage more people per vehicle, supported by monitoring of participation, vehicle occupancy, and peak-hour traffic levels.",
        accent="violet",
    )

st.caption("")
with st.expander("Supporting analysis and data notes"):
    st.markdown(
        f"""
        - **Data version:** `{run.run_id}`
        - **Analysis date:** {format_analysis_date(manifest.get("created_at"))}
        - **Assessment basis:** Same road network and calculation assumptions at each demand level.

        The comparison isolates travel demand. It does not determine how a programme would achieve the change
        or whether a given target is socially, operationally, or financially feasible.
        """
    )

    evidence = results.copy()
    evidence["Mean delay vs baseline"] = evidence["avg_delay_min"].map(
        lambda value: delay_change_label((baseline_delay - value) / baseline_delay * 100)
        if baseline_delay > 0
        else "Unavailable"
    )
    evidence = evidence.rename(
        columns={
            "reduction_pct": "Demand reduction",
            "avg_travel_time_min": "Mean travel time (min per served vehicle)",
            "avg_delay_min": "Mean congestion delay (min per served vehicle)",
            "served_demand_vph": "Served (veh/h)",
        }
    )
    evidence["Demand reduction"] = evidence["Demand reduction"].map(lambda value: f"{value:g}%")
    st.dataframe(
        evidence[
            [
                "Demand reduction",
                "Served (veh/h)",
                "Mean travel time (min per served vehicle)",
                "Mean congestion delay (min per served vehicle)",
                "Mean delay vs baseline",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
