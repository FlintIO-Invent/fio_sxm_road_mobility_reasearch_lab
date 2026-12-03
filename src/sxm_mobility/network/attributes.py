from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from statistics import median

import networkx as nx
import pandas as pd

CAPACITY_PER_LANE = {
    "motorway": 1800,
    "trunk": 1700,
    "primary": 1400,
    "secondary": 1100,
    "tertiary": 900,
    "residential": 600,
    "service": 400,
}
_SPEED = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(mph|km/h|kmh|kph)?", re.IGNORECASE)


def tag_values(value: object) -> list[str]:
    """Flatten OSM lists and compound tags into a stable order."""
    if isinstance(value, (set, list, tuple)):
        return sorted({part for item in value for part in tag_values(item)})
    if value is None:
        return []
    return sorted({part.strip() for part in re.split(r"[;|]", str(value)) if part.strip()})


def parse_speed_kph(value: object) -> float | None:
    """Convert recognized numeric limits to km/h, taking the lowest valid tag."""
    speeds = []
    for part in tag_values(value):
        match = _SPEED.fullmatch(part)
        if match:
            value_kph = float(match[1]) * (1.609344 if (match[2] or "").lower() == "mph" else 1)
            if math.isfinite(value_kph) and value_kph > 0:
                speeds.append(value_kph)
    return min(speeds, default=None)


def parse_lanes(value: object) -> float:
    lanes = []
    for part in tag_values(value):
        try:
            count = float(part)
        except ValueError:
            continue
        if count.is_integer() and count > 0:
            lanes.append(count)
    return min(lanes, default=1.0)


def positive_number(value: object, label: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be finite and positive, got {value!r}")
    try:
        number = float(str(value))
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"{label} must be finite and positive, got {value!r}") from error
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{label} must be finite and positive, got {value!r}")
    return number


def add_freeflow_time_and_capacity(
    G: nx.MultiDiGraph,
    default_speed_kph: float = 40.0,
    default_capacity_vph_per_lane: float = 900.0,
) -> nx.MultiDiGraph:
    """Derive deterministic costs and capacity proxies from raw OSM attributes."""
    fallback_speed = positive_number(default_speed_kph, "default speed")
    fallback_capacity = positive_number(default_capacity_vph_per_lane, "default capacity")
    speeds_by_class = defaultdict(list)
    tagged_speeds = {}
    classes = {}
    for u, v, key, attrs in G.edges(keys=True, data=True):
        edge = (u, v, key)
        road_types = [part.lower() for part in tag_values(attrs.get("highway"))]
        road_type = min(
            road_types or ["unclassified"],
            key=lambda hw: (CAPACITY_PER_LANE.get(hw, fallback_capacity), hw),
        )
        classes[edge] = road_type
        tagged_speed = parse_speed_kph(attrs.get("maxspeed"))
        if tagged_speed is not None:
            tagged_speeds[edge] = tagged_speed
            speeds_by_class[road_type].append(tagged_speed)

    class_speeds = {road_type: median(values) for road_type, values in speeds_by_class.items()}
    for u, v, key, attrs in G.edges(keys=True, data=True):
        edge = (u, v, key)
        length = positive_number(attrs.get("length"), f"edge {edge} length")
        road_type = classes[edge]
        lanes = parse_lanes(attrs.get("lanes"))
        speed = tagged_speeds.get(edge, class_speeds.get(road_type, fallback_speed))
        time = positive_number(length * 3.6 / speed, f"edge {edge} free-flow time")
        capacity = positive_number(
            CAPACITY_PER_LANE.get(road_type, fallback_capacity) * lanes, f"edge {edge} capacity"
        )
        attrs.update(
            length=length,
            speed_kph=speed,
            speed_source="tag"
            if edge in tagged_speeds
            else ("class_median" if road_type in class_speeds else "default"),
            highway_modeled=road_type,
            lanes_modeled=lanes,
            travel_time=time,
            t0=time,
            capacity=capacity,
        )
        attrs.setdefault("flow", 0.0)
        attrs.setdefault("time", time)
    return G


def _clean_name(x) -> str | None:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None
    s = str(x).strip()
    if not s or s.lower() in {"nan", "none"}:
        return None
    return s


def infer_node_road_label(edges: pd.DataFrame, node_id: int) -> str:
    """Pick the most common named road touching this node (fallback to highway class)."""
    # edges should contain: u, v, name, highway
    m = (edges["u"] == node_id) | (edges["v"] == node_id)
    local = edges.loc[m]

    # Prefer actual road names
    names = [
        name
        for x in local.get("name", pd.Series(dtype=object))
        if (name := _clean_name(x)) is not None
    ]
    if names:
        return Counter(names).most_common(1)[0][0]

    # Fallback: use highway class
    hw = [
        name
        for x in local.get("highway", pd.Series(dtype=object))
        if (name := _clean_name(x)) is not None
    ]
    if hw:
        return Counter(hw).most_common(1)[0][0]

    return f"Junction {node_id}"


def make_connector_name(
    edges: pd.DataFrame,
    a: int,
    b: int,
    bottleneck_road_name: str | None = None,
) -> str:
    a_label = infer_node_road_label(edges, a)
    b_label = infer_node_road_label(edges, b)

    if bottleneck_road_name:
        bn = _clean_name(bottleneck_road_name)
        if bn:
            return f"{a_label} ↔ {b_label} Connector (Bypass near {bn})"

    return f"{a_label} ↔ {b_label} Connector"


def clean_osm_text(x) -> str | None:
    if x is None:
        return None
    if isinstance(x, list) and x:
        x = x[0]
    s = str(x).strip()
    if s.lower() in {"nan", "none", ""}:
        return None
    return s
