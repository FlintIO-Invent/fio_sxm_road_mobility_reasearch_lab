"""The versioned run envelope and Arrow schemas for persisted experiment results."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal, Self

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, model_validator

from sxm_mobility.network.bundle import FILES as GRAPH_FILES
from sxm_mobility.network.bundle import MANIFEST as GRAPH_MANIFEST

RUN_SCHEMA: Literal[2] = 2
ANALYSIS_SCHEMA = 1
SOLVER_VERSION = "static-bpr-msa-v1"
type Experiment = Literal["baseline", "scenarios", "demand_reduction", "bottleneck_bypass"]
BASELINE = "baseline"
SCENARIOS = "scenarios"
DEMAND = "demand_reduction"
BYPASS = "bottleneck_bypass"
EXPERIMENTS = (BASELINE, SCENARIOS, DEMAND, BYPASS)
OD = "od.parquet"
BASELINE_KPI = "results_baseline.parquet"
BOTTLENECKS = "baseline_bottlenecks.parquet"
EDGE_RESULTS = "edge_results.parquet"
CASES = "results_scenarios.parquet"
DETAILS = "scenario_details.parquet"
SWEEP = "results_solution_experiment_path.parquet"
BYPASS_CASES = "bottleneck_bypass_experiment_path.parquet"
BYPASS_GEOMETRY = "bottleneck_bypass_edge_experiment_path.parquet"
GRAPH_SNAPSHOT = "graph"
MANIFEST = "manifest.json"

RESULT_FILES = {
    BASELINE: (OD, BASELINE_KPI, BOTTLENECKS, EDGE_RESULTS),
    SCENARIOS: (OD, CASES, DETAILS),
    DEMAND: (SWEEP,),
    BYPASS: (BYPASS_CASES, BYPASS_GEOMETRY),
}

Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Rate = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class ArtifactContractError(ValueError):
    """An artifact cannot be consumed under its declared contract."""


class UnsupportedSchema(ArtifactContractError):
    """A file declares a version this reader cannot interpret."""


class FileInventory(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    sha256: Digest
    size_bytes: NonNegativeInt


class GraphInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    graph_id: Digest
    manifest_sha256: Digest
    schema_version: int
    crs: str
    source: dict
    construction: dict


class RunInputs(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    graph: GraphInput
    od_id: Digest
    parent_baseline_id: str | None = None
    parent_manifest_sha256: Digest | None = None


class CodeProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    revision: str | None
    dirty: bool | None
    lockfile_sha256: Digest | None
    python: str
    platform: str
    dependencies: dict[str, str]


class RunManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    schema_version: Literal[2] = RUN_SCHEMA
    run_name: str
    experiment: Experiment
    created_at: datetime
    completed_at: datetime
    publication_status: Literal["published"] = "published"
    place_query: str
    network_type: str
    od_mode: Literal["synthetic_weighted_total", "from_synthetic_baseline"]
    total_demand_vph: Rate
    n_pairs: NonNegativeInt
    msa_iters: int = Field(ge=1)
    bpr_alpha: Rate
    bpr_beta: Annotated[float, Field(gt=0, allow_inf_nan=False)]
    analysis: dict
    inputs: RunInputs
    code: CodeProvenance
    artifacts: dict[str, FileInventory]

    @model_validator(mode="after")
    def check_header(self) -> Self:
        if (
            self.created_at.utcoffset() != timedelta(0)
            or self.completed_at.utcoffset() != timedelta(0)
            or self.completed_at < self.created_at
        ):
            raise ValueError("Run timestamps must be ordered and explicitly UTC")
        baseline = self.experiment == BASELINE
        if baseline != (self.od_mode == "synthetic_weighted_total"):
            raise ValueError("OD mode is incompatible with the experiment")
        for value in (self.inputs.parent_baseline_id, self.inputs.parent_manifest_sha256):
            if baseline != (value is None):
                raise ValueError(
                    "Only comparison runs require a parent baseline and its manifest digest"
                )
        return self


def required_files(experiment: Experiment) -> set[str]:
    files = set(RESULT_FILES[experiment])
    if experiment == BASELINE:
        files.update(f"{GRAPH_SNAPSHOT}/{filename}" for filename in (*GRAPH_FILES, GRAPH_MANIFEST))
    return files


def _fields(names: str, dtype: pa.DataType, *, nullable: bool = False) -> list[pa.Field]:
    return [pa.field(name, dtype, nullable=nullable) for name in names.split()]


def _schema(*groups: list[pa.Field]) -> pa.Schema:
    return pa.schema([field for group in groups for field in group])


TEXT, INTEGER, FLOAT, BOOLEAN = pa.string(), pa.int64(), pa.float64(), pa.bool_()
_DEMAND = "requested_demand_vph served_demand_vph unserved_demand_vph"
AVG = "avg_travel_time_min avg_delay_min"
_LINK = _fields("u v key", INTEGER)
_BASELINE_FIELDS = _schema(
    _fields("place_query network_type solver_status average_population", TEXT),
    _fields("od_pairs nodes edges msa_iters", INTEGER),
    _fields(f"total_demand_vph bpr_alpha bpr_beta {_DEMAND} tstt delay relative_gap", FLOAT),
    _fields(AVG, FLOAT, nullable=True),
)
_CASE_FIELDS = _schema(
    _fields(
        "parent_baseline_id parent_graph_id reference_od_id reference_solver_status "
        "solver_config_json scenario_definition_json comparison_status warnings_json",
        TEXT,
    ),
    _fields(
        "reference_relative_gap reference_requested_demand_vph reference_served_demand_vph "
        "baseline_tstt baseline_delay",
        FLOAT,
    ),
    _fields(
        "scenario_graph_id scenario_od_id error solver_status unserved_od_json average_population",
        TEXT,
        nullable=True,
    ),
    _fields("converged", BOOLEAN, nullable=True),
    _fields(
        "iterations requested_rows served_rows unserved_rows zero_demand_rows same_node_rows",
        INTEGER,
        nullable=True,
    ),
    _fields(
        f"{_DEMAND} tstt delay {AVG} relative_gap system_cost_veh_seconds_per_hour "
        "shortest_path_cost_veh_seconds_per_hour max_node_residual_vph balance_tolerance_vph "
        "served_cohort_delta_tstt served_cohort_delta_delay delta_tstt delta_delay "
        "delay_improvement delay_improvement_pct",
        FLOAT,
        nullable=True,
    ),
)
TABLES = {
    BASELINE_KPI: _BASELINE_FIELDS,
    BOTTLENECKS: _schema(_LINK, _fields("flow capacity v_c delay", FLOAT)),
    EDGE_RESULTS: _schema(
        _LINK,
        _fields("closed", BOOLEAN),
        _fields("flow capacity tstt delay", FLOAT),
        _fields("v_c time_s freeflow_time_s", FLOAT, nullable=True),
    ),
    CASES: _schema(_fields("scenario_name scenario_type", TEXT), list(_CASE_FIELDS)),
    DETAILS: _schema(
        _fields("scenario_name scenario_type params_json comparison_status", TEXT),
        _fields("error", TEXT, nullable=True),
    ),
    SWEEP: _schema(
        _fields("reduction_pct factor", FLOAT),
        _fields(
            "total_demand_vph tstt_veh_hours delay_veh_hours delta_delay_veh_hours delta_avg_delay_min",
            FLOAT,
            nullable=True,
        ),
        list(_CASE_FIELDS),
    ),
    BYPASS_CASES: _schema(
        _fields("scenario_id status baseline_edge_name connector_name", TEXT),
        _fields("baseline_bottleneck_u baseline_bottleneck_v", INTEGER),
        _fields("connector_a connector_b", INTEGER, nullable=True),
        _fields("baseline_tstt_veh_hours baseline_delay_veh_hours", FLOAT),
        _fields(
            "connector_length_m connector_speed_kph connector_lanes scenario_tstt_veh_hours scenario_delay_veh_hours "
            "delta_tstt_veh_hours delta_delay_veh_hours improve_delay_veh_hours improve_delay_pct",
            FLOAT,
            nullable=True,
        ),
        list(_CASE_FIELDS),
    ),
    BYPASS_GEOMETRY: _schema(
        _LINK,
        _fields("baseline_bottleneck_u baseline_bottleneck_v", INTEGER),
        _fields(
            "scenario_id name connector_name baseline_edge_name highway geometry_wkt status", TEXT
        ),
        _fields("length lanes maxspeed capacity t0 time", FLOAT),
        _fields("improve_delay_veh_hours improve_delay_pct", FLOAT, nullable=True),
    ),
}


def _metadata(name: str) -> dict[bytes, bytes]:
    metadata = {b"sxm_run_schema": str(RUN_SCHEMA).encode(), b"sxm_artifact": name.encode()}
    if name == BYPASS_GEOMETRY:
        metadata[b"crs"] = b"EPSG:4326"
    return metadata


def write_table(path: Path, frame: pd.DataFrame) -> None:
    """Use the same typed schema for populated, all-null and empty tables."""
    name = path.name
    schema = TABLES[name]
    if set(schema.names) != set(frame.columns) or frame.columns.has_duplicates:
        raise ArtifactContractError(f"Invalid columns in {name}: expected {schema.names}")
    table = pa.Table.from_pandas(frame, schema=schema, preserve_index=False)
    pq.write_table(table.replace_schema_metadata(_metadata(name)), path)


def read_table(path: Path, *, data: bytes | None = None) -> pd.DataFrame:
    name = path.name
    table = pq.read_table(path if data is None else pa.BufferReader(data))
    if not table.schema.equals(TABLES[name]) or table.schema.metadata != _metadata(name):
        raise ArtifactContractError(f"Incompatible table schema or metadata in {name}")
    for field, column in zip(table.schema, table.columns, strict=True):
        if not field.nullable and column.null_count:
            raise ArtifactContractError(f"Required field {field.name} is null in {name}")
        if pa.types.is_floating(field.type):
            import pyarrow.compute as pc

            if pc.any(pc.invert(pc.is_finite(column))).as_py():
                raise ArtifactContractError(f"Nonfinite field {field.name} in {name}")
    return table.to_pandas()
