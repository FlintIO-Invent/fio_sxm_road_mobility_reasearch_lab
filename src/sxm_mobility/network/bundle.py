"""Canonical offline graph bundle and its cross-format validation."""

from __future__ import annotations

import hashlib
import io
import json
import math
import tempfile
from dataclasses import dataclass
from numbers import Integral, Real
from pathlib import Path
from xml.etree.ElementTree import ParseError

import networkx as nx
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from shapely import from_wkt, to_wkt
from shapely.geometry import LineString

from sxm_mobility.io.local_files import open_regular_file, read_regular_file
from sxm_mobility.io.osm_ingest import load_gpickle, save_gpickle
from sxm_mobility.network.attributes import positive_number, tag_values

SCHEMA_VERSION = 1
CRS = "EPSG:4326"
MANIFEST = "graph-bundle.json"
FILES = ("graph.gpickle", "graph.graphml", "nodes.parquet", "edges.parquet")
NODE_FIELDS = ("x", "y")
MODEL_FIELDS = ("length", "speed_kph", "lanes_modeled", "capacity", "t0")
TEXT_FIELDS = (
    "osmid",
    "name",
    "highway",
    "maxspeed",
    "lanes",
    "highway_modeled",
    "speed_source",
    "geometry_wkt",
)


@dataclass(frozen=True)
class GraphBundle:
    graph: nx.MultiDiGraph
    graph_id: str
    metadata: dict
    manifest_sha256: str


