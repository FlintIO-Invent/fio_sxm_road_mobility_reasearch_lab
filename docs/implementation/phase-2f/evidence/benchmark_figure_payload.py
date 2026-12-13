"""Compare a lossless transport representation without changing the dashboard."""

import argparse
import gzip
import json
from pathlib import Path
from time import perf_counter, process_time

from apps.components import network_figure, prepare_network

from sxm_mobility.experiments.artifact_schema import BOTTLENECKS
from sxm_mobility.experiments.repository import ArtifactRepository


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fixture", type=Path)
    arguments = parser.parse_args()
    store = ArtifactRepository(arguments.fixture)
    baseline = next(
        record
        for record in store.published("baseline")
        if record.manifest.total_demand_vph == 25000
    )
    geometry = prepare_network(
        store.graph_edges(baseline), store.table(baseline, BOTTLENECKS), top_n=15
    )
    results = {}
    for engine in ("Local map", "MapLibre"):
        figure = (
            network_figure(geometry) if engine == "Local map" else network_figure(geometry, engine)
        )
        payload = figure.to_json().encode()
        samples = []
        for _ in range(5):
            wall, cpu = perf_counter(), process_time()
            compressed = gzip.compress(payload, compresslevel=6, mtime=0)
            samples.append({"wall_s": perf_counter() - wall, "cpu_s": process_time() - cpu})
            assert gzip.decompress(compressed) == payload
        results[engine] = {
            "raw_bytes": len(payload),
            "gzip_bytes": len(compressed),
            "lossless": True,
            "samples": samples,
        }
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
