"""Deterministic shared allocation engine for projection and production modes."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
from uuid import uuid4
from .compatibility import compatible
from .models import Allocation, DummyMaterial, Material, Order, OrderRemainder, PlanningMode, PlanningResult

ZERO = Decimal("0")

def _order_sort_key(order: Order) -> tuple:
    return (order.due_date is None, order.due_date.isoformat() if order.due_date else "9999-12-31", -order.priority, order.order_id)

def _material_sort_key(order: Order, material: Material) -> tuple:
    width_surplus = ZERO
    if order.width_mm is not None and material.width_mm is not None:
        width_surplus = abs(material.width_mm - order.width_mm)
    elif order.min_width_mm is not None and material.width_mm is not None:
        width_surplus = max(ZERO, material.width_mm - order.min_width_mm)
    return (width_surplus, material.available_weight_t, material.material_id)

def run_plan(orders: list[Order], materials: list[Material], *, mode: PlanningMode,
             create_dummy_for_residual: bool | None = None, projection_mother_width_mm: Decimal | None = None) -> PlanningResult:
    if create_dummy_for_residual is not None and create_dummy_for_residual != (mode is PlanningMode.PROJECTION):
        raise ValueError("Dummy material generation is controlled by planning mode; it cannot be overridden.")
    if projection_mother_width_mm is not None and projection_mother_width_mm <= ZERO:
        raise ValueError("projection_mother_width_mm must be positive.")
    _validate_inputs(orders, materials)
    result = PlanningResult(mode=mode, input_order_count=len(orders), input_material_count=len(materials))
    remaining_material = {m.material_id: m.available_weight_t for m in materials}
    allocated_by_order: dict[str, Decimal] = defaultdict(lambda: ZERO)
    order_reason: dict[str, str] = {}
    for order in sorted(orders, key=_order_sort_key):
        remaining_order = order.quantity_t
        candidates = []
        for material in materials:
            ok, _ = compatible(order, material)
            if ok and remaining_material[material.material_id] > ZERO:
                candidates.append(material)
        for material in sorted(candidates, key=lambda m: _material_sort_key(order, m)):
            if remaining_order <= ZERO:
                break
            amount = min(remaining_order, remaining_material[material.material_id])
            if order.min_lot_weight_t is not None and amount < order.min_lot_weight_t:
                continue
            if order.max_lot_weight_t is not None:
                amount = min(amount, order.max_lot_weight_t)
            if amount <= ZERO:
                continue
            result.allocations.append(Allocation(f"ALLOC-{uuid4().hex[:12].upper()}", order.order_id,
                                                 material.material_id, amount, False))
            remaining_material[material.material_id] -= amount
            remaining_order -= amount
            allocated_by_order[order.order_id] += amount
        if remaining_order > ZERO:
            reason = "NO_COMPATIBLE_AVAILABLE_MATERIAL" if not candidates else "INSUFFICIENT_COMPATIBLE_MATERIAL"
            order_reason[order.order_id] = reason
            if mode is PlanningMode.PROJECTION:
                dummy_id = f"DUMMY-{order.order_id}-{uuid4().hex[:8].upper()}"
                result.dummy_materials.append(DummyMaterial(dummy_id, order.order_id, order.grade,
                    order.thickness_mm, order.product_family, remaining_order, projection_mother_width_mm or order.width_mm, order.length_m))
                result.allocations.append(Allocation(f"ALLOC-{uuid4().hex[:12].upper()}", order.order_id,
                                                     dummy_id, remaining_order, True))
                allocated_by_order[order.order_id] += remaining_order
                remaining_order = ZERO
        result.remainders.append(OrderRemainder(order.order_id, order.quantity_t,
            allocated_by_order[order.order_id], remaining_order, order_reason.get(order.order_id, "FULLY_ALLOCATED")))
    return result

def _validate_inputs(orders: list[Order], materials: list[Material]) -> None:
    order_ids = [o.order_id for o in orders]
    material_ids = [m.material_id for m in materials]
    if len(order_ids) != len(set(order_ids)):
        raise ValueError("Order IDs must be unique within a planning run.")
    if len(material_ids) != len(set(material_ids)):
        raise ValueError("Material IDs must be unique within a planning run.")
    for order in orders:
        if order.quantity_t <= ZERO or order.thickness_mm <= ZERO:
            raise ValueError(f"Order {order.order_id} quantity and thickness must be positive.")
        if not order.grade.strip() or not order.product_family.strip():
            raise ValueError(f"Order {order.order_id} requires grade and product_family.")
        if order.min_lot_weight_t is not None and order.min_lot_weight_t < ZERO:
            raise ValueError(f"Order {order.order_id} min_lot_weight_t cannot be negative.")
        if order.max_lot_weight_t is not None and order.max_lot_weight_t <= ZERO:
            raise ValueError(f"Order {order.order_id} max_lot_weight_t must be positive.")
        if order.min_lot_weight_t is not None and order.max_lot_weight_t is not None and order.min_lot_weight_t > order.max_lot_weight_t:
            raise ValueError(f"Order {order.order_id} minimum lot weight exceeds maximum lot weight.")
    for material in materials:
        if material.available_weight_t < ZERO or material.thickness_mm <= ZERO:
            raise ValueError(f"Material {material.material_id} weight and thickness must be valid.")
        if not material.grade.strip() or not material.product_family.strip():
            raise ValueError(f"Material {material.material_id} requires grade and product_family.")
