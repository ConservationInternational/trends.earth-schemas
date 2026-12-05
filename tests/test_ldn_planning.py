import pytest
from marshmallow.exceptions import ValidationError

from te_schemas.ldn_planning import (
    LDNGoal,
    LDNIntervention,
    LDNOptimizationSettings,
    LDNRegion,
    LDNScopeLandCover,
)


def test_ldn_planning_settings_round_trip():
    settings = LDNOptimizationSettings(objective="best_progress", budget=250.0)
    loaded = LDNOptimizationSettings.schema().load(
        LDNOptimizationSettings.schema().dump(settings)
    )
    assert loaded.objective == "best_progress"
    assert loaded.budget == 250.0
    assert loaded.planning_unit_target_cells == 500_000
    assert loaded.compactness_max_candidates == 500_000
    assert loaded.solver_backend == "scipy"
    assert loaded.compactness == "standard"


def test_compactness_settings_validate():
    loaded = LDNOptimizationSettings.schema().load(
        {"compactness": "strong", "compactness_weight": 2.0}
    )
    assert loaded.compactness == "strong"
    with pytest.raises(ValidationError):
        LDNOptimizationSettings.schema().load({"compactness": "maximal"})
    with pytest.raises(ValidationError):
        LDNOptimizationSettings.schema().load({"compactness_outer_edge_factor": 1.5})
    loaded = LDNOptimizationSettings.schema().load(
        {"compactness_time_limit_seconds": None, "compactness_mip_gap": 0.0}
    )
    assert loaded.compactness_time_limit_seconds is None
    for invalid in (
        {"compactness_mip_gap": 1.0},
        {"compactness_mip_gap": -0.1},
        {"compactness_time_limit_seconds": 0},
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
