"""Compare weighted routing strategies on deterministic synthetic OD workloads."""

import argparse
import heapq
import json
import math
import random
import resource
import sys
from collections import defaultdict
from itertools import count, cycle, islice
from pathlib import Path
from time import perf_counter, process_time

import networkx as nx

from sxm_mobility.assignment import msa
from sxm_mobility.demand.contract import account_demand
from sxm_mobility.experiments.repository import ArtifactRepository


def fixtures(graph, canonical):
    rng = random.Random(20962)
    nodes = sorted(max(nx.strongly_connected_components(graph), key=len))
    origins = rng.sample(nodes, len(nodes))
    shared = rng.sample(nodes, 8)
    duplicate_pairs = [row[:2] for row in canonical[:25]]
    yield "canonical-250", canonical
    for size in (250, 500, 1000, 2500):
        for name, pool in (
            ("mostly-unique", origins),
            ("shared-origin", shared),
            ("duplicate", duplicate_pairs),
        ):
            pairs = (
                list(islice(cycle(pool), size))
                if name == "duplicate"
                else [
                    (origin, rng.choice([node for node in nodes if node != origin]))
                    for origin in islice(cycle(pool), size)
                ]
            )
            yield f"{name}-{size}", [(o, d, 25000.0 / size) for o, d in pairs]


def targeted(graph, origin, destinations):
    """Forward Dijkstra, ending as soon as all requested targets are settled."""
    todo = set(destinations)
    serial = count()
    queue = [(0, next(serial), origin)]
    seen = {origin: 0}
    previous = {}
    results = {}
    while queue and todo:
        distance, _, node = heapq.heappop(queue)
        if distance != seen[node]:
            continue
        if node in todo:
            path = [node]
            while path[-1] != origin:
                path.append(previous[path[-1]])
            results[node] = distance, path[::-1]
            todo.remove(node)
            if not todo:
                break
        for neighbor, attrs in graph[node].items():
            updated = distance + attrs["time"]
            if updated < seen.get(neighbor, math.inf):
                seen[neighbor] = updated
                previous[neighbor] = node
                heapq.heappush(queue, (updated, next(serial), neighbor))
    return results


def routes(graph, pairs, strategy):
    if strategy == "individual":
        return [nx.bidirectional_dijkstra(graph, o, d, weight="time") for o, d in pairs], len(pairs)
    if strategy == "memoized":
        answers = {}
        for pair in pairs:
            if pair not in answers:
                answers[pair] = nx.bidirectional_dijkstra(graph, *pair, weight="time")
        return [answers[pair] for pair in pairs], len(answers)

    origins = defaultdict(set)
    for origin, destination in pairs:
        origins[origin].add(destination)
    by_origin = {}
    for origin, destinations in origins.items():
        if strategy == "workload-aware" and len(destinations) < 4:
            by_origin[origin] = {
                d: nx.bidirectional_dijkstra(graph, origin, d, weight="time") for d in destinations
            }
        elif strategy == "full-source":
            distances, paths = nx.single_source_dijkstra(graph, origin, weight="time")
            by_origin[origin] = {d: (distances[d], paths[d]) for d in destinations}
        else:
            by_origin[origin] = targeted(graph, origin, destinations)
    searches = (
        sum(1 if len(ds) >= 4 else len(ds) for ds in origins.values())
        if strategy == "workload-aware"
        else len(origins)
    )
    return [by_origin[o][d] for o, d in pairs], searches


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--repeat", type=int, default=5)
    args = parser.parse_args()
    repo = ArtifactRepository(args.fixture)
    base = next(r for r in repo.published("baseline") if r.manifest.total_demand_vph == 25000)
    bundle = repo.graph_for(base)
    canonical, od_id = repo.demand_for(base, bundle)
    graph = bundle.graph
    links = msa._ordered_edges(graph)
    for *_, attrs in links:
        attrs["time"] = attrs["t0"]
    routing = msa._routing_graph(graph, links)
    msa._set_route_costs(routing, links)
    tie = nx.DiGraph()
    tie.add_weighted_edges_from(
        [(1, 2, 1), (1, 3, 2.125), (2, 4, 1), (3, 5, 0.875), (4, 5, 1)], weight="time"
    )
    tie_pairs = [(1, node) for node in (5, 2, 3, 4)]
    strategies = ["individual", "memoized", "targeted", "workload-aware", "full-source"]
    report = {
        "graph_id": bundle.graph_id,
        "reference_od_id": od_id,
        "equal_cost_fixture": {name: routes(tie, tie_pairs, name)[0][0] for name in strategies},
        "workloads": {},
    }
    for label, rows in fixtures(graph, canonical):
        served, demand = account_demand(graph, routing, rows, allow_unserved=True)
        pairs = [(o, d) for o, d, q in served if q and o != d]
        reference, _ = routes(routing, pairs, "individual")
        results = {}
        for i in range(args.repeat):
            for strategy in strategies[i % len(strategies) :] + strategies[: i % len(strategies)]:
                if strategy == "full-source" and len(pairs) >= 500 and i >= 2:
                    continue
                start, cpu = perf_counter(), process_time()
                actual, searches = routes(routing, pairs, strategy)
                wall, cpu_s = perf_counter() - start, process_time() - cpu
                summary = results.setdefault(
                    strategy,
                    {
                        "searches": searches,
                        "different_paths": sum(
                            a[1] != b[1] for a, b in zip(actual, reference, strict=True)
                        ),
                        "different_distances": sum(
                            a[0] != b[0] for a, b in zip(actual, reference, strict=True)
                        ),
                        "samples": [],
                    },
                )
                summary["samples"].append(
                    {
                        "wall_s": wall,
                        "cpu_s": cpu_s,
                        "process_peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    }
                )
        report["workloads"][label] = {
            "rows": len(rows),
            "unique_pairs": len(set(pairs)),
            "unique_origins": len({o for o, _ in pairs}),
            "requested_vph": demand.requested_demand_vph,
            "served_vph": demand.served_demand_vph,
            "strategies": results,
        }
        print(f"Measured {label}", file=sys.stderr, flush=True)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
