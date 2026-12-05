"""Schemas for LDN planning interventions, goals, and optimizer settings."""

import dataclasses
import typing

import marshmallow_dataclass
from marshmallow import validate

from te_schemas import SchemaBase


@marshmallow_dataclass.dataclass
class LDNIntervention(SchemaBase):
    """An intervention eligible for selected ARR classes and spatial scopes."""

    id: str
    name: str
    arr_classes: typing.List[int]
    land_types: typing.Optional[typing.List[int]] = None
    region_ids: typing.Optional[typing.List[str]] = None
    land_cover_classes: typing.Optional[typing.List[int]] = None
    land_cover_layer_id: typing.Optional[str] = None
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
    region_ids: typing.Optional[typing.List[str]] = None
    land_types: typing.Optional[typing.List[int]] = None
    land_cover_classes: typing.Optional[typing.List[int]] = None
    land_cover_layer_id: typing.Optional[str] = None
    hectares_per_unit: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    note_only: bool = False


@marshmallow_dataclass.dataclass
class LDNRegion(SchemaBase):
    """A named polygon or stable reference to a jurisdiction boundary."""

    id: str
    name: str
    kind: typing.Literal["polygon", "jurisdiction"]
    source: typing.Literal["drawn", "file", "layer", "admin"]
    wkt_geometry: typing.Optional[str] = None
    geometry_crs: typing.Optional[str] = None
    path: typing.Optional[str] = None
    key_field: typing.Optional[str] = None
    key: typing.Optional[str] = None
    country: typing.Optional[str] = None


@marshmallow_dataclass.dataclass
class LDNScopeLandCover(SchemaBase):
    """The Trends.Earth land-cover band used to label and filter scopes."""

    job_id: str
    band_index: int = dataclasses.field(metadata={"validate": validate.Range(min=1)})
    band_name: str
    class_legend: typing.Optional[typing.Dict[str, str]] = None
    checksum: typing.Optional[str] = None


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
    # The compactness MILP stops at this many seconds (within max_run_seconds) or
    # once its relative optimality gap is at most compactness_mip_gap.
    compactness_time_limit_seconds: typing.Optional[int] = dataclasses.field(
        default=180, metadata={"validate": validate.Range(min=1)}
    )
    compactness_mip_gap: float = dataclasses.field(
        default=0.02,
        metadata={"validate": validate.Range(min=0.0, max=1.0, max_inclusive=False)},
    )
    patch_min_area_km2: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0)}
    )
