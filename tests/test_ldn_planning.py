import pytest
from marshmallow.exceptions import ValidationError
from te_schemas.ldn_planning import (
    LDNExclusions,
    LDNGoal,
    LDNIntervention,
    LDNOptimizationSettings,
    LDNRegion,
    LDNScopeLandCover,
    LDNValueLayer,
)


def test_ldn_planning_settings_round_trip():
    settings = LDNOptimizationSettings(objective="best_progress", budget=250.0)
    loaded = LDNOptimizationSettings.schema().load(
        LDNOptimizationSettings.schema().dump(settings)
    )
    assert loaded.objective == "best_progress"
    assert loaded.budget == 250.0
    assert loaded.planning_unit_target_cells == 500_000
    assert loaded.compactness_max_candidates == 100_000
    assert loaded.solver_backend == "scipy"
    assert loaded.compactness_mode == "balanced"
    assert loaded.threads == 0
    assert loaded.worker_threads == 1
    assert loaded.compactness is True
    assert loaded.compactness_balance == "auto"
    assert loaded.compactness_max_loss_percent == 10.0
    assert loaded.compactness_action_weights is None
    assert loaded.compactness_strength is None
    assert loaded.compactness_time_limit_seconds is None


def test_compactness_settings_validate():
    loaded = LDNOptimizationSettings.schema().load(
        {
            "compactness": False,
            "compactness_balance": "compact",
            "compactness_max_loss_percent": 20.0,
            "compactness_time_limit_seconds": 90,
            "compactness_strength": 2.0,
            "compactness_mode": "fast",
            "threads": 8,
            "worker_threads": 4,
        }
    )
    assert loaded.compactness is False
    assert loaded.compactness_balance == "compact"
    assert loaded.compactness_max_loss_percent == 20.0
    assert loaded.compactness_time_limit_seconds == 90
    assert loaded.compactness_strength == 2.0
    assert loaded.compactness_mode == "fast"
    assert loaded.threads == 8
    assert loaded.worker_threads == 4
    weights = {
        "restore": {"restore": 1.0, "avoid": 0.5},
        "avoid": {"restore": 0.5, "avoid": 1.0},
    }
    loaded_weights = LDNOptimizationSettings.schema().load(
        {"compactness_action_weights": weights}
    )
    assert loaded_weights.compactness_action_weights == weights

    with pytest.raises(ValidationError):
        LDNOptimizationSettings.schema().load({"compactness_outer_edge_factor": 1.5})
    for invalid in (
        {"compactness_balance": "maximal"},
        {"compactness_max_loss_percent": -0.1},
        {"compactness_max_loss_percent": 50.1},
        {"compactness_strength": -0.1},
        {"compactness_time_limit_seconds": 0},
        {"compactness_time_limit_seconds": -1},
        {"compactness_mode": "unbounded"},
        {"threads": 65},
        {"worker_threads": 0},
        {"worker_threads": 17},
        {"compactness_action_weights": {"restore": {"avoid": 0.5}}},
        {"compactness_action_weights": {"restore": {"restore": 1.1}}},
        {"compactness_action_weights": {"restore": {"restore": float("inf")}}},
    ):
        with pytest.raises(ValidationError):
            LDNOptimizationSettings.schema().load(invalid)


def test_intervention_and_goal_schemas_validate_ranges():
    with pytest.raises(ValidationError):
        LDNIntervention.schema().load(
            {
                "id": "reverse",
                "name": "Reverse",
                "arr_classes": [3],
                "effectiveness": 1.1,
                "relative_cost_per_km2": 1.0,
            }
        )

    with pytest.raises(ValidationError):
        LDNGoal.schema().load(
            {
                "id": "restore",
                "name": "Restore",
                "intervention_ids": ["reverse"],
                "amount": -1,
            }
        )
    intervention = LDNIntervention.schema().load(
        {
            "id": "reverse",
            "name": "Reverse",
            "arr_classes": [3],
            "cost_raster_path": "costs.tif",
            "cost_raster_band": 2,
            "cost_classes": 8,
            "effectiveness_raster_path": "effectiveness.tif",
            "effectiveness_raster_band": 3,
            "effectiveness_classes": 16,
        }
    )
    assert intervention.cost_raster_path == "costs.tif"
    assert intervention.cost_raster_band == 2
    assert intervention.cost_classes == 8
    assert intervention.effectiveness_raster_path == "effectiveness.tif"
    assert intervention.effectiveness_raster_band == 3
    assert intervention.effectiveness_classes == 16
    with pytest.raises(ValidationError):
        LDNIntervention.schema().load(
            {"id": "reverse", "name": "Reverse", "arr_classes": [3], "cost_classes": 1}
        )
    with pytest.raises(ValidationError):
        LDNIntervention.schema().load(
            {
                "id": "reverse",
                "name": "Reverse",
                "arr_classes": [3],
                "effectiveness_raster_band": 0,
            }
        )