def sha256_file(path: Path) -> str:
    with open_regular_file(path) as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def json_fingerprint(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _integer(value: object, label: str, minimum: int) -> int:
    if (
        not isinstance(value, Integral)
        or isinstance(value, bool)
        or not minimum <= int(value) < 2**63
    ):
        raise ValueError(f"{label} must be a signed 64-bit integer >= {minimum}, got {value!r}")
    return int(value)


def _node_attributes(attrs: dict) -> dict:
    if any(
        not isinstance(attrs[field], Real) or isinstance(attrs[field], bool)
        for field in NODE_FIELDS
    ):
        raise ValueError("Node coordinates must be numbers")
    x, y = float(attrs["x"]), float(attrs["y"])
    if not (-180 <= x <= 180 and -90 <= y <= 90):
        raise ValueError(f"Invalid {CRS} coordinate: {(x, y)}")
    return {"x": x, "y": y}


def _edge_attributes(attrs: dict, identity: tuple) -> dict:
    result = {
        field: positive_number(attrs.get(field), f"edge {identity} {field}")
        for field in MODEL_FIELDS
    }
    if not math.isclose(result["t0"], result["length"] * 3.6 / result["speed_kph"], rel_tol=1e-12):
        raise ValueError(f"Edge {identity} free-flow time does not match length and speed")
    direction = attrs["oneway"]
    if not isinstance(direction, bool):
        raise ValueError(f"Edge {identity} oneway must be a boolean")
    text = {field: attrs[field] for field in TEXT_FIELDS}
    if any(not isinstance(value, str) for value in text.values()):
        raise ValueError(f"Edge {identity} tags and geometry must be text")
    geometry = from_wkt(text["geometry_wkt"])
    if (
        geometry.geom_type != "LineString"
        or geometry.is_empty
        or not geometry.is_valid
        or geometry.has_z
        or any(not (-180 <= x <= 180 and -90 <= y <= 90) for x, y in geometry.coords)
    ):
        raise ValueError(f"Edge {identity} geometry must be a valid {CRS} LineString")
    return {**result, **text, "oneway": direction}


def _graph_rows(graph: nx.MultiDiGraph) -> tuple[list[dict], list[dict]]:
    if not isinstance(graph, nx.MultiDiGraph) or graph.graph.get("crs") != CRS:
        raise ValueError(f"Canonical graph must be a directed multigraph in {CRS}")
    if not graph.number_of_edges() or not nx.is_strongly_connected(graph):
        raise ValueError("Reference graph must contain edges and be strongly connected")
    node_rows = [
        {"node_id": _integer(node, "node identity", 1), **_node_attributes(attrs)}
        for node, attrs in graph.nodes(data=True)
    ]
    edge_rows = []
    for u, v, key, attrs in graph.edges(keys=True, data=True):
        identity = (int(u), int(v), _integer(key, "edge key", 0))
        if any(not isinstance(attrs.get(field), Real) for field in MODEL_FIELDS):
            raise ValueError(f"Edge {identity} requires numeric model fields")
        edge_rows.append(
            dict(zip(("u", "v", "key"), identity, strict=True)) | _edge_attributes(attrs, identity)
        )
    node_rows.sort(key=lambda row: row["node_id"])
    edge_rows.sort(key=lambda row: (row["u"], row["v"], row["key"]))
    counts: dict[tuple[int, int], int] = {}
    for edge in edge_rows:
        pair = (edge["u"], edge["v"])
        if edge["key"] != counts.get(pair, 0):
            raise ValueError(f"Canonical edge keys must be contiguous for {pair}")
        counts[pair] = edge["key"] + 1
    return node_rows, edge_rows


def _model_id(nodes: list[dict], edges: list[dict]) -> str:
    return json_fingerprint(
        {"schema_version": SCHEMA_VERSION, "crs": CRS, "nodes": nodes, "edges": edges}
    )


def canonicalize_graph(source: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Materialize the canonical fields and assign stable parallel-edge keys."""
    if not isinstance(source, nx.MultiDiGraph) or str(source.graph.get("crs")).upper() != CRS:
        raise ValueError(f"Source must be a directed multigraph in {CRS}")
    graph = nx.MultiDiGraph(crs=CRS)
    for node in sorted(source):
        graph.add_node(_integer(node, "node identity", 1), **_node_attributes(source.nodes[node]))

    rows = []
    for u, v, key, attrs in source.edges(keys=True, data=True):
        geometry = attrs.get("geometry")
        if geometry is None:
            geometry = LineString(
                [(graph.nodes[node]["x"], graph.nodes[node]["y"]) for node in (u, v)]
            )
        text = {}
        for field in ("osmid", "name", "highway", "maxspeed", "lanes"):
            tags = tag_values(attrs.get(field))
            text[field] = (
                json.dumps(tags, ensure_ascii=False) if len(tags) > 1 else next(iter(tags), "")
            )
        row = _edge_attributes(
            {
                **attrs,
                **text,
                "geometry_wkt": to_wkt(geometry, rounding_precision=-1, output_dimension=2),
            },
            (u, v, key),
        )
        # Physical OSM identity and shape lead the sort. Model changes cannot
        # reorder distinct physical links sharing a pair of endpoints.
        source_order = tuple(
            row[field]
            for field in ("osmid", "geometry_wkt", "highway", "lanes", "maxspeed", "name")
        )
        rows.append((u, v, source_order, json.dumps(row, sort_keys=True, allow_nan=False), row))

    for u, v, _, _, attrs in sorted(rows, key=lambda row: row[:4]):
        graph.add_edge(u, v, **attrs)
    return graph


def _write_table(frame: pd.DataFrame, path: Path, graph_id: str) -> None:
    table = pa.Table.from_pandas(frame, preserve_index=False)
    metadata = {
        **(table.schema.metadata or {}),
        b"crs": CRS.encode(),
        b"graph_id": graph_id.encode(),
    }
    pq.write_table(table.replace_schema_metadata(metadata), path)


def _bundle_bytes(path: Path, name: str, checksums: dict[str, str]) -> bytes:
    data = read_regular_file(path / name)
    if hashlib.sha256(data).hexdigest() != checksums[name]:
        raise ValueError(f"Checksum mismatch for {name} in graph bundle")
    return data


def _validate_bundle(
    path: Path, *, validate_fresh_pickle: bool = False, expected_manifest: str | None = None
) -> GraphBundle:
    if path.is_symlink():
        raise ValueError(f"Graph bundle directory is a symlink: {path}")
    raw = read_regular_file(path / MANIFEST)
    manifest_sha = hashlib.sha256(raw).hexdigest()
    if expected_manifest is not None and manifest_sha != expected_manifest:
        raise ValueError("Graph bundle manifest does not match the sealed baseline")
    info = json.loads(raw)
    if info["schema_version"] != SCHEMA_VERSION or info["crs"] != CRS:
        raise ValueError("Unsupported graph schema or CRS")
    graph_id = info["graph_id"]
    checksums = info["artifacts_sha256"]
    if sha256_file(path / "graph.gpickle") != checksums["graph.gpickle"]:
        raise ValueError("Checksum mismatch for graph.gpickle in graph bundle")

    graphml = _bundle_bytes(path, "graph.graphml", checksums)
    xml = graphml.decode("utf-8")
    if "\x00" in xml:
        raise ValueError("GraphML must use UTF-8 text")
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise ValueError("GraphML must not contain DTD or entity declarations")
    graph = nx.read_graphml(
        io.BytesIO(graphml), node_type=int, edge_key_type=int, force_multigraph=True
    )
    node_rows, edge_rows = _graph_rows(graph)
    if _model_id(node_rows, edge_rows) != graph_id:
        raise ValueError("GraphML fingerprint does not match graph bundle manifest")

    for filename, keys, expected, types in (
        (
            "nodes.parquet",
            ["node_id"],
            node_rows,
            {"node_id": pa.int64(), "osmid": pa.int64(), "x": pa.float64(), "y": pa.float64()},
        ),
        (
            "edges.parquet",
            ["u", "v", "key"],
            edge_rows,
            {
                **dict.fromkeys(("u", "v", "key"), pa.int64()),
                **dict.fromkeys(MODEL_FIELDS, pa.float64()),
                **dict.fromkeys(TEXT_FIELDS, pa.string()),
                "oneway": pa.bool_(),
            },
        ),
    ):
        table = pq.read_table(pa.BufferReader(_bundle_bytes(path, filename, checksums)))
        metadata = table.schema.metadata or {}
        if metadata.get(b"crs") != CRS.encode() or metadata.get(b"graph_id") != graph_id.encode():
            raise ValueError(f"Incompatible graph identity or CRS in {filename}")
        if any(table.schema.field(name).type != dtype for name, dtype in types.items()):
            raise ValueError(f"Incompatible field types in {filename}")
        frame = table.to_pandas()
        if filename == "nodes.parquet" and not frame["osmid"].equals(frame["node_id"]):
            raise ValueError("Parquet OSM node ID alias does not match node_id")
        rows = frame.sort_values(keys)[list(expected[0])].to_dict("records")
        if rows != expected:
            raise ValueError(f"Canonical identities or model attributes differ in {filename}")

    if validate_fresh_pickle:
        # This pickle was generated by this process. Readers use the validated GraphML.
        if _graph_rows(load_gpickle(path / "graph.gpickle")) != (node_rows, edge_rows):
            raise ValueError("Fresh compute pickle differs from GraphML")
    return GraphBundle(graph, graph_id, info, manifest_sha)


def load_graph_bundle(path: Path, *, expected_manifest: str | None = None) -> GraphBundle:
    try:
        return _validate_bundle(path, expected_manifest=expected_manifest)
    except (OSError, KeyError, TypeError, ValueError, ParseError, nx.NetworkXException) as error:
        raise ValueError(
            f"Incompatible canonical graph bundle at {path}: {error}. "
            "Build the pinned reference into a fresh SXM_DATA_DIR."
        ) from error


def write_graph_bundle(source: nx.MultiDiGraph, path: Path, metadata: dict) -> GraphBundle:
    """Build and verify all formats before writing a new bundle; never overwrite."""
    if path.exists():
        raise FileExistsError(
            f"Graph bundle path already exists: {path}. Use a fresh SXM_DATA_DIR."
        )
    graph = canonicalize_graph(source)
    nodes, edges = _graph_rows(graph)
    graph_id = _model_id(nodes, edges)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temporary:
        stage = Path(temporary)
        save_gpickle(graph, stage / "graph.gpickle")
        nx.write_graphml(graph, stage / "graph.graphml")
        node_table = pd.DataFrame(nodes)
        node_table["osmid"] = node_table["node_id"]
        _write_table(node_table, stage / "nodes.parquet", graph_id)
        _write_table(pd.DataFrame(edges), stage / "edges.parquet", graph_id)
        info = {
            **metadata,
            "schema_version": SCHEMA_VERSION,
            "crs": CRS,
            "graph_id": graph_id,
            "nodes": len(nodes),
            "directed_edges": len(edges),
            "artifacts_sha256": {name: sha256_file(stage / name) for name in FILES},
        }
        (stage / MANIFEST).write_text(json.dumps(info, indent=2, sort_keys=True), encoding="utf-8")
        verified = _validate_bundle(stage, validate_fresh_pickle=True)
        path.mkdir()
        for name in (*FILES, MANIFEST):
            (stage / name).rename(path / name)
        return verified
