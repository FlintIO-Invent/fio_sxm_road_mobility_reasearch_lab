from __future__ import annotations

import math
import random
from collections.abc import Hashable
from itertools import accumulate
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd

from sxm_mobility.demand.contract import ODRow, validate_od

_HIGHWAY_WEIGHT = {
    "motorway": 5.0,
    "trunk": 4.0,
    "primary": 3.0,
    "secondary": 2.0,
    "tertiary": 1.5,
    "residential": 1.0,
    "service": 0.6,
}


def scale_od(od: list[tuple[Any, Any, float]], factor: float) -> list[tuple[Any, Any, float]]:
    """Scale OD demands by a constant factor (e.g. 0.85 for 15% reduction)."""
    if not math.isfinite(factor) or factor < 0:
        raise ValueError("factor must be finite and >= 0")
    return [(o, d, float(q) * factor) for o, d, q in od]


def _edge_importance(data: dict) -> float:
    hw = data.get("highway_modeled", data.get("highway", "residential"))
    if isinstance(hw, list) and hw:
        hw = min(hw)
    return float(_HIGHWAY_WEIGHT.get(str(hw), 1.0))


def node_weights_from_graph(G: nx.MultiDiGraph) -> dict[Hashable, float]:
    """Compute a simple 'importance' weight per node.

    Higher weights for nodes connected to higher-class roads (primary/secondary, etc.).
    This makes OD origins/destinations more likely on main corridors.
    """
    w: dict[Hashable, float] = {}
    for n in G.nodes:
        links = (*G.in_edges(n, keys=True, data=True), *G.out_edges(n, keys=True, data=True))
        w[n] = 1.0 + math.fsum(_edge_importance(data) for _, _, _, data in links)
    return w


def generate_od_weighted_total(
    G: nx.MultiDiGraph,
    n_pairs: int = 250,
    total_demand_vph: float = 8000.0,
    seed: int = 42,
    weights: dict[Hashable, float] | None = None,
) -> list[ODRow]:
    """Generate weighted OD pairs and scale demand to a fixed total.

    - Samples O and D from G.nodes using node weights (defaults to graph-derived weights).
    - Ensures O != D.
    - Draws random positive "raw" demands and rescales them so sum(demand) == total_demand_vph.
    """
    if isinstance(n_pairs, bool) or not isinstance(n_pairs, int) or n_pairs < 0:
        raise ValueError("n_pairs must be a nonnegative integer")
    if not math.isfinite(total_demand_vph) or total_demand_vph < 0:
        raise ValueError("total_demand_vph must be finite and >= 0")
    if not n_pairs:
        if total_demand_vph:
            raise ValueError("Positive demand requires at least one OD row")
        return []

    nodes = sorted(G.nodes, key=lambda node: (type(node).__name__, node))
    if len(nodes) < 2:
        raise ValueError("G must contain at least 2 nodes to generate OD pairs")

    rng = random.Random(seed)
    weights = node_weights_from_graph(G) if weights is None else weights
    probabilities = [float(weights.get(node, 1.0)) for node in nodes]
    if (
        any(not math.isfinite(weight) or weight < 0 for weight in probabilities)
        or sum(weight > 0 for weight in probabilities) < 2
    ):
        raise ValueError(
            "OD sampling needs finite nonnegative weights and at least two positive nodes"
        )
    cumulative = list(accumulate(probabilities))
    if (
        not math.isfinite(cumulative[-1])
        or sum(x > y for x, y in zip(cumulative, [0.0, *cumulative[:-1]], strict=True)) < 2
    ):
        raise ValueError("OD sampling weights are numerically degenerate")

    od_pairs = []
    raw_demands = []
    for _ in range(n_pairs):
        origin, destination = rng.choices(nodes, cum_weights=cumulative, k=2)
        for _ in range(16):
            if destination != origin:
                break
            destination = rng.choices(nodes, cum_weights=cumulative, k=1)[0]
        if destination == origin:
            alternatives = [
                (node, weight)
                for node, weight in zip(nodes, probabilities, strict=True)
                if node != origin
            ]
            remaining_nodes, remaining_weights = zip(*alternatives, strict=True)
            destination = rng.choices(remaining_nodes, weights=remaining_weights, k=1)[0]
        od_pairs.append((origin, destination))
        raw_demands.append(rng.random() + 1e-6)

    raw_total = math.fsum(raw_demands)
    return validate_od(
        [
            (o, d, total_demand_vph * (weight / raw_total))
            for (o, d), weight in zip(od_pairs, raw_demands, strict=True)
        ],
        G,
    )


def save_od_parquet(od: list[tuple[Hashable, Hashable, float]], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(od, columns=["origin", "destination", "demand"])
    # Keep numeric IDs for computation; for UI you can cast to string later.
    df.to_parquet(path, index=False)


def load_od_parquet(path: str | Path) -> list[tuple[int, int, float]]:
    """Load OD parquet and coerce ids to Python ints.

    This matters because pandas/arrow may return numpy/int64 values whose hashing can
    differ from Python ints. Converting to `int(...)` ensures membership checks like
    `o in G` work reliably.
    """
    df = pd.read_parquet(path)
    od: list[tuple[int, int, float]] = []
    for o, d, dem in df[["origin", "destination", "demand"]].itertuples(index=False, name=None):
        od.append((int(o), int(d), float(dem)))
    return od
