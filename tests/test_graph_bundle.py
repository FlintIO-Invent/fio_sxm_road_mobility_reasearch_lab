import json

import networkx as nx
import pandas as pd
import pyarrow.parquet as pq
import pytest
from shapely.geometry import LineString

from sxm_mobility.io.osm_ingest import load_gpickle
from sxm_mobility.network.attributes import (
    add_freeflow_time_and_capacity,
    parse_lanes,
    parse_speed_kph,
)
from sxm_mobility.network.bundle import CRS, load_graph_bundle, sha256_file, write_graph_bundle


def _source(reverse=False):
    graph = nx.MultiDiGraph(crs="epsg:4326")
    nodes = [(11, {"x": -63.1, "y": 18.0}), (22, {"x": -63.11, "y": 18.0})]
    graph.add_nodes_from(reversed(nodes) if reverse else nodes)
    highways = ["primary", "residential"]
    lanes = ["3", "2|4"]
    mixed = dict(length=1609.344, highway=highways, lanes=lanes, maxspeed="25 mph")
    edges = [
        (11, 22, 5, {**mixed, "osmid": 20}),
        (11, 22, 9, {"length": 200, "highway": "primary", "maxspeed": "40 km/h", "osmid": 10}),
        (22, 11, 1, {"length": 300, "highway": "primary", "osmid": 30}),
    ]
    if reverse:
        highways.reverse()
        lanes.reverse()
    for u, v, key, attrs in reversed(edges) if reverse else edges:
        graph.add_edge(u, v, key + int(reverse), oneway=False, **attrs)
    return add_freeflow_time_and_capacity(graph)


def test_model_tag_normalization_and_units():
    assert parse_speed_kph(["35 km/h", "25 mph", "none"]) == 35
    assert parse_speed_kph("25 mph") == pytest.approx(40.2336)
    assert parse_speed_kph("50kph") == 50
    assert parse_speed_kph("signals") is None
    assert parse_lanes(["3", "2|4", "1.5"]) == 2
    edges = _source().edges
    mixed = edges[11, 22, 5]
    assert mixed["highway_modeled"] == "residential"
    assert mixed["lanes_modeled"] == 2
    assert mixed["capacity"] == 1200
    assert mixed["t0"] == pytest.approx(144)
    assert edges[22, 11, 1]["speed_kph"] == 40
    assert edges[22, 11, 1]["speed_source"] == "class_median"


def test_repeat_and_round_trip_preserve_canonical_model(tmp_path):
    a, b = tmp_path / "first", tmp_path / "second"
    first = write_graph_bundle(_source(), a, {})
    second = write_graph_bundle(_source(reverse=True), b, {})
    assert first.graph_id == second.graph_id == load_graph_bundle(a).graph_id
    xml = nx.read_graphml(
        a / "graph.graphml", node_type=int, edge_key_type=int, force_multigraph=True
    )
    pickle = load_gpickle(a / "graph.gpickle")
    nodes = pd.read_parquet(a / "nodes.parquet")
    edges = pd.read_parquet(a / "edges.parquet")
    assert set(xml) == set(pickle) == set(nodes.node_id) == {11, 22}
    assert (
        set(xml.edges(keys=True))
        == set(pickle.edges(keys=True))
        == {(11, 22, 0), (11, 22, 1), (22, 11, 0)}
    )
    for row in edges.itertuples():
        assert row.t0 == xml[row.u][row.v][row.key]["t0"] == pickle[row.u][row.v][row.key]["t0"]
    assert xml.graph["crs"] == pickle.graph["crs"] == CRS
    assert pq.read_schema(a / "edges.parquet").metadata[b"crs"] == CRS.encode()
    with pytest.raises(FileExistsError, match="fresh"):
        write_graph_bundle(_source(), a, {})


