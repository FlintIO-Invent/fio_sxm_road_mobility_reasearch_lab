"""Summarize the published ranked segment sample for the two baseline pages."""

from __future__ import annotations

import pandas as pd

from apps.components import EDGE_COLUMNS
from sxm_mobility.helpers import clean_osm_value

CORRIDOR_SHARE = "Share from listed segments (%)"


def ranked_corridors(
    bottlenecks: pd.DataFrame, edges: pd.DataFrame, total_delay: float
) -> tuple[pd.DataFrame, pd.DataFrame]:
    names = [c for c in ["name", "highway"] if c in edges]
    segments = bottlenecks.copy()
    if not edges.empty:
        segments = segments.merge(edges[EDGE_COLUMNS + names], on=EDGE_COLUMNS, how="left")
    labels = pd.Series("Unnamed road", index=segments.index)
    for column in ("highway", "name"):
        if column in segments:
            labels = segments[column].map(clean_osm_value).fillna(labels)
    segments["Corridor"] = labels
    corridors = (
        segments.groupby("Corridor", as_index=False)
        .agg(delay=("delay", "sum"), peak_pressure=("v_c", "max"), segments=("delay", "size"))
        .sort_values(["delay", "Corridor"], ascending=[False, True])
    )
    corridors[CORRIDOR_SHARE] = corridors["delay"] / total_delay * 100 if total_delay > 0 else None
    return segments, corridors


def top_three_share(corridors: pd.DataFrame) -> float | None:
    return (
        float(corridors.head(3)[CORRIDOR_SHARE].sum())
        if not corridors.empty and corridors[CORRIDOR_SHARE].notna().all()
        else None
    )


def ranked_scope(count: int) -> str:
    return (
        f"Grouped from {count} stored ranked segments. Percentages use total modeled network "
        "congestion delay as the denominator. Other segments on the same roads are outside these shares."
    )
