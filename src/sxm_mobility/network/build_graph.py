from __future__ import annotations

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import networkx as nx

from sxm_mobility.network.attributes import CAPACITY_PER_LANE, add_freeflow_time_and_capacity

REFERENCE_CACHE = {
    "2bea6e32b2153b4b162dfca3b5ab0378f3aa32d6.json": "60f81f38e5939c8658195fad189ab89cd41b1102fc5c0b96420c1ae4037a7279",
    "f3b8109c188590149f1fd25923fb7022512e9ac6.json": "b24a175105b304b394abe871f2ed608fcdf29ea71c3575b03857d8e759626101",
}
REFERENCE_TIMESTAMP = "2026-07-18T01:23:13Z"


def build_graph(
    place_query: str,
    network_type: str = "drive",
    *,
    default_speed_kph: float = 40.0,
    default_capacity_vph_per_lane: float = 900.0,
) -> nx.MultiDiGraph:
    """Build an OSM graph. The reference CLI uses the offline wrapper below."""
    import osmnx as ox

    graph = ox.graph_from_place(place_query, network_type=network_type, simplify=True)
    graph = ox.truncate.largest_component(graph, strongly=True)
    return add_freeflow_time_and_capacity(
        graph,
        default_speed_kph=default_speed_kph,
        default_capacity_vph_per_lane=default_capacity_vph_per_lane,
    )


def _offline(*args, **kwargs):
    raise RuntimeError(
        "Pinned OSM cache miss. The reference graph builder requires local cache hits."
    )


def build_reference_graph(
    cache: Path, place_query: str, network_type: str, speed: float, capacity: float
) -> tuple[nx.MultiDiGraph, dict]:
    """Replay the two checked-in July responses. Abort on any attempted live request."""
    import osmnx as ox

    if (place_query, network_type) != ("Sint Maarten", "drive"):
        raise ValueError("July OSM snapshot is pinned to place 'Sint Maarten' and network 'drive'")
    with TemporaryDirectory(prefix="sxm-osm-cache-") as directory:
        pinned_cache = Path(directory)
        for name, expected in REFERENCE_CACHE.items():
            path = cache / name
            if not path.is_file():
                raise ValueError(f"Missing July OSM cache file: {path}")
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError(f"Incompatible July OSM cache file: {path}")
            (pinned_cache / name).write_bytes(raw)
        overpass_path = pinned_cache / next(
            name for name in REFERENCE_CACHE if name.startswith("f3")
        )
        response = json.loads(overpass_path.read_text(encoding="utf-8"))
        if response["osm3s"]["timestamp_osm_base"] != REFERENCE_TIMESTAMP:
            raise ValueError("Unexpected OSM base timestamp in July cache")
        with (
            patch.object(ox.settings, "cache_folder", pinned_cache),
            patch.object(ox.settings, "use_cache", True),
            patch.object(ox.settings, "cache_only_mode", False),
            patch.object(ox.settings, "all_oneway", False),
            patch.object(ox.settings, "bidirectional_network_types", ["walk"]),
            patch.object(ox._http, "_config_dns"),
            patch("requests.sessions.Session.request", side_effect=_offline),
        ):
            graph = build_graph(
                place_query,
                network_type,
                default_speed_kph=speed,
                default_capacity_vph_per_lane=capacity,
            )
    metadata = {
        "source": {
            "provider": "OpenStreetMap contributors via Nominatim and Overpass",
            "osm_base_timestamp": REFERENCE_TIMESTAMP,
            "sha256": REFERENCE_CACHE,
        },
        "construction": {
            "place_query": place_query,
            "network_type": network_type,
            "osmnx_version": ox.__version__,
            "simplify": True,
            "retain_all": False,
            "all_oneway": False,
            "bidirectional_network_types": ["walk"],
            "largest_strong_component": True,
            "default_speed_kph": speed,
            "default_capacity_vph_per_lane": capacity,
            "capacity_per_lane_by_class": CAPACITY_PER_LANE,
            "mixed_tag_policy": "minimum valid speed and lanes; lowest modeled capacity class",
            "untagged_speed_policy": "class median of tagged edges, then default",
        },
    }
    return graph, metadata


def base_graph(place_query: str, network_type: str = "drive") -> nx.MultiDiGraph:
    """Compatibility wrapper for notebooks that import `base_graph`."""
    return build_graph(place_query, network_type)