def test_bundle_rejects_changed_model_values_even_with_fresh_checksum(tmp_path):
    path = tmp_path / "base"
    write_graph_bundle(_source(), path, {})
    file = path / "edges.parquet"
    table = pq.read_table(file)
    column = table.schema.get_field_index("capacity")
    values = table.column(column).to_pylist()
    values[0] += 100
    import pyarrow as pa

    pq.write_table(table.set_column(column, "capacity", pa.array(values)), file)
    with pytest.raises(ValueError, match="Checksum mismatch"):
        load_graph_bundle(path)
    manifest = path / "graph-bundle.json"
    value = json.loads(manifest.read_text())
    value["artifacts_sha256"][file.name] = sha256_file(file)
    manifest.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="identities or model attributes differ"):
        load_graph_bundle(path)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("length", 0),
        ("length", float("nan")),
        ("capacity", -1),
        ("t0", float("inf")),
        ("speed_kph", 0),
        ("t0", 1.0),
    ],
)
def test_bundle_rejects_invalid_link_attributes(tmp_path, field, value):
    graph = _source()
    graph[11][22][5][field] = value
    with pytest.raises(ValueError, match="edge|Edge"):
        write_graph_bundle(graph, tmp_path / "base", {})


def test_bundle_requires_crs_and_nonempty_geometry(tmp_path):
    graph = _source()
    graph.graph["crs"] = "EPSG:32620"
    with pytest.raises(ValueError, match="EPSG:4326"):
        write_graph_bundle(graph, tmp_path / "base", {})
    graph = _source()
    graph[11][22][5]["geometry"] = LineString()
    with pytest.raises(ValueError, match="valid EPSG:4326 LineString"):
        write_graph_bundle(graph, tmp_path / "base", {})


@pytest.mark.extended
def test_pinned_osm_replay_round_trip(tmp_path):
    pytest.importorskip("osmnx")
    from pathlib import Path

    from sxm_mobility.network.build_graph import build_reference_graph

    cache = Path(__file__).resolve().parents[1] / "notebooks" / "cache"
    graph, provenance = build_reference_graph(cache, "Sint Maarten", "drive", 40.0, 900.0)
    assert provenance["source"]["osm_base_timestamp"] == "2026-07-18T01:23:13Z"
    assert len(provenance["source"]["sha256"]) == 2
    assert (len(graph), graph.number_of_edges()) == (1961, 4419)
    bundle = write_graph_bundle(graph, tmp_path / "reference", provenance)
    assert load_graph_bundle(tmp_path / "reference").graph_id == bundle.graph_id
    with pytest.raises(ValueError, match="pinned"):
        build_reference_graph(cache, "Saint Martin", "drive", 40.0, 900.0)
    with pytest.raises(ValueError, match="Missing July"):
        build_reference_graph(tmp_path, "Sint Maarten", "drive", 40.0, 900.0)


def test_canonical_bundle_rejects_symlink_and_xml_declarations(tmp_path):
    path = tmp_path / "base"
    write_graph_bundle(_source(), path, {})
    graphml = path / "graph.graphml"
    original = graphml.read_bytes()
    alias = tmp_path / "backing.graphml"
    graphml.rename(alias)
    graphml.symlink_to(alias)
    with pytest.raises(ValueError, match="symlink"):
        load_graph_bundle(path)

    graphml.unlink()
    # A harmless declaration verifies rejection without an external resource.
    graphml.write_bytes(original.replace(b"?>", b"?>\n<!DOCTYPE graphml>", 1))
    manifest_path = path / "graph-bundle.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest["artifacts_sha256"]["graph.graphml"] = sha256_file(graphml)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="DTD or entity"):
        load_graph_bundle(path)

    graphml.write_bytes(original.decode("utf-8").replace("utf-8", "utf-16").encode("utf-16-le"))
    manifest["artifacts_sha256"]["graph.graphml"] = sha256_file(graphml)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="UTF-8"):
        load_graph_bundle(path)


def test_sealed_graph_rejects_different_manifest_for_same_canonical_graph(tmp_path):
    first = write_graph_bundle(_source(), tmp_path / "first", {"label": "first"})
    other = write_graph_bundle(_source(), tmp_path / "other", {"label": "other"})
    assert first.graph_id == other.graph_id
    with pytest.raises(ValueError, match="manifest does not match the sealed baseline"):
        load_graph_bundle(tmp_path / "other", expected_manifest=first.manifest_sha256)