def test_spatial_scope_fields_round_trip():
    intervention = LDNIntervention(
        id="restore",
        name="Restore",
        arr_classes=[3],
        region_ids=["region-a", "region-b"],
        land_types=[2],
        land_cover_classes=[10, 11],
    )
    loaded_intervention = LDNIntervention.schema().load(
        LDNIntervention.schema().dump(intervention)
    )
    assert loaded_intervention.region_ids == ["region-a", "region-b"]
    assert loaded_intervention.land_types == [2]
    assert loaded_intervention.land_cover_classes == [10, 11]

    goal = LDNGoal(
        id="goal-a",
        name="Restore forest",
        intervention_ids=["restore"],
        amount=5,
        region_ids=["region-a", "region-b"],
        land_types=[2],
        land_cover_classes=[10],
    )
    loaded_goal = LDNGoal.schema().load(LDNGoal.schema().dump(goal))
    assert loaded_goal.region_ids == ["region-a", "region-b"]
    assert loaded_goal.land_types == [2]
    assert loaded_goal.land_cover_classes == [10]


def test_scope_region_and_land_cover_schemas_validate():
    region = LDNRegion(
        id="region-a",
        name="Drawn area",
        kind="polygon",
        source="drawn",
        wkt_geometry="POLYGON ((0 0, 1 0, 1 1, 0 0))",
        geometry_crs="EPSG:4326",
    )
    assert LDNRegion.schema().load(LDNRegion.schema().dump(region)).id == "region-a"
    land_cover = LDNScopeLandCover(
        job_id="job",
        band_index=1,
        band_name="Land cover",
        class_legend={"2": "Forest", "3": "Grassland"},
    )
    loaded_land_cover = LDNScopeLandCover.schema().load(
        LDNScopeLandCover.schema().dump(land_cover)
    )
    assert loaded_land_cover.class_legend == {"2": "Forest", "3": "Grassland"}
    with pytest.raises(ValidationError):
        LDNRegion.schema().load(
            {"id": "bad", "name": "Bad", "kind": "other", "source": "drawn"}
        )
    with pytest.raises(ValidationError):
        LDNScopeLandCover.schema().load(
            {"job_id": "job", "band_index": 0, "band_name": "Land cover"}
        )


def test_value_goals_and_objectives_validate():
    goal = LDNGoal.schema().load(
        {
            "id": "soc",
            "name": "Maximize SOC",
            "intervention_ids": ["restore"],
            "direction": "maximize",
            "unit": "value",
            "value_layer_id": "soc",
            "weight": 2.0,
        }
    )
    assert goal.amount is None
    assert goal.weight == 2.0
    for invalid in (
        # Value units need a value layer, and value layers need value units.
        {"direction": "maximize", "unit": "value"},
        {"direction": "at_least", "amount": 1, "value_layer_id": "soc"},
        # Hard targets need an amount.
        {"direction": "at_least", "unit": "km2"},
        {"direction": "maximize", "unit": "value", "value_layer_id": "s", "weight": 0},
    ):
        with pytest.raises(ValidationError):
            LDNGoal.schema().load(
                {"id": "g", "name": "G", "intervention_ids": ["r"], **invalid}
            )
    note = LDNGoal.schema().load(
        {"id": "g", "name": "G", "intervention_ids": ["r"], "note_only": True}
    )
    assert note.amount is None


def test_value_layer_and_plan_settings_validate():
    layer = LDNValueLayer.schema().load(
        {
            "id": "cover",
            "name": "Habitat value",
            "kind": "categorical",
            "job_id": "job",
            "categories": {"1": 3.0, "2": -1.5},
        }
    )
    assert layer.categories == {"1": 3.0, "2": -1.5}
    assert layer.bins == 32
    layer.bins = 16
    assert LDNValueLayer.schema().load(LDNValueLayer.schema().dump(layer)).bins == 16
    for bins in (1, 1025):
        with pytest.raises(ValidationError):
            LDNValueLayer.schema().load({"id": "c", "name": "C", "bins": bins})
    with pytest.raises(ValidationError):
        LDNValueLayer.schema().load({"id": "c", "name": "C", "kind": "categorical"})
    with pytest.raises(ValidationError):
        LDNValueLayer.schema().load(
            {"id": "c", "name": "C", "kind": "score", "categories": {"1": 1}}
        )
    settings = LDNOptimizationSettings.schema().load(
        {"objective": "max_benefit", "objective_combination": "ordered"}
    )
    assert settings.objective_tolerance == 0.001
    assert settings.risk_bins == 32
    assert settings.max_strata == 2_000_000
    custom = LDNOptimizationSettings(risk_bins=8, max_strata=1234)
    loaded_settings = LDNOptimizationSettings.schema().load(custom.dump())
    assert loaded_settings.risk_bins == 8
    assert loaded_settings.max_strata == 1234
    for invalid in (
        {"risk_bins": 1},
        {"risk_bins": 1025},
        {"max_strata": 0},
    ):
        with pytest.raises(ValidationError):
            LDNOptimizationSettings.schema().load(invalid)
    with pytest.raises(ValidationError):
        LDNOptimizationSettings.schema().load({"objective_combination": "lexical"})
    exclusions = LDNExclusions(region_ids=["park"], land_cover_classes=[7])
    loaded = LDNExclusions.schema().load(LDNExclusions.schema().dump(exclusions))
    assert loaded.region_ids == ["park"]
