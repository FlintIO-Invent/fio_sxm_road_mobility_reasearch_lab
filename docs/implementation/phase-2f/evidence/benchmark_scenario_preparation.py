"""Compare redundant graph copying and static bypass-candidate path reuse."""

import argparse
import json
from dataclasses import asdict
from functools import cache
from pathlib import Path
from time import perf_counter, process_time
from unittest.mock import patch

import networkx as nx

from sxm_mobility.experiments.artifact_schema import BOTTLENECKS
from sxm_mobility.experiments.repository import ArtifactRepository
from sxm_mobility.scenarios.catalog import IncreaseCapacity, propose_connector_near_edge


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    repo = ArtifactRepository(args.fixture)
    baseline = next(r for r in repo.published("baseline") if r.manifest.total_demand_vph == 25000)
    graph = repo.graph_for(baseline).graph
    nodes = repo.graph_nodes(baseline)
    ranked = repo.table(baseline, BOTTLENECKS)
    edges = [
        tuple(map(int, row))
        for row in ranked[["u", "v", "key"]].head(8).itertuples(index=False, name=None)
    ]
    capacity = IncreaseCapacity("capacity", "", *edges[0], 0.25)
    results = {}

    def measure(label, operation):
        start, cpu = perf_counter(), process_time()
        value = operation()
        results.setdefault(label, []).append(
            {"wall_s": perf_counter() - start, "cpu_s": process_time() - cpu}
        )
        return value

    for _ in range(5):
        first = measure("capacity mutation", lambda: capacity.apply(graph))
        second = measure("capacity mutation and extra copy", lambda: capacity.apply(graph).copy())
        assert nx.utils.graphs_equal(first, second)

    original = nx.shortest_path_length

    def collect(use_cache):
        calls = 0

        def measured(graph_arg, source, target, *, weight):
            nonlocal calls
            calls += 1
            return original(graph_arg, source, target, weight=weight)

        query = cache(measured) if use_cache else measured
        candidates = []
        with patch.object(nx, "shortest_path_length", query):
            for u, v, _ in edges:
                try:
                    candidates.append(
                        asdict(
                            propose_connector_near_edge(
                                graph, nodes, u, v, k_hops=6, max_straight_m=1200
                            )
                        )
                    )
                except (ValueError, nx.NetworkXException) as error:
                    candidates.append({"failure": str(error)})
        return {"candidates": candidates, "path_searches": calls}

    for repetition in range(5):
        order = (False, True) if repetition % 2 == 0 else (True, False)
        pair = {
            option: measure(f"bypass_cache_{option}", lambda option=option: collect(option))
            for option in order
        }
        assert pair[False]["candidates"] == pair[True]["candidates"]
    print(
        json.dumps(
            {"measurements": results, "candidate_count": len(edges), "last_pair": pair}, indent=2
        )
    )


if __name__ == "__main__":
    main()
