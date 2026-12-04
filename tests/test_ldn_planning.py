import pytest
from marshmallow.exceptions import ValidationError

from te_schemas.ldn_planning import LDNGoal, LDNIntervention, LDNOptimizationSettings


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
