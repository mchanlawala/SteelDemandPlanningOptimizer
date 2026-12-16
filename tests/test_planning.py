from datetime import date
from decimal import Decimal as D
import pytest
from steel_planning import Material, Order, PlanningMode, run_plan

def order(order_id="O1", **changes):
    values = dict(order_id=order_id, grade="CR3", thickness_mm=D("0.8"), product_family="CR_COIL",
        quantity_t=D("10"), width_mm=D("800"), process_route="SLITTING", due_date=date(2027, 1, 10))
    values.update(changes); return Order(**values)

def material(material_id="M1", **changes):
    values = dict(material_id=material_id, grade="CR3", thickness_mm=D("0.8"), product_family="CR_COIL",
        available_weight_t=D("6"), width_mm=D("800"), process_route="SLITTING", status="AVAILABLE")
    values.update(changes); return Material(**values)

def test_projection_allocates_actual_then_virtual_residual():
    result = run_plan([order()], [material()], mode=PlanningMode.PROJECTION)
    assert sum(a.allocated_weight_t for a in result.allocations if not a.virtual_material) == D("6")
    assert len(result.dummy_materials) == 1 and result.dummy_materials[0].projected_weight_t == D("4")
    assert result.dummy_materials[0].is_virtual and result.dummy_materials[0].sap_creation_status == "NOT_SENT"
    assert result.remainders[0].unallocated_weight_t == D("0")

def test_production_does_not_generate_dummy_and_reports_shortage():
    result = run_plan([order()], [material()], mode=PlanningMode.PRODUCTION)
    assert result.dummy_materials == [] and result.remainders[0].unallocated_weight_t == D("4")
    assert result.remainders[0].allocated_weight_t == D("6")

@pytest.mark.parametrize("field,value", [("grade", "CR4"), ("thickness_mm", D("1.0")), ("product_family", "GI_COIL")])
def test_mandatory_compatibility_mismatch_is_rejected(field, value):
    result = run_plan([order()], [material(**{field: value})], mode=PlanningMode.PRODUCTION)
    assert not result.allocations and result.remainders[0].unallocated_weight_t == D("10")

def test_quality_hold_material_is_not_allocated():
    result = run_plan([order()], [material(status="QUALITY_HOLD")], mode=PlanningMode.PRODUCTION)
    assert not result.allocations

def test_material_cannot_be_double_consumed_between_orders():
    result = run_plan([order("O1", quantity_t=D("4")), order("O2", quantity_t=D("4"))],
        [material(available_weight_t=D("6"))], mode=PlanningMode.PRODUCTION)
    assert sum(a.allocated_weight_t for a in result.allocations) == D("6")
    assert sum(r.unallocated_weight_t for r in result.remainders) == D("2")

def test_missing_constrained_material_width_fails_closed():
    result = run_plan([order()], [material(width_mm=None)], mode=PlanningMode.PRODUCTION)
    assert not result.allocations

def test_duplicate_identifiers_rejected():
    with pytest.raises(ValueError, match="unique"):
        run_plan([order(), order()], [material()], mode=PlanningMode.PRODUCTION)

def test_projection_dummy_override_is_not_allowed():
    with pytest.raises(ValueError):
        run_plan([order()], [material()], mode=PlanningMode.PRODUCTION, create_dummy_for_residual=True)

def test_wider_mother_coil_is_eligible_for_narrow_finished_strip():
    result = run_plan([order(width_mm=D("800"))],
        [material(width_mm=D("1250"), available_weight_t=D("10"))], mode=PlanningMode.PRODUCTION)
    assert result.remainders[0].unallocated_weight_t == D("0")
    assert result.allocations[0].material_id == "M1"

def test_projection_uses_configured_mother_coil_width():
    result = run_plan([order()], [], mode=PlanningMode.PROJECTION,
        projection_mother_width_mm=D("1250"))
    assert result.dummy_materials[0].width_mm == D("1250")
