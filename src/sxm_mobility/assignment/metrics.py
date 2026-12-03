from __future__ import annotations

import math
from typing import Any, Literal, TypedDict

import networkx as nx

from sxm_mobility.assignment.msa import AssignmentResult


def total_system_travel_time(G: nx.MultiDiGraph) -> float:
    """Sum flow × link time in vehicle-hours per model hour."""
    return (
        math.fsum(
            float(d.get("flow", 0)) * float(d.get("time", 0))
            for *_, d in G.edges(keys=True, data=True)
            if not d.get("closed", False)
        )
        / 3600
    )


def total_delay(G: nx.MultiDiGraph) -> float:
    """Sum flow × excess over free-flow time in vehicle-hours per model hour."""
    return (
        math.fsum(
            float(d.get("flow", 0))
            * (float(d.get("time", 0)) - float(d.get("t0", d.get("time", 0))))
            for *_, d in G.edges(keys=True, data=True)
            if not d.get("closed", False)
        )
        / 3600
    )


def edge_metrics(graph: nx.MultiDiGraph) -> list[dict[str, Any]]:
    rows = []
    for u, v, key, data in graph.edges(keys=True, data=True):
        flow = float(data.get("flow", 0))
        closed = bool(data.get("closed", False))
        capacity = data.get("capacity")
        time = None if closed else data.get("time")
        t0 = data.get("t0", time)
        rows.append(
            {
                "u": u,
                "v": v,
                "key": int(key),
                "closed": closed,
                "flow": flow,
                "capacity": capacity,
                "v_c": (
                    flow / capacity
                    if not closed and capacity is not None and capacity > 0
                    else None
                ),
                "time_s": time,
                "freeflow_time_s": t0,
                "tstt": flow * time / 3600 if time is not None else 0.0,
                "delay": flow * (time - t0) / 3600 if time is not None else 0.0,
            }
        )
    return rows


def top_bottlenecks(G: nx.MultiDiGraph, n: int = 20) -> list[dict[str, Any]]:
    """Rank active edges by link delay and then volume/capacity."""
    if type(n) is not int or n < 0:
        raise ValueError("n must be a nonnegative integer")
    rows = [row for row in edge_metrics(G) if not row["closed"] and row["v_c"] is not None]
    rows.sort(key=lambda r: (-r["delay"], -r["v_c"], str(r["u"]), str(r["v"]), r["key"]))
    keys = ("u", "v", "key", "flow", "capacity", "v_c", "delay")
    return [{key: row[key] for key in keys} for row in rows[:n]]


class AssignmentKPIs(TypedDict):
    requested_demand_vph: float
    served_demand_vph: float
    unserved_demand_vph: float
    tstt: float
    delay: float
    avg_travel_time_min: float | None
    avg_delay_min: float | None
    average_population: Literal["served_demand"]


def assignment_kpis(result: AssignmentResult) -> AssignmentKPIs:
    """Average over served demand. Use nulls when there is no served demand."""
    tstt, delay = total_system_travel_time(result.graph), total_delay(result.graph)
    served = result.demand.served_demand_vph
    return {
        "requested_demand_vph": result.demand.requested_demand_vph,
        "served_demand_vph": served,
        "unserved_demand_vph": result.demand.unserved_demand_vph,
        "tstt": tstt,
        "delay": delay,
        "avg_travel_time_min": tstt / served * 60 if served else None,
        "avg_delay_min": delay / served * 60 if served else None,
        "average_population": "served_demand",
    }
