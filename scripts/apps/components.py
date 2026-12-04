"""Prepare validated road geometry and render it with either local Plotly map mode."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from html import escape
from logging import getLogger
from math import cos, isfinite, log2, radians
from typing import Literal

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from shapely import wkt
from shapely.errors import ShapelyError
from shapely.geometry import LineString

from sxm_mobility.helpers import clean_osm_value
from sxm_mobility.network.bundle import CRS

logger = getLogger(__name__)
OSM_ATTRIBUTION = (
    "Road geometry © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL"
)
EDGE_COLUMNS = ["u", "v", "key"]
type Position = tuple[float, float]
type Coordinates = tuple[Position, ...]
type MapMode = Literal["MapLibre", "Local map"]


@dataclass(frozen=True)
class Feature:
    coordinates: Coordinates
    label: str


@dataclass(frozen=True)
class MapGeometry:
    roads: tuple[Feature, ...]
    bottlenecks: tuple[Feature, ...]
    connectors: tuple[Feature, ...]
    issues: tuple[str, ...]
    extent: tuple[float, float, float, float] | None  # west, south, east, north


@lru_cache(maxsize=8192)
def line_coordinates(value: str) -> Coordinates:
    """Cache only parsing of an exact WKT value. Artifact validation precedes this step."""
    geometry = wkt.loads(value)
    if not isinstance(geometry, LineString) or geometry.is_empty or not geometry.is_valid:
        raise ValueError("Expected a valid nonempty LineString")
    return coordinates_in_wgs84(tuple(geometry.coords))


def coordinates_in_wgs84(points: tuple[tuple[float, ...], ...]) -> Coordinates:
    result = []
    for point in points:
        if len(point) != 2:
            raise ValueError("Expected two-dimensional longitude and latitude")
        lon, lat = point
        if not (isfinite(lon) and isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError("Expected finite longitude and latitude in EPSG:4326")
        result.append((lon, lat))
    return tuple(result)


def road_label(row: dict) -> str:
    return clean_osm_value(row.get("name")) or clean_osm_value(row.get("highway")) or "Unnamed road"


def _coordinates(value: object, feature: str, issues: list[str]) -> Coordinates:
    try:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Missing WKT geometry")
        return line_coordinates(value)
    except (ValueError, ShapelyError) as error:
        issues.append(f"{feature}: {error}")
        return ()


def _extent(features: tuple[Feature, ...]) -> tuple[float, float, float, float] | None:
    points = [position for feature in features for position in feature.coordinates]
    if not points:
        return None
    lon, lat = zip(*points, strict=True)
    return min(lon), min(lat), max(lon), max(lat)


def prepare_network(
    edges: pd.DataFrame,
    bottlenecks: pd.DataFrame | None = None,
    connectors: pd.DataFrame | None = None,
    *,
    crs: str = CRS,
    max_edges: int | None = None,
    top_n: int = 50,
) -> MapGeometry:
    if crs != CRS:
        return MapGeometry((), (), (), (f"Unsupported presentation CRS {crs}",), None)
    issues: list[str] = []
    roads: dict[tuple, Feature] = {}
    for row in edges.to_dict("records"):
        identity = tuple(row.get(key) for key in EDGE_COLUMNS)
        coordinates = _coordinates(row.get("geometry_wkt"), f"Road {identity}", issues)
        if coordinates:
            roads[identity] = Feature(coordinates, escape(road_label(row)))

    ranked = []
    if bottlenecks is not None and not bottlenecks.empty:
        for row in bottlenecks.nlargest(top_n, "delay").to_dict("records"):
            identity = tuple(row.get(key) for key in EDGE_COLUMNS)
            road = roads.get(identity)
            if road is None:
                issues.append(f"Bottleneck {identity}: no valid geometry for this directed edge")
                continue
            label = (
                f"{road.label}<br>Congestion delay: {row['delay']:,.1f} veh-h per model hour"
                f"<br>Flow / capacity: {row['v_c']:.2f}"
            )
            ranked.append(Feature(road.coordinates, label))

    concepts = []
    if connectors is not None:
        for row in connectors.to_dict("records"):
            coordinates = _coordinates(
                row.get("geometry_wkt"), f"Connection {row.get('scenario_id')}", issues
            )
            if not coordinates:
                continue
            label = escape(
                str(row.get("name", "Indicative connection")).replace(
                    "Bypass near ", "Connection near "
                )
            )
            if pd.notna(row.get("length")):
                label += f"<br>Schematic straight-line distance: {row['length']:,.0f} m"
            concepts.append(Feature(coordinates, label))
    visible_roads = tuple(list(roads.values())[:max_edges])
    return MapGeometry(
        visible_roads,
        tuple(ranked),
        tuple(concepts),
        tuple(issues),
        _extent(tuple(roads.values()) + tuple(concepts)),
    )


def _trace(
    features: tuple[Feature, ...], name: str, color: str, width: int, mode: MapMode
) -> go.Scattermap | go.Scatter:
    lon: list[float | None] = []
    lat: list[float | None] = []
    labels: list[str | None] = []
    for feature in features:
        x, y = zip(*feature.coordinates, strict=True)
        lon.extend([*x, None])
        lat.extend([*y, None])
        labels.extend([feature.label] * len(x) + [None])
    line: dict[str, str | int] = {"width": width, "color": color}
    if mode == "Local map" and name == "Indicative connection":
        line["dash"] = "dash"
    properties = {
        "mode": "lines",
        "line": line,
        "name": name,
        "text": labels,
        "hovertemplate": "%{text}<extra></extra>",
    }
    if name == "Indicative connection":
        properties.update(mode="lines+markers", marker={"size": 7, "color": color})
    if mode == "MapLibre":
        return go.Scattermap(lon=lon, lat=lat, **properties)
    return go.Scatter(x=lon, y=lat, **properties)


def network_figure(
    geometry: MapGeometry, mode: MapMode = "Local map", height: int = 510
) -> go.Figure:
    layers = (
        (geometry.roads, "Road network", "#626c82", 1),
        (geometry.bottlenecks, "Ranked bottleneck segments", "#b42318", 5),
        (geometry.connectors, "Indicative connection", "#4338ca", 6),
    )
    figure = go.Figure([_trace(*layer, mode) for layer in layers if layer[0]])
    if geometry.extent is None:
        return figure
    west, south, east, north = geometry.extent
    lon, lat = (west + east) / 2, (south + north) / 2
    longitude_scale = max(cos(radians(lat)), 0.01)
    dx, dy = max((east - west) / 2, 0.001), max((north - south) / 2, 0.001)
    if mode == "MapLibre":
        span = max(2 * dx, 2 * dy / longitude_scale)
        zoom = max(0, min(16, log2(360 / span) - 0.8))
        figure.update_layout(map=dict(style="white-bg", center=dict(lat=lat, lon=lon), zoom=zoom))
    else:
        figure.update_xaxes(
            range=[lon - dx * 1.12, lon + dx * 1.12], visible=False, constrain="domain"
        )
        figure.update_yaxes(
            range=[lat - dy * 1.12, lat + dy * 1.12],
            visible=False,
            scaleanchor="x",
            scaleratio=1 / longitude_scale,
            constrain="domain",
        )
        figure.update_layout(dragmode="pan", plot_bgcolor="#f1f4fa")
    figure.update_layout(
        margin=dict(l=8, r=8, t=36, b=16),
        height=height,
        showlegend=True,
        legend=dict(orientation="h", y=0, yanchor="top"),
    )
    return figure


def show_network(
    edges: pd.DataFrame,
    *,
    crs: str,
    context: str,
    bottlenecks: pd.DataFrame | None = None,
    connectors: pd.DataFrame | None = None,
    top_n: int = 50,
) -> None:
    geometry = prepare_network(edges, bottlenecks, connectors, crs=crs, top_n=top_n)
    if geometry.issues:
        for issue in geometry.issues:
            logger.warning("Invalid map feature for %s: %s", context, issue)
        st.warning(
            f"{len(geometry.issues)} map features could not be drawn. "
            "Use the accompanying research table and review the local application log."
        )
    if not geometry.roads:
        st.info("Road geometry is unavailable for the selected baseline.")
        return
    modes: tuple[MapMode, ...] = ("Local map", "MapLibre")
    mode = st.radio("Map mode", modes, horizontal=True, key=f"map-{context}")
    st.caption("Both modes use local road geometry. Choose Local map if MapLibre does not display.")
    st.plotly_chart(network_figure(geometry, mode), width="stretch")
    st.caption(OSM_ATTRIBUTION)


def make_network_figure(
    edges: pd.DataFrame,
    max_edges: int,
    bottlenecks: pd.DataFrame | None = None,
    top_n: int = 50,
    extra_edges: pd.DataFrame | None = None,
    height: int = 560,
) -> go.Figure:
    """Retain the existing figure helper for the Phase 2C profiling harness."""
    return network_figure(
        prepare_network(edges, bottlenecks, extra_edges, max_edges=max_edges, top_n=top_n),
        height=height,
    )
