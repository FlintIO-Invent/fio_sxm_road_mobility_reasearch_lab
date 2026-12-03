"""Explicitly export the one trusted repository-owned legacy pickle to typed GraphML."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import networkx as nx
from shapely import from_wkt

from sxm_mobility.io.osm_ingest import load_gpickle, save_graphml
from sxm_mobility.network.bundle import sha256_file

TRUSTED_SHA256 = "792676f342714a17f70a3c2d857d851d1d3fa18e8fcbfc5c03b4286088129267"
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SOURCE = "data/processed/base/graph.gpickle"
MODELED_FIELDS = ("length", "speed_kph", "t0", "capacity", "time", "flow", "oneway")


def _verify(original: nx.MultiDiGraph, converted: nx.MultiDiGraph) -> int:
    if (
        not isinstance(original, nx.MultiDiGraph)
        or not isinstance(converted, nx.MultiDiGraph)
        or set(original) != set(converted)
        or set(original.edges(keys=True)) != set(converted.edges(keys=True))
        or original.graph["crs"] != converted.graph["crs"]
    ):
        raise ValueError("Legacy export changed node IDs, directed edge keys or CRS")
    for node in original:
        if any(original.nodes[node][field] != converted.nodes[node][field] for field in ("x", "y")):
            raise ValueError(f"Legacy export changed coordinates for node {node}")
    geometry_count = 0
    for u, v, key, old in original.edges(keys=True, data=True):
        new = converted[u][v][key]
        if any(old.get(field) != new.get(field) for field in MODELED_FIELDS):
            raise ValueError(f"Legacy export changed modeled values for edge {(u, v, key)}")
        if old.get("geometry") is not None:
            if not old["geometry"].equals_exact(from_wkt(new["geometry"]), tolerance=1e-12):
                raise ValueError(f"Legacy export changed geometry for edge {(u, v, key)}")
            geometry_count += 1
    return geometry_count


def export_repository_pickle(target: Path, *, repository: Path = REPOSITORY_ROOT) -> dict:
    output = target.resolve()
    if any(
        output.is_relative_to((repository / name).resolve())
        for name in ("data", "cache", "notebooks")
    ):
        raise ValueError(
            "Choose an isolated destination outside the historical data, cache and notebook directories"
        )
    if output.exists():
        raise FileExistsError(f"Migration destination already exists: {output}")
    raw = (repository / SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest() != TRUSTED_SHA256:
        raise ValueError("Legacy pickle is not the exact reviewed repository-owned source")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        stage = Path(temporary)
        source = stage / "trusted.gpickle"
        source.write_bytes(raw)
        graph = load_gpickle(source)
        graphml = stage / "legacy.graphml"
        save_graphml(graph, graphml)
        restored = nx.read_graphml(graphml, node_type=int, edge_key_type=int, force_multigraph=True)
        geometry_count = _verify(graph, restored)
        manifest = {
            "schema_version": 1,
            "classification": "legacy_export",
            "source": SOURCE,
            "source_sha256": TRUSTED_SHA256,
            "graphml_sha256": sha256_file(graphml),
            "graph_provenance": "historical only; no canonical graph or run identities inferred",
            "crs": restored.graph["crs"],
            "nodes": len(restored),
            "directed_edges": restored.number_of_edges(),
            "geometries_verified": geometry_count,
        }
        metadata = stage / "legacy-export.json"
        metadata.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        output.mkdir()
        for file in (graphml, metadata):
            file.rename(output / file.name)
    return manifest
