"""Phase 1 read-only model and artifact probes. Run at the archived repo root."""
import argparse
import hashlib
import json
import math
import resource
import tempfile
from collections import Counter
from pathlib import Path
from time import perf_counter

import networkx as nx
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import shapely
from loguru import logger

from sxm_mobility.assignment.bpr import bpr_time
from sxm_mobility.assignment.metrics import top_bottlenecks, total_delay, total_system_travel_time
from sxm_mobility.assignment.msa import all_or_nothing_assignment, msa_traffic_assignment
from sxm_mobility.demand.od_generation import generate_od_weighted_total, load_od_parquet
from sxm_mobility.io.osm_ingest import load_gpickle, load_graphml, save_gpickle, save_graphml
from sxm_mobility.network.attributes import add_freeflow_time_and_capacity
from sxm_mobility.scenarios.catalog import Closure, propose_connector_near_edge
from sxm_mobility.scenarios.runner import run_scenario

ROOT = Path("data/processed")
BASE = ROOT / "base"
RUNS = ROOT / "runs"
logger.remove()


def gap(graph, od):
    system_cost = total_system_travel_time(graph) * 3600
    shortest_cost = sum(q * nx.shortest_path_length(graph, o, d, weight="time") for o, d, q in od)
    return (system_cost - shortest_cost) / system_cost


def model():
    graph = nx.MultiDiGraph()
    graph.add_edge(1, 2, key=0, t0=60, capacity=100)
    graph.add_edge(1, 2, key=1, t0=120, capacity=1000)
    graph.add_edge(2, 3, key=0, t0=60, capacity=100)
    assignment = all_or_nothing_assignment(msa_traffic_assignment(graph, [], iters=0), [(1, 3, 100)])
    assert assignment == {(1, 2, 0): 100, (2, 3, 0): 100}
    msa_traffic_assignment(graph, [(1, 3, 100)], iters=30)
    assert graph[1][2][0]["flow"] == graph[2][3][0]["flow"] == 100
    assert graph[1][2][1]["flow"] == 0 and math.isclose(graph[1][2][0]["time"], 69)
    assert math.isclose(total_system_travel_time(graph), 13800 / 3600)
    assert math.isclose(total_delay(graph), 1800 / 3600)
    assert math.isclose(top_bottlenecks(graph)[0]["delay"], 0.25)
    print("single route", assignment, "TSTT", total_system_travel_time(graph), "delay", total_delay(graph))

    graph = nx.MultiDiGraph()
    graph.add_edge(1, 2, key=0, t0=60, capacity=100)
    graph.add_edge(1, 2, key=1, t0=70, capacity=100)
    od = [(1, 2, 200)]
    for iterations in (1, 5, 30, 100, 300):
        current = msa_traffic_assignment(graph.copy(), od, iters=iterations)
        flows = [current[1][2][i]["flow"] for i in (0, 1)]
        times = [current[1][2][i]["time"] for i in (0, 1)]
        assert math.isclose(sum(flows), 200)
        print("parallel", iterations, flows, times, "gap", gap(current, od))
    lo, hi = 0.0, 200.0
    for _ in range(55):
        midpoint = (lo + hi) / 2
        if bpr_time(60, midpoint, 100) < bpr_time(70, 200 - midpoint, 100):
            lo = midpoint
        else:
            hi = midpoint
    print("analytic equilibrium by bisection", midpoint, 200 - midpoint, bpr_time(60, midpoint, 100))

    assert all_or_nothing_assignment(graph, [(99, 2, 100)]) == {}
    print("missing endpoint skipped", True)
    try:
        run_scenario(graph, od, Closure("closure", "choke point", 1, 2, 0), 1, 0.15, 4)
    except nx.NetworkXNoPath:
        raise AssertionError("Parallel alternative should remain") from None
    try:
        run_scenario(nx.MultiDiGraph([(1, 2)]), od, Closure("closure", "choke point", 1, 2, 0), 1, 0.15, 4)
    except nx.NetworkXNoPath:
        print("cut edge closure", "NetworkXNoPath")
    else:
        raise AssertionError("Expected NetworkXNoPath")
    assert bpr_time(60, 100, 0) == 60
    assert bpr_time(60, 200, 100) == 204
    print("zero capacity travel time", bpr_time(60, 100, 0), "double capacity flow travel time", bpr_time(60, 200, 100))

    directed = nx.MultiDiGraph()
    directed.add_edge(1, 2, length=1609.344, maxspeed="25 mph", lanes="2", highway="primary")
    add_freeflow_time_and_capacity(directed)
    edge = directed[1][2][0]
    print("fallback mph", edge["t0"], "actual 25 mph time", 144, "capacity", edge["capacity"])
    nodes = pd.DataFrame({"osmid": [1, 2], "x": [-63.1, -63.11], "y": [18.0, 18.0]})
    connector = propose_connector_near_edge(directed, nodes, 1, 2, max_straight_m=300)
    assert connector.length_m > 300 and directed.has_edge(connector.a, connector.b)
    print("no-candidate fallback existing edge", connector.a, connector.b, connector.length_m)

    generated = generate_od_weighted_total(graph, n_pairs=250, total_demand_vph=8000, seed=42)
    assert generated == generate_od_weighted_total(graph, n_pairs=250, total_demand_vph=8000, seed=42)
    assert math.isclose(sum(q for _, _, q in generated), 8000)
    assert all(o != d for o, d, _ in generated)
    print("repeated OD rows", len(generated), "unique", len({(o, d) for o, d, _ in generated}))
    reordered = nx.MultiDiGraph()
    reordered.add_nodes_from(reversed(list(graph.nodes)))
    reordered.add_edges_from(graph.edges(keys=True, data=True))
    assert generate_od_weighted_total(reordered, seed=42) != generate_od_weighted_total(graph, seed=42)
    print("seeded OD changes if node insertion order changes", True)


