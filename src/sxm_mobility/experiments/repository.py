"""Filesystem reader shared by experiment commands and presentation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from xml.etree.ElementTree import ParseError

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from shapely.errors import ShapelyError

from sxm_mobility.demand.contract import ODRow, read_bound_od
from sxm_mobility.experiments.artifact_schema import (
    BASELINE,
    EXPERIMENTS,
    GRAPH_SNAPSHOT,
    MANIFEST,
    OD,
    RESULT_FILES,
    RUN_SCHEMA,
    SCENARIOS,
    TABLES,
    ArtifactContractError,
    GraphInput,
    RunManifest,
    UnsupportedSchema,
    read_table,
    required_files,
)
from sxm_mobility.experiments.artifact_validation import (
    require,
    validate_baseline,
    validate_cases,
    validate_solver,
)
from sxm_mobility.io.local_files import read_regular_file
from sxm_mobility.network.bundle import FILES as GRAPH_FILES
from sxm_mobility.network.bundle import MANIFEST as GRAPH_MANIFEST
from sxm_mobility.network.bundle import GraphBundle, load_graph_bundle, sha256_file

_EXPERIMENT_PREFIX = "|".join(EXPERIMENTS)
_VALID_ID = re.compile(rf"(?:{_EXPERIMENT_PREFIX})__[A-Za-z0-9_-]{{1,125}}")
_CURRENT_ID = re.compile(rf"(?:{_EXPERIMENT_PREFIX})__\d{{8}}T\d{{12}}Z_[a-f0-9]{{32}}")
_READ_ERRORS = (
    OSError,
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    ArithmeticError,
    ParseError,
    ShapelyError,
)


class ArtifactStatus(StrEnum):
    PUBLISHED = "published"
    LEGACY = "legacy"
    INCOMPLETE = "incomplete"
    FAILED = "failed"
    INVALID = "invalid"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class RunRecord:
    manifest: RunManifest
    manifest_sha256: str
    path: Path

    @property
    def run_id(self) -> str:
        return self.manifest.run_name


type BaselineInputs = tuple[RunRecord, GraphBundle, list[ODRow]]
type BaselineData = tuple[GraphBundle, list[ODRow]]


@dataclass(frozen=True)
class ArtifactEntry:
    run_id: str
    experiment: str
    status: ArtifactStatus
    diagnostic: str = ""
    record: RunRecord | None = None


def checked_id(value: str) -> str:
    if not isinstance(value, str) or not _VALID_ID.fullmatch(value):
        raise ArtifactContractError(f"Invalid artifact identifier {value!r}")
    return value


def safe_path(root: Path, relative: str) -> Path:
    """Only follow plain relative paths beneath this repository. Reject nested symlinks."""
    parts = relative.split("/")
    if any(
        not part or part in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
        for part in parts
    ):
        raise ArtifactContractError(f"Invalid artifact path {relative!r}")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise ArtifactContractError(f"Artifact path contains a symlink: {path}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ArtifactContractError(f"Artifact path escapes its repository: {relative!r}")
    return path


def describe_graph(bundle: GraphBundle) -> GraphInput:
    return GraphInput(
        graph_id=bundle.graph_id,
        manifest_sha256=bundle.manifest_sha256,
        schema_version=bundle.metadata["schema_version"],
        crs=bundle.metadata["crs"],
        source=bundle.metadata.get("source", {}),
        construction=bundle.metadata["construction"],
    )


class ArtifactRepository:
    """An explicit local data root. Normal discovery only returns validated sealed runs."""

    def __init__(self, data_root: Path | str):
        self.data_root = Path(data_root).resolve()

    @property
    def runs_path(self) -> Path:
        return safe_path(self.data_root, "processed/runs")

    @property
    def staging_path(self) -> Path:
        return safe_path(self.runs_path, ".staging")

    @property
    def base_path(self) -> Path:
        return safe_path(self.data_root, "processed/base")

    def graph_at(self, path: Path, *, expected_manifest: str | None = None) -> GraphBundle:
        try:
            relative = path.relative_to(self.data_root)
            path = safe_path(self.data_root, relative.as_posix())
            for filename in (*GRAPH_FILES, GRAPH_MANIFEST):
                safe_path(path, filename)
            return load_graph_bundle(path, expected_manifest=expected_manifest)
        except _READ_ERRORS as error:
            raise ArtifactContractError(f"Invalid graph bundle at {path}: {error}") from error

    def graph_for(self, baseline: RunRecord) -> GraphBundle:
        require(
            baseline.manifest.experiment == BASELINE, "Graph access requires a baseline reference"
        )
        self._check_record(baseline)
        for name in baseline.manifest.artifacts:
            if name.startswith(f"{GRAPH_SNAPSHOT}/"):
                self._verified_bytes(baseline, name)
        path = safe_path(baseline.path, GRAPH_SNAPSHOT)
        graph = self.graph_at(
            path, expected_manifest=baseline.manifest.inputs.graph.manifest_sha256
        )
        require(
            describe_graph(graph) == baseline.manifest.inputs.graph,
            "Baseline graph snapshot identity mismatch",
        )
        return graph

    def demand_for(
        self, baseline: RunRecord, graph: GraphBundle | None = None
    ) -> tuple[list[ODRow], str]:
        require(
            baseline.manifest.experiment == BASELINE, "Demand access requires a baseline reference"
        )
        self._check_record(baseline)
        graph = graph if graph is not None else self.graph_for(baseline)
        require(
            graph.graph_id == baseline.manifest.inputs.graph.graph_id,
            "Baseline graph identity mismatch",
        )
        rows, od_id = self._read_demand(baseline, graph)
        require(od_id == baseline.manifest.inputs.od_id, "Baseline OD identity mismatch")
        return rows, od_id

    def _check_record(self, record: RunRecord) -> None:
        require(
            record.path == safe_path(self.runs_path, checked_id(record.run_id)),
            "Artifact record is outside the published repository",
        )
        require(
            sha256_file(safe_path(record.path, MANIFEST)) == record.manifest_sha256,
            f"Manifest changed after validation for {record.run_id}",
        )

    def _verified_bytes(self, record: RunRecord, name: str) -> bytes:
        path = safe_path(record.path, name)
        try:
            data = read_regular_file(path)
        except FileNotFoundError as error:
            raise ArtifactContractError(f"Missing required artifact {name}") from error
        entry = record.manifest.artifacts[name]
        if len(data) != entry.size_bytes or hashlib.sha256(data).hexdigest() != entry.sha256:
            raise ArtifactContractError(f"Checksum or size mismatch for {name}")
        return data

    def _read_demand(
        self, record: RunRecord, graph: GraphBundle, *, verified: bytes | None = None
    ) -> tuple[list[ODRow], str]:
        return read_bound_od(
            record.path / OD,
            graph.graph,
            graph.graph_id,
            data=self._verified_bytes(record, OD) if verified is None else verified,
        )

    def table(self, record: RunRecord, name: str) -> pd.DataFrame:
        try:
            self._check_record(record)
            if name not in TABLES or name not in record.manifest.artifacts:
                raise ArtifactContractError(f"{name!r} is not a result table for {record.run_id}")
            return read_table(record.path / name, data=self._verified_bytes(record, name))
        except _READ_ERRORS as error:
            raise ArtifactContractError(f"{record.run_id}: {error}") from error

    def graph_edges(self, baseline: RunRecord) -> pd.DataFrame:
        self.graph_for(baseline)
        return self._graph_frame(baseline, "edges.parquet")

    def graph_nodes(self, baseline: RunRecord) -> pd.DataFrame:
        self.graph_for(baseline)
        return self._graph_frame(baseline, "nodes.parquet")

    def graph_frames(self, baseline: RunRecord) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Read nodes and edges after a single graph snapshot validation."""
        self.graph_for(baseline)
        return self._graph_frame(baseline, "nodes.parquet"), self._graph_frame(
            baseline, "edges.parquet"
        )

    def _graph_frame(self, baseline: RunRecord, name: str) -> pd.DataFrame:
        data = self._verified_bytes(baseline, f"{GRAPH_SNAPSHOT}/{name}")
        return pq.read_table(pa.BufferReader(data)).to_pandas()

    def _validate(
        self,
        path: Path,
        run_id: str,
        *,
        parent_data: BaselineInputs | None = None,
    ) -> tuple[RunRecord, BaselineData | None]:
        manifest_path = safe_path(path, MANIFEST)
        raw = read_regular_file(manifest_path)
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ArtifactContractError("Run manifest must be a JSON object")
        if (
            type(payload.get("schema_version")) is not int
            or payload["schema_version"] != RUN_SCHEMA
        ):
            raise UnsupportedSchema(
                f"Unsupported publication schema {payload.get('schema_version')!r}"
            )
        manifest = RunManifest.model_validate_json(raw)
        require(
            _CURRENT_ID.fullmatch(run_id) is not None
            and run_id == manifest.run_name
            and run_id.split("__")[0] == manifest.experiment,
            "Run identity or experiment does not match its folder",
        )
        require(
            run_id.split("__", 1)[1].split("_", 1)[0]
            == manifest.created_at.strftime("%Y%m%dT%H%M%S%fZ"),
            "Run identifier and creation timestamp disagree",
        )
        require(
            set(manifest.artifacts) == required_files(manifest.experiment),
            "Manifest inventory is missing required files or contains unknown paths",
        )
        actual = {
            file.relative_to(path).as_posix()
            for file in path.rglob("*")
            if file.is_file() or file.is_symlink()
        }
        require(
            actual == {*manifest.artifacts, MANIFEST},
            "Run output set differs from manifest inventory",
        )
        record = RunRecord(manifest, hashlib.sha256(raw).hexdigest(), path)
        tables = {}
        od_bytes = None
        for name in manifest.artifacts:
            data = self._verified_bytes(record, name)
            if name in TABLES:
                tables[name] = read_table(path / name, data=data)
            if name == OD:
                od_bytes = data
        if (
            type(manifest.inputs.graph.schema_version) is not int
            or manifest.inputs.graph.schema_version != 1
            or manifest.analysis.get("schema_version") != 1
        ):
            raise UnsupportedSchema("Unsupported analytical or graph schema in run manifest")
        validate_solver(manifest)
        if manifest.experiment == BASELINE:
            graph_path = safe_path(path, GRAPH_SNAPSHOT)
            graph = self.graph_at(
                graph_path, expected_manifest=manifest.inputs.graph.manifest_sha256
            )
            require(
                describe_graph(graph) == manifest.inputs.graph,
                "Baseline graph snapshot provenance mismatch",
            )
            od, od_id = self._read_demand(record, graph, verified=od_bytes)
            require(od_id == manifest.inputs.od_id, "Baseline OD identity mismatch")
            validate_baseline(manifest, tables, graph, od)
            return record, (graph, od)
        parent_id = checked_id(manifest.inputs.parent_baseline_id or "")
        require(parent_id.startswith("baseline__"), "Comparison parent must be a baseline")
        if parent_data is None:
            parent_data = self._load_baseline(parent_id)
        parent, graph, od = parent_data
        require(
            parent.run_id == parent_id
            and parent.manifest_sha256 == manifest.inputs.parent_manifest_sha256,
            "Parent baseline is missing or its manifest digest changed",
        )
        if manifest.experiment == SCENARIOS:
            _, od_id = self._read_demand(record, graph, verified=od_bytes)
            require(
                od_id == parent.manifest.inputs.od_id,
                "Generic scenario batch OD differs from its baseline",
            )
        validate_cases(manifest, tables, parent.manifest, od, graph)
        return record, None

    def validate_staged(self, run_id: str, path: Path) -> RunRecord:
        expected = safe_path(self.staging_path, f"{checked_id(run_id)}/artifacts")
        require(path == expected, "Publication stage is outside the repository")
        return self._validate(path, run_id)[0]

    def load(self, run_id: str) -> RunRecord:
        return self._load(run_id)[0]

    def _load(self, run_id: str) -> tuple[RunRecord, BaselineData | None]:
        try:
            path = safe_path(self.runs_path, checked_id(run_id))
            return self._validate(path, run_id)
        except UnsupportedSchema:
            raise
        except _READ_ERRORS as error:
            raise ArtifactContractError(f"{run_id}: {error}") from error

    def _load_baseline(self, run_id: str) -> BaselineInputs:
        record, inputs = self._load(run_id)
        if inputs is None:
            raise ArtifactContractError("Selected run must be a baseline")
        graph, od = inputs
        return record, graph, od

    def baseline_inputs(self, run_id: str | None = None) -> BaselineInputs:
        """Validate and read the selected baseline in one operation."""
        if run_id is not None:
            return self._load_baseline(run_id)
        # Validated IDs encode the full UTC creation timestamp used for ordering.
        for path in self._paths(BASELINE):
            try:
                return self._load_baseline(path.name)
            except ArtifactContractError:
                continue
        raise ArtifactContractError("Publish a Phase 2B baseline or set SXM_BASELINE_RUN.")

    def _classify(self, path: Path, parent_data=None) -> ArtifactEntry:
        run_id = checked_id(path.name)
        experiment = run_id.split("__")[0]

        def entry(status, reason=""):
            return ArtifactEntry(run_id, experiment, status, reason)

        try:
            manifest_path = safe_path(safe_path(self.runs_path, run_id), MANIFEST)
            if not manifest_path.is_file():
                return entry(ArtifactStatus.INCOMPLETE, "Missing publication manifest")
            manifest = json.loads(read_regular_file(manifest_path))
            if not isinstance(manifest, dict):
                return entry(ArtifactStatus.INVALID, "Manifest must be a JSON object")
            if "schema_version" not in manifest:
                if _CURRENT_ID.fullmatch(run_id):
                    return entry(
                        ArtifactStatus.INVALID, "Current run is missing its publication schema"
                    )
                if manifest.get("run_name") != run_id or manifest.get("experiment") != experiment:
                    return entry(ArtifactStatus.INVALID, "Unversioned manifest identity mismatch")
                files = set(RESULT_FILES[experiment])
                if experiment == BASELINE and not manifest.get("analysis"):
                    files.discard("edge_results.parquet")
                for filename in files:
                    legacy_file = safe_path(path, filename)
                    if not legacy_file.is_file():
                        return entry(ArtifactStatus.INCOMPLETE, f"Missing {filename}")
                    pq.read_metadata(legacy_file)
                return entry(
                    ArtifactStatus.LEGACY,
                    "Historical/unsealed run. Publication and lineage are unverifiable.",
                )
            record, _ = self._validate(path, run_id, parent_data=parent_data)
            return ArtifactEntry(run_id, experiment, ArtifactStatus.PUBLISHED, record=record)
        except UnsupportedSchema as error:
            return entry(ArtifactStatus.UNSUPPORTED, str(error))
        except _READ_ERRORS as error:
            return entry(ArtifactStatus.INVALID, str(error))

    def _paths(self, experiment: str | None = None) -> list[Path]:
        if experiment is not None and experiment not in EXPERIMENTS:
            raise ArtifactContractError(f"Unknown experiment type {experiment!r}")
        path = self.runs_path
        if not path.exists():
            return []
        return sorted(
            (
                p
                for p in path.iterdir()
                if _VALID_ID.fullmatch(p.name)
                and (p.is_dir() or p.is_symlink())
                and (experiment is None or p.name.startswith(f"{experiment}__"))
            ),
            key=lambda p: p.name,
            reverse=True,
        )

    def inspect(self, experiment: str | None = None) -> list[ArtifactEntry]:
        return [self._classify(path) for path in self._paths(experiment)]

    def published(self, experiment: str | None = None) -> list[RunRecord]:
        records = [entry.record for entry in self.inspect(experiment) if entry.record is not None]
        return sorted(
            records, key=lambda record: (record.manifest.created_at, record.run_id), reverse=True
        )

    def related(self, baseline: RunRecord, experiment: str) -> list[ArtifactEntry]:
        """Only inspect runs explicitly referring to this parent. Preserve diagnostics for those runs."""
        graph = self.graph_for(baseline)
        od, _ = self.demand_for(baseline, graph)
        parent_data = (baseline, graph, od)
        entries = []
        for path in self._paths(experiment):
            try:
                manifest = json.loads(
                    read_regular_file(safe_path(safe_path(self.runs_path, path.name), MANIFEST))
                )
                if manifest["inputs"]["parent_baseline_id"] != baseline.run_id:
                    continue
            except _READ_ERRORS:
                continue
            entries.append(self._classify(path, parent_data))
        return entries

    def unpublished(self) -> list[ArtifactEntry]:
        """Inspect private work and failure journals without treating them as results."""
        root = self.staging_path
        if not root.exists():
            return []
        records = []
        for stage in sorted(root.iterdir()):
            if not _CURRENT_ID.fullmatch(stage.name) or stage.is_symlink() or not stage.is_dir():
                continue
            if (self.runs_path / stage.name / MANIFEST).is_file():
                continue  # A process may have stopped after its successful rename.
            try:
                journal = json.loads(read_regular_file(safe_path(stage, "lifecycle.json")))
                failed = journal["status"] == "failed"
                message = journal.get("failure", {}).get("message", journal["status"])
            except _READ_ERRORS:
                failed, message = False, "Unsealed stage with no readable lifecycle journal"
            records.append(
                ArtifactEntry(
                    stage.name,
                    stage.name.split("__")[0],
                    ArtifactStatus.FAILED if failed else ArtifactStatus.INCOMPLETE,
                    message,
                )
            )
        return records
