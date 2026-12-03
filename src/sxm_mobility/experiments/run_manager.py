"""Existing path helpers for explicit callers. Use ArtifactRepository for discovery."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sxm_mobility.config import settings
from sxm_mobility.experiments.artifact_schema import (
    BASELINE_KPI,
    BOTTLENECKS,
    BYPASS_CASES,
    BYPASS_GEOMETRY,
    CASES,
    DETAILS,
    MANIFEST,
    OD,
    SWEEP,
)
from sxm_mobility.experiments.repository import ArtifactRepository


def processed_dir() -> Path:
    return ArtifactRepository(settings.data_dir).runs_path.parent


def base_dir() -> Path:
    return ArtifactRepository(settings.data_dir).base_path


def runs_dir() -> Path:
    return ArtifactRepository(settings.data_dir).runs_path


def read_manifest(run_path: Path) -> dict[str, Any]:
    """Raw historical access for an explicitly chosen, trusted filesystem path."""
    return json.loads((run_path / MANIFEST).read_text(encoding="utf-8"))


def list_runs(experiment: str | None = None) -> list[Path]:
    return [record.path for record in ArtifactRepository(settings.data_dir).published(experiment)]


def latest_run(experiment: str | None = None) -> Path | None:
    runs = list_runs(experiment)
    return runs[0] if runs else None


def od_path(run_path: Path) -> Path:
    return run_path / OD


def baseline_kpi_path(run_path: Path) -> Path:
    return run_path / BASELINE_KPI


def baseline_bottlenecks_path(run_path: Path) -> Path:
    return run_path / BOTTLENECKS


def scenarios_path(run_path: Path) -> Path:
    return run_path / CASES


def scenario_details_path(run_path: Path) -> Path:
    return run_path / DETAILS


def solution_experiment_path(run_path: Path) -> Path:
    return run_path / SWEEP


def bottleneck_bypass_experiment_path(run_path: Path) -> Path:
    return run_path / BYPASS_CASES


def bottleneck_bypass_edge_experiment_path(run_path: Path) -> Path:
    return run_path / BYPASS_GEOMETRY
