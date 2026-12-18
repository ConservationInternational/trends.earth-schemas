"""Schemas for LDN planning interventions, goals, and optimizer settings."""

import dataclasses
import math
import typing

import marshmallow_dataclass
from marshmallow import ValidationError, validate, validates_schema

from te_schemas import SchemaBase


def _validate_action_pair_weights(
    weights: typing.Dict[str, typing.Dict[str, float]],
) -> None:
    for action_id, row in weights.items():
        if not action_id or any(not other_id for other_id in row):
            raise ValidationError("Action IDs in the weight matrix cannot be empty.")
        for weight in row.values():
            if (
                isinstance(weight, bool)
                or not math.isfinite(weight)
                or not -1.0 <= weight <= 1.0
            ):
                raise ValidationError("Action-pair weights must be between -1 and 1.")
    action_ids = set(weights)
    for row in weights.values():
        action_ids.update(row)
    for action_a in action_ids:
        for action_b in action_ids:
            weight = weights.get(action_a, {}).get(
                action_b, 1.0 if action_a == action_b else 0.0
            )
            reverse_weight = weights.get(action_b, {}).get(
                action_a, 1.0 if action_a == action_b else 0.0
            )
            if not math.isclose(weight, reverse_weight, rel_tol=0.0, abs_tol=1e-12):
                raise ValidationError("Action-pair weights must be symmetric.")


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
    # Optional per-pixel multiplier of relative_cost_per_km2. Pixels where it
    # has no data cannot receive this intervention.
    cost_raster_path: typing.Optional[str] = None
    cost_raster_band: int = dataclasses.field(
        default=1, metadata={"validate": validate.Range(min=1)}
    )
    cost_classes: int = dataclasses.field(
        default=32, metadata={"validate": validate.Range(min=2, max=1024)}
    )
    # Optional per-pixel multiplier of effectiveness. Pixels where it has no
    # data cannot receive this intervention.
    effectiveness_raster_path: typing.Optional[str] = None
    effectiveness_raster_band: int = dataclasses.field(
        default=1, metadata={"validate": validate.Range(min=1)}
    )
    effectiveness_classes: int = dataclasses.field(
        default=32, metadata={"validate": validate.Range(min=2, max=1024)}
    )


@marshmallow_dataclass.dataclass
class LDNValueLayer(SchemaBase):
    """A spatial value that goals can measure, constrain or maximize.

    Every kind is read as a per-hectare density, so the total of a selection
    is the sum of value x hectares: tonnes per ha give tonnes, a unitless
    score gives score-hectares. Categorical layers map each class code to such
    a density through ``categories``; unmapped codes are nodata. ``bins`` is
    this layer's independent maximum number of optimization value classes.
    """

    id: str
    name: str
    kind: typing.Literal["density_per_ha", "score", "categorical"] = "density_per_ha"
    unit: str = ""
    job_id: typing.Optional[str] = None
    path: typing.Optional[str] = None
    band_index: int = dataclasses.field(
        default=1, metadata={"validate": validate.Range(min=1)}
    )
    field: typing.Optional[str] = None
    bins: int = dataclasses.field(
        default=32, metadata={"validate": validate.Range(min=2, max=1024)}
    )
    categories: typing.Optional[typing.Dict[str, float]] = None
    category_labels: typing.Optional[typing.Dict[str, str]] = None
    checksum: typing.Optional[typing.Any] = None

    @validates_schema
    def validate_categories(self, data, **kwargs):
        if data.get("kind") == "categorical" and not data.get("categories"):
            raise ValidationError(
                "Categorical value layers need a value for at least one category.",
                "categories",
            )
        if data.get("kind") != "categorical" and data.get("categories"):
            raise ValidationError(
                "Only categorical value layers have category values.", "categories"
            )