def data():
    g = load_gpickle(BASE / "graph.gpickle")
    nodes = pd.read_parquet(BASE / "nodes.parquet")
    edges = pd.read_parquet(BASE / "edges.parquet")
    key_columns = ["u", "v", "key"]
    keys = set(edges[key_columns].itertuples(index=False, name=None))
    print("graph", g.graph, type(g).__name__, len(g), g.number_of_edges(), "WCC/SCC", nx.number_weakly_connected_components(g), nx.number_strongly_connected_components(g))
    print("graph bounds", nodes[["x", "y"]].min().to_dict(), nodes[["x", "y"]].max().to_dict())
    print("parquet", nodes.shape, edges.shape, "key nulls", edges[key_columns].isna().sum().to_dict(), "metadata", list(pq.read_metadata(BASE / "edges.parquet").metadata))
    print("ids match", set(g) == set(nodes.node_id), set(g.edges(keys=True)) == keys, "duplicate rows", len(edges) - len(keys))
    print("oneway flags", edges.oneway.value_counts(dropna=False).to_dict(), "parallel node pairs", sum(v > 1 for v in Counter(g.edges()).values()))
    print("highway", edges.highway.value_counts(dropna=False).to_dict())
    fields = ["maxspeed", "lanes", "highway", "name", "length", "speed_kph", "travel_time", "capacity", "t0", "geometry_wkt"]
    print("null attributes", edges[fields].isna().sum().to_dict())
    print("nonpositive or nonfinite", {field: int((~np.isfinite(edges[field]) | (edges[field] <= 0)).sum()) for field in ["length", "speed_kph", "travel_time", "capacity", "t0"]})
    print("value ranges", edges[["length", "speed_kph", "capacity", "t0"]].agg(["min", "median", "max"]).to_dict())
    print("max t0 vs length / speed delta (sec)", float((edges.t0 - edges.length * 3.6 / edges.speed_kph).abs().max()))
    shapes = shapely.from_wkt(edges.geometry_wkt.to_numpy())
    print("valid geometry", int(shapely.is_valid(shapes).sum()), "types", Counter(x.geom_type for x in shapes))
    print("epsg4326 WKT bounds", shapely.total_bounds(shapes).tolist())
    print("raw speed/lane list counts", {field: sum(isinstance(d.get(field), list) for *_, d in g.edges(data=True, keys=True)) for field in ["maxspeed", "lanes", "highway"]})

    xml = load_graphml(BASE / "graph.graphml")
    print("GraphML", type(xml).__name__, len(xml), xml.number_of_edges(), type(next(iter(xml.nodes))).__name__,
          "edge key set matches", {(int(o), int(d), int(k)) for o, d, k in xml.edges(keys=True)} == keys)
    run_schemas = Counter()
    for folder in sorted(RUNS.glob("*__*")):
        experiment = folder.name.split("__")[0]
        files = sorted(folder.glob("*.parquet"))
        tables = {f.stem: pd.read_parquet(f) for f in files}
        run_schemas[(experiment, tuple((k, tuple(v.columns)) for k, v in tables.items()))] += 1
        od = tables.get("od")
        if od is not None:
            missing = (~od.origin.isin(g) | ~od.destination.isin(g))
            print(folder.name, "OD", len(od), "total", round(od.demand.sum(), 3), "distinct", len(od.drop_duplicates(["origin", "destination"])), "missing", int(missing.sum()), "missing vph", round(od.loc[missing, "demand"].sum(), 3))
        if experiment == "bottleneck_bypass":
            df = tables["bottleneck_bypass_experiment_path"]
            print(folder.name, "rows", len(df), "IDs joined", set(df.get("scenario_id", [])) == set(tables["bottleneck_bypass_edge_experiment_path"].get("scenario_id", [])))
    print("table schema variants", Counter({experiment: sum(1 for e, _ in run_schemas if e == experiment) for experiment, _ in run_schemas}))

    latest = RUNS / "baseline__20260718_0143"
    old = RUNS / "baseline__20260215_0153"
    for folder in (latest, old, RUNS / "bottleneck_bypass__20260215_0444"):
        for f in sorted(folder.glob("*.parquet")):
            print(folder.name, f.name, "sha256 prefix", hashlib.sha256(f.read_bytes()).hexdigest()[:16])
    print("current and old baseline KPIs",
          {x.name: pd.read_parquet(x / "results_baseline.parquet").iloc[0].to_dict() for x in [latest, old]})
    for folder in (latest, old):
        df = pd.read_parquet(folder / "baseline_bottlenecks.parquet")
        print(folder.name, "bottlenecks present on current base", sum(row in keys for row in df[key_columns].itertuples(index=False, name=None)), "of", len(df))


