"""Run writing and local atomic visibility. Readers only consume sealed publications."""

from __future__ import annotations

import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Literal, Self
from uuid import uuid4

from sxm_mobility.experiments.artifact_schema import (
    EXPERIMENTS,
    GRAPH_SNAPSHOT,
    MANIFEST,
    ArtifactContractError,
    CodeProvenance,
    Experiment,
    FileInventory,
    RunManifest,
    required_files,
)
from sxm_mobility.experiments.repository import ArtifactRepository, RunRecord, safe_path
from sxm_mobility.network.bundle import FILES as GRAPH_FILES
from sxm_mobility.network.bundle import MANIFEST as GRAPH_MANIFEST
from sxm_mobility.network.bundle import GraphBundle, sha256_file

type PublicationStatus = Literal["staged", "running", "validating", "published", "failed"]

_TRANSITIONS: dict[PublicationStatus, set[PublicationStatus]] = {
    "staged": {"running", "failed"},
    "running": {"validating", "failed"},
    "validating": {"published", "failed"},
    "published": set(),
    "failed": set(),
}


def new_identity(experiment: Experiment, now: datetime) -> str:
    if now.utcoffset() is None:
        raise ValueError("Run identity requires a timezone-aware timestamp")
    now = now.astimezone(UTC)
    return f"{experiment}__{now.strftime('%Y%m%dT%H%M%S%fZ')}_{uuid4().hex}"


def collect_provenance(project_root: Path) -> CodeProvenance:
    revision = None
    dirty = None
    try:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=5,
        ).strip()
        dirty = bool(
            subprocess.check_output(
                ["git", "status", "--porcelain", "--untracked-files=normal"],
                cwd=project_root,
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=5,
            ).strip()
        )
    except (OSError, subprocess.SubprocessError):
        pass
    packages = {}
    for name in (
        "mobility-graph-lab",
        "networkx",
        "pandas",
        "pyarrow",
        "pydantic",
        "shapely",
        "osmnx",
    ):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    lockfile = project_root / "uv.lock"
    return CodeProvenance(
        revision=revision,
        dirty=dirty,
        lockfile_sha256=sha256_file(lockfile) if lockfile.is_file() else None,
        python=platform.python_version(),
        platform=platform.platform(),
        dependencies=packages,
    )


class RunPublication:
    """Own one private stage, then rename its validated artifact directory into place."""

    def __init__(
        self,
        repository: ArtifactRepository,
        experiment: Experiment,
        *,
        project_root: Path | None = None,
    ):
        if experiment not in EXPERIMENTS:
            raise ArtifactContractError(f"Unknown experiment type {experiment!r}")
        self.repository = repository
        self.experiment = experiment
        self.project_root = (
            project_root if project_root is not None else Path(__file__).resolve().parents[3]
        )
        self.created_at = datetime.now(UTC)
        self.run_id = new_identity(experiment, self.created_at)
        self.stage = safe_path(repository.staging_path, self.run_id)
        self.destination = safe_path(repository.runs_path, self.run_id)
        self.work = self.stage / "artifacts"
        self._status: PublicationStatus | None = None
        self._events: list[dict] = []

    @property
    def status(self) -> PublicationStatus | None:
        return self._status

    def _record(self, status: PublicationStatus, failure: dict | None = None) -> None:
        allowed = {"staged"} if self._status is None else _TRANSITIONS[self._status]
        if status not in allowed:
            raise ArtifactContractError(
                f"Invalid run lifecycle transition {self._status!r} → {status!r}"
            )
        event = {"status": status, "at": datetime.now(UTC).isoformat()}
        record = {
            "schema_version": 1,
            "run_id": self.run_id,
            "experiment": self.experiment,
            "status": status,
            "pid": os.getpid(),
            "events": [*self._events, event],
        }
        if failure is not None:
            record["failure"] = failure
        interim = self.stage / "lifecycle.tmp"
        interim.write_text(json.dumps(record, indent=2, allow_nan=False), encoding="utf-8")
        interim.replace(self.stage / "lifecycle.json")
        self._events.append(event)
        self._status = status

    def __enter__(self) -> Self:
        if self._status is not None:
            raise ArtifactContractError(f"Run {self.run_id} has already been started")
        self.repository.staging_path.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.destination.exists():
            raise FileExistsError(f"Published run identity already exists: {self.run_id}")
        try:
            self.stage.mkdir(mode=0o700)
        except FileExistsError as error:
            raise FileExistsError(f"Run identity is already staged: {self.run_id}") from error
        self._record("staged")
        try:
            self.work.mkdir()
            self._record("running")
            self.code = collect_provenance(self.project_root)
        except BaseException as error:
            self._fail(error)
            raise
        return self

    def capture_graph(self) -> GraphBundle:
        if self.status != "running" or self.experiment != "baseline":
            raise ArtifactContractError("Only a running baseline may capture a graph snapshot")
        source = self.repository.base_path
        target = self.work / GRAPH_SNAPSHOT
        target.mkdir()
        for name in (*GRAPH_FILES, GRAPH_MANIFEST):
            shutil.copyfile(safe_path(source, name), target / name)
        # Solve against the exact copy that will be published.
        return self.repository.graph_at(target)

    def publish(self, **fields) -> RunRecord:
        if self.status != "running":
            raise ArtifactContractError(
                f"Run {self.run_id} cannot publish from state {self.status!r}"
            )
        self._record("validating")
        inventory = {}
        for filename in sorted(required_files(self.experiment)):
            path = safe_path(self.work, filename)
            if not path.is_file():
                raise ArtifactContractError(f"Missing required artifact {filename}")
            inventory[filename] = FileInventory(
                sha256=sha256_file(path), size_bytes=path.stat().st_size
            )
        manifest = RunManifest(
            run_name=self.run_id,
            experiment=self.experiment,
            created_at=self.created_at,
            completed_at=datetime.now(UTC),
            artifacts=inventory,
            code=self.code,
            **fields,
        )
        (self.work / MANIFEST).write_text(manifest.model_dump_json(indent=2), encoding="utf-8")
        validated = self.repository.validate_staged(self.run_id, self.work)
        if self.destination.exists() or self.destination.is_symlink():
            raise FileExistsError(f"Published run identity already exists: {self.run_id}")
        self.work.rename(self.destination)
        # The sealed directory is authoritative once rename succeeds.
        try:
            self._record("published")
        except OSError:
            # Publication is complete even if the private journal could not be updated.
            pass
        finally:
            self._status = "published"
        return RunRecord(manifest, validated.manifest_sha256, self.destination)

    def _fail(self, error: BaseException) -> None:
        if self.status in {"staged", "running", "validating"}:
            try:
                self._record(
                    "failed",
                    {"phase": self.status, "type": type(error).__name__, "message": str(error)},
                )
            except OSError as journal_error:
                # Keep an interrupted stage visible even when storage cannot accept diagnostics.
                error.add_note(f"Could not persist run failure diagnostics: {journal_error}")

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if exc is not None:
            self._fail(exc)
        elif self.status != "published":
            error = ArtifactContractError(f"Run {self.run_id} exited without publishing")
            self._fail(error)
            raise error
