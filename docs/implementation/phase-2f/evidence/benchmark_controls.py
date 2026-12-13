"""Recheck catalog and mostly unique routes when whole-suite timings diverge."""

import argparse
import json
import resource
from pathlib import Path
from time import perf_counter, process_time

from benchmark_routing import fixtures

from sxm_mobility.assignment import msa
from sxm_mobility.experiments.repository import ArtifactRepository


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    store = ArtifactRepository(args.fixture)
    baseline = next(
        record
        for record in store.published("baseline")
        if record.manifest.total_demand_vph == 25000
    )
    graph = store.graph_for(baseline)
    od, _ = store.demand_for(baseline, graph)
    scaled = dict(fixtures(graph.graph, od))["mostly-unique-1000"]
    config = msa.SolverConfig(max_iterations=2, tolerance=None)

    def timing(operation):
        wall, cpu = perf_counter(), process_time()
        result = operation()
        return result, {
            "wall_s": perf_counter() - wall,
            "cpu_s": process_time() - cpu,
            "process_peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }

    records, catalog = timing(store.published)
    matches, related = timing(lambda: store.related(baseline, "demand_reduction"))
    solve, assignment = timing(lambda: msa.solve_assignment(graph.graph.copy(), scaled, config))
    assert len(records) == 5
    assert len(matches) == 1 and matches[0].record is not None
    assert solve.demand.served_demand_vph == 25000
    print(
        json.dumps(
            {
                "catalog": catalog,
                "related": related,
                "unique_1000": assignment,
                "iterations": solve.diagnostics.iterations,
                "gap": solve.diagnostics.relative_gap,
            }
        )
    )


if __name__ == "__main__":
    main()
