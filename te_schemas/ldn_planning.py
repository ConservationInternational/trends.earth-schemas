"""Schemas for LDN planning interventions, goals, and optimizer settings."""

import dataclasses
import typing

import marshmallow_dataclass
from marshmallow import validate

from te_schemas import SchemaBase


@marshmallow_dataclass.dataclass
class LDNIntervention(SchemaBase):
    """An intervention eligible for selected ARR classes and land types."""

    id: str
    name: str
    arr_classes: typing.List[int]
    land_types: typing.Optional[typing.List[int]] = None
    effectiveness: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0, max=1.0)}
    )
    relative_cost_per_km2: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0)}
    )


@marshmallow_dataclass.dataclass
class LDNGoal(SchemaBase):
    """A spatial or numeric target to satisfy with one or more interventions."""

    id: str
    name: str
    intervention_ids: typing.List[str]
    amount: float = dataclasses.field(metadata={"validate": validate.Range(min=0.0)})
    unit: typing.Literal[
        "ha", "km2", "percent_eligible", "percent_region", "custom"
    ] = "km2"
    direction: typing.Literal["at_least", "at_most"] = "at_least"
    counting: typing.Literal["treated_area", "effective_area", "net_bau"] = (
        "treated_area"
    )
    region_id: typing.Optional[str] = None
    land_types: typing.Optional[typing.List[int]] = None
    hectares_per_unit: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    note_only: bool = False


@marshmallow_dataclass.dataclass
class LDNOptimizationSettings(SchemaBase):
    """Settings for deriving planning units and solving an LDN allocation."""

    objective: typing.Literal["min_cost", "best_progress"] = "min_cost"
    budget: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    planning_unit_target_cells: int = dataclasses.field(
        default=500_000, metadata={"validate": validate.Range(min=1)}
    )
    planning_unit_size_km: typing.Optional[float] = dataclasses.field(
        default=None,
        metadata={"validate": validate.Range(min=0.0, min_inclusive=False)},
    )
    solver_backend: typing.Literal["scipy", "highspy"] = "scipy"
    max_run_seconds: int = dataclasses.field(
        default=600, metadata={"validate": validate.Range(min=1)}
    )
    threads: int = dataclasses.field(
        default=0, metadata={"validate": validate.Range(min=0)}
    )
    cost_raster_path: typing.Optional[str] = None
    risk_raster_path: typing.Optional[str] = None
    # "standard" minimizes boundary length without changing cost, shortfall or
    # priority; "strong" may trade priority (never cost) for compactness.
    compactness: typing.Literal["off", "standard", "strong"] = "standard"
    compactness_weight: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0, min_inclusive=False)}
    )
    compactness_adjacency: typing.Literal["same_intervention", "any_intervention"] = (
        "same_intervention"
    )
    compactness_outer_edge_factor: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0, max=1.0)}
    )
    compactness_max_candidates: int = dataclasses.field(
        default=500_000, metadata={"validate": validate.Range(min=0)}
    )
    patch_min_area_km2: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0)}
    )
