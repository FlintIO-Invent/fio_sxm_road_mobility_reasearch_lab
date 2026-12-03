"""Validation, reachability accounting and persisted graph identity for OD demand."""

from __future__ import annotations

import math
from dataclasses import dataclass
from numbers import Integral
from pathlib import Path

import networkx as nx
import pyarrow as pa
import pyarrow.parquet as pq

from sxm_mobility.assignment.bpr import finite_value
from sxm_mobility.network.bundle import json_fingerprint

type Node = int | str
type ODRow = tuple[Node, Node, float]


@dataclass(frozen=True)
class DemandIssue:
    row: int
    reason: str
    detail: str


class DemandInputError(ValueError):
    def __init__(self, issues: list[DemandIssue]):
        self.issues = tuple(issues)
        details = "; ".join(
            f"row {issue.row}: {issue.reason} ({issue.detail})" for issue in issues[:5]
        )
        super().__init__(f"Invalid OD input ({len(issues)} issues). {details}")


@dataclass(frozen=True)
class UnservedOD:
    row: int
    origin: Node
    destination: Node
    demand_vph: float
    reason: str = "unreachable"


@dataclass(frozen=True)
class DemandAccounting:
    requested_rows: int
    served_rows: int
    unserved_rows: int
    zero_demand_rows: int
    same_node_rows: int
    requested_demand_vph: float
    served_demand_vph: float
    unserved_demand_vph: float
    unserved: tuple[UnservedOD, ...]


def _node_valid(value: object) -> bool:
    return (
        isinstance(value, Integral)
        and not isinstance(value, bool)
        and -(2**63) <= int(value) < 2**63
    ) or (isinstance(value, str) and bool(value.strip()))


def validate_od(od, graph: nx.Graph | None = None, *, canonical_ids: bool = False) -> list[ODRow]:
    rows = []
    issues = []
    for index, row in enumerate(od):
        if not isinstance(row, (tuple, list)) or len(row) != 3:
            issues.append(
                DemandIssue(index, "invalid_row", "expected origin, destination and demand")
            )
            continue
        origin, destination, demand = row
        issue_count = len(issues)
        for node, endpoint in ((origin, "origin"), (destination, "destination")):
            if not _node_valid(node) or (
                canonical_ids and (not isinstance(node, Integral) or int(node) <= 0)
            ):
                issues.append(DemandIssue(index, f"invalid_{endpoint}", repr(node)))
            elif graph is not None and node not in graph:
                issues.append(DemandIssue(index, f"missing_{endpoint}", repr(node)))
        try:
            demand = finite_value(demand, "demand")
        except ValueError:
            issues.append(DemandIssue(index, "invalid_demand", repr(demand)))
        if len(issues) == issue_count:
            o = int(origin) if isinstance(origin, Integral) else origin
            d = int(destination) if isinstance(destination, Integral) else destination
            rows.append((o, d, float(demand)))
    if issues:
        raise DemandInputError(issues)
    try:
        math.fsum(row[2] for row in rows)
    except OverflowError as error:
        raise DemandInputError(
            [DemandIssue(-1, "invalid_total", "demand sum overflows")]
        ) from error
    return rows


def account_demand(
    graph: nx.Graph, routing: nx.DiGraph, od, *, allow_unserved: bool
) -> tuple[list[ODRow], DemandAccounting]:
    rows = validate_od(od, graph)
    components = nx.condensation(routing)
    component_of = components.graph["mapping"]
    reachable: dict[int, set[int]] = {}
    served = []
    unserved = []
    for index, (origin, destination, demand) in enumerate(rows):
        source, target = component_of[origin], component_of[destination]
        if demand > 0 and source != target:
            if source not in reachable:
                reachable[source] = nx.descendants(components, source)
            if target not in reachable[source]:
                unserved.append(UnservedOD(index, origin, destination, demand))
                continue
        served.append((origin, destination, demand))

    if unserved and not allow_unserved:
        first = unserved[0]
        raise ValueError(
            f"Baseline cannot route {len(unserved)} OD rows "
            f"({math.fsum(row.demand_vph for row in unserved):.12g} veh/h). "
            f"First unreachable pair is OD row {first.row} ({first.origin} -> {first.destination}). "
            "Check directed connectivity or use compatible demand."
        )
    totals = DemandAccounting(
        requested_rows=len(rows),
        served_rows=len(served),
        unserved_rows=len(unserved),
        zero_demand_rows=sum(q == 0 for _, _, q in rows),
        same_node_rows=sum(o == d for o, d, _ in rows),
        requested_demand_vph=math.fsum(row[2] for row in rows),
        served_demand_vph=math.fsum(row[2] for row in served),
        unserved_demand_vph=math.fsum(row.demand_vph for row in unserved),
        unserved=tuple(unserved),
    )
    if not math.isclose(
        totals.requested_demand_vph,
        totals.served_demand_vph + totals.unserved_demand_vph,
        rel_tol=1e-12,
    ):
        raise ArithmeticError("Requested demand differs from served plus unserved demand")
    return served, totals


def od_fingerprint(rows: list[ODRow], graph_id: str) -> str:
    return json_fingerprint({"graph_id": graph_id, "rows": rows, "schema_version": 1})


def write_bound_od(path: Path, graph: nx.Graph, graph_id: str, od) -> str:
    rows = validate_od(od, graph, canonical_ids=True)
    identity = od_fingerprint(rows, graph_id)
    schema = pa.schema(
        [("origin", pa.int64()), ("destination", pa.int64()), ("demand", pa.float64())],
        metadata={
            b"graph_id": graph_id.encode(),
            b"od_id": identity.encode(),
            b"od_schema_version": b"1",
        },
    )
    records = [dict(zip(schema.names, row, strict=True)) for row in rows]
    pq.write_table(pa.Table.from_pylist(records, schema=schema), path)
    return identity


def read_bound_od(
    path: Path, graph: nx.Graph, graph_id: str, *, data: bytes | None = None
) -> tuple[list[ODRow], str]:
    table = pq.read_table(path if data is None else pa.BufferReader(data))
    metadata = table.schema.metadata or {}
    if metadata.get(b"od_schema_version") != b"1" or metadata.get(b"graph_id") != graph_id.encode():
        raise ValueError(f"OD graph identity or schema mismatch in {path}")
    if table.column_names != ["origin", "destination", "demand"] or table.schema.types != [
        pa.int64(),
        pa.int64(),
        pa.float64(),
    ]:
        raise ValueError(f"Incompatible OD column types in {path}")
    rows = validate_od(
        [tuple(record.values()) for record in table.to_pylist()], graph, canonical_ids=True
    )
    identity = od_fingerprint(rows, graph_id)
    if metadata.get(b"od_id") != identity.encode():
        raise ValueError(f"OD fingerprint mismatch in {path}")
    return rows, identity