@marshmallow_dataclass.dataclass
class LDNGoal(SchemaBase):
    """A target or objective for one or more interventions.

    ``at_least`` and ``at_most`` goals are hard constraints on an ``amount``.
    ``maximize`` and ``minimize`` goals are objectives without an amount;
    with several, the plan setting ``objective_combination`` either weights
    them (``weight``) or applies them in the order they are listed. A goal
    measures area, or the value of ``value_layer_id`` when one is given.
    """

    id: str
    name: str
    intervention_ids: typing.List[str]
    amount: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    unit: typing.Literal[
        "ha",
        "km2",
        "percent_eligible",
        "percent_region",
        "custom",
        "value",
        "percent_value",
    ] = "km2"
    direction: typing.Literal["at_least", "at_most", "maximize", "minimize"] = (
        "at_least"
    )
    counting: typing.Literal["treated_area", "effective_area", "net_bau"] = (
        "treated_area"
    )
    value_layer_id: typing.Optional[str] = None
    weight: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0, min_inclusive=False)}
    )
    region_ids: typing.Optional[typing.List[str]] = None
    land_types: typing.Optional[typing.List[int]] = None
    land_cover_classes: typing.Optional[typing.List[int]] = None
    land_cover_layer_id: typing.Optional[str] = None
    hectares_per_unit: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    note_only: bool = False

    @validates_schema
    def validate_measure(self, data, **kwargs):
        direction = data.get("direction", "at_least")
        unit = data.get("unit", "km2")
        value_layer = data.get("value_layer_id")
        if unit in ("value", "percent_value") and not value_layer:
            raise ValidationError("Value units need a value layer.", "value_layer_id")
        if value_layer and unit not in ("value", "percent_value"):
            raise ValidationError(
                "Targets and objectives on a value layer use the 'value' or "
                "'percent_value' unit.",
                "unit",
            )
        if (
            direction in ("at_least", "at_most")
            and not data.get("note_only")
            and data.get("amount") is None
        ):
            raise ValidationError("Targets need an amount.", "amount")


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
class LDNExclusions(SchemaBase):
    """Plan-wide areas where no intervention may be placed."""

    region_ids: typing.Optional[typing.List[str]] = None
    land_cover_classes: typing.Optional[typing.List[int]] = None
    land_cover_layer_id: typing.Optional[str] = None


@marshmallow_dataclass.dataclass
class LDNOptimizationSettings(SchemaBase):
    """Settings for deriving planning units and solving an LDN allocation."""

    objective: typing.Literal["min_cost", "max_benefit", "best_progress"] = "min_cost"
    # How several maximize/minimize goals combine: a weighted sum of each
    # goal's share of its own best achievable value, or one after another in
    # goal order, each kept within objective_tolerance of its optimum.
    objective_combination: typing.Literal["weighted", "ordered"] = "weighted"
    objective_tolerance: float = dataclasses.field(
        default=0.001,
        metadata={"validate": validate.Range(min=0.0, max=1.0, max_inclusive=False)},
    )
    risk_bins: int = dataclasses.field(
        default=32, metadata={"validate": validate.Range(min=2, max=1024)}
    )
    max_strata: int = dataclasses.field(
        default=2_000_000, metadata={"validate": validate.Range(min=1)}
    )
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
        default=0, metadata={"validate": validate.Range(min=0, max=64)}
    )
    worker_threads: int = dataclasses.field(
        default=1, metadata={"validate": validate.Range(min=1, max=16)}
    )
    compactness_mode: typing.Literal["fast", "balanced", "thorough", "full"] = (
        "balanced"
    )
    risk_raster_path: typing.Optional[str] = None
    compactness: bool = True
    compactness_balance: typing.Literal["auto", "efficient", "compact"] = "auto"
    compactness_max_loss_percent: float = dataclasses.field(
        default=10.0, metadata={"validate": validate.Range(min=0.0, max=50.0)}
    )
    compactness_action_weights: typing.Optional[
        typing.Dict[str, typing.Dict[str, float]]
    ] = dataclasses.field(
        default=None, metadata={"validate": _validate_action_pair_weights}
    )
    compactness_strength: typing.Optional[float] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=0.0)}
    )
    compactness_outer_edge_factor: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0, max=1.0)}
    )
    compactness_max_candidates: int = dataclasses.field(
        default=100_000, metadata={"validate": validate.Range(min=0)}
    )
    compactness_time_limit_seconds: typing.Optional[int] = dataclasses.field(
        default=None, metadata={"validate": validate.Range(min=1)}
    )
    patch_min_area_km2: float = dataclasses.field(
        default=1.0, metadata={"validate": validate.Range(min=0.0)}
    )