def bench():
    def timed(label, func):
        start = perf_counter()
        value = func()
        print(label, f"{perf_counter()-start:.3f}s", flush=True)
        return value

    graph = timed("read gpickle", lambda: load_gpickle(BASE / "graph.gpickle"))
    timed("read GraphML", lambda: load_graphml(BASE / "graph.graphml"))
    edges = timed("read edge parquet", lambda: pd.read_parquet(BASE / "edges.parquet"))
    od = load_od_parquet(RUNS / "baseline__20260718_0143/od.parquet")
    served = [(o, d, q) for o, d, q in od if o in graph and d in graph]
    print("requested/served OD", len(od), len(served), sum(q for _, _, q in od), sum(q for _, _, q in served))
    for iters in (1, 5, 30, 100):
        if iters == 100 and not args.extended:
            break
        assigned = timed(f"MSA {iters}", lambda: msa_traffic_assignment(graph.copy(), od, iters=iters))
        print(iters, "gap", gap(assigned, served), "TSTT", total_system_travel_time(assigned),
              "delay", total_delay(assigned), "ratio max", max(d["flow"]/d["capacity"] for *_, d in assigned.edges(data=True, keys=True)), flush=True)
        expected = Counter()
        for o, d, q in served:
            expected[o] += q
            expected[d] -= q
        net = Counter()
        for u, v, value in assigned.edges(data="flow"):
            net[u] += value
            net[v] -= value
        print("node balance max abs vph", max(abs(net[n] - expected[n]) for n in assigned), flush=True)
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch)
        timed("write gpickle", lambda: save_gpickle(graph, path / "graph.gpickle"))
        timed("write GraphML", lambda: save_graphml(graph, path / "graph.graphml"))
        timed("write edge parquet", lambda: edges.to_parquet(path / "edges.parquet", index=False))
    from scripts.apps.components import make_network_figure

    btn = pd.read_parquet(RUNS / "baseline__20260718_0143/baseline_bottlenecks.parquet")
    figure = timed("network figure", lambda: make_network_figure(edges, len(edges), btn))
    payload = timed("figure.to_json", figure.to_json)
    print("figure json bytes", len(payload.encode()), "network coordinate slots", len(figure.data[0].lon))
    print("peak RSS host rusage units", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


parser = argparse.ArgumentParser()
parser.add_argument("check", choices=["model", "data", "bench"])
parser.add_argument("--extended", action="store_true")
args = parser.parse_args()
{"model": model, "data": data, "bench": bench}[args.check]()
