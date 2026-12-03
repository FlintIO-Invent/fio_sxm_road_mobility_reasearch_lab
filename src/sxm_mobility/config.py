from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import (
    Field,
    FiniteFloat,
    NonNegativeInt,
    PositiveInt,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

type Fraction = Annotated[FiniteFloat, Field(ge=0, le=1)]
type Nonnegative = Annotated[FiniteFloat, Field(ge=0)]
type Positive = Annotated[FiniteFloat, Field(gt=0)]


class Settings(BaseSettings):
    """Engine settings loaded from the process environment using the SXM_ prefix."""

    model_config = SettingsConfigDict(env_prefix="SXM_", extra="ignore")

    project_root: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[2])
    data_dir: Path = Field(default_factory=lambda fields: fields["project_root"] / "data")

    # Canonical graph construction. The pinned builder also checks place and mode.
    place_query: str = "Sint Maarten"
    network_type: str = "drive"
    default_speed_kph: Positive = 40.0
    default_capacity_vph_per_lane: Positive = 900.0

    od_mode: Literal["weighted_total"] = "weighted_total"
    od_n_pairs: NonNegativeInt = 250
    od_total_demand_vph: Nonnegative = 25000.0
    od_seed: NonNegativeInt = 42
    od_factor: Fraction = 1.0
    demand_reductions: tuple[Fraction, ...] = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)

    bpr_alpha: Nonnegative = 0.15
    bpr_beta: Positive = 4.0
    msa_iters: PositiveInt = 30
    msa_tolerance: Annotated[FiniteFloat, Field(ge=0, lt=1)] = 0.01
    msa_fixed_iterations: bool = False

    baseline_run: Annotated[str, Field(pattern=r"^baseline__[A-Za-z0-9_-]{1,125}$")] | None = None
    scenarios_enabled: bool = True
    scenarios_json: str | None = None
    scenarios_cap_top_k: NonNegativeInt = 5
    scenarios_cap_pct: Nonnegative = 0.25
    scenarios_do_closure: bool = True
    baseline_top_n_bottlenecks: NonNegativeInt = 50
    max_to_test: NonNegativeInt = 100

    @field_validator("scenarios_json")
    @classmethod
    def _validate_scenario_array(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                definitions = json.loads(value)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"SXM_SCENARIOS_JSON requires a JSON array: {error.msg}"
                ) from error
            if not isinstance(definitions, list):
                raise ValueError("SXM_SCENARIOS_JSON requires a JSON array")
        return value

    @model_validator(mode="after")
    def _validate_demand_rows(self) -> Self:
        if self.od_total_demand_vph > 0 and self.od_n_pairs == 0:
            raise ValueError("Positive SXM_OD_TOTAL_DEMAND_VPH requires SXM_OD_N_PAIRS above zero")
        return self


settings = Settings()
