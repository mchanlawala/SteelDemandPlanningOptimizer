"""Shared, strict material/order compatibility rules."""
from __future__ import annotations
from decimal import Decimal
from .models import Material, Order

def compatible(order: Order, material: Material) -> tuple[bool, str]:
    if material.is_virtual:
        return False, "VIRTUAL_MATERIAL_NOT_ELIGIBLE_AS_INPUT"
    if material.status.upper() not in {"AVAILABLE", "FREE", "UNRESTRICTED"}:
        return False, "MATERIAL_NOT_AVAILABLE"
    if order.grade.strip().casefold() != material.grade.strip().casefold():
        return False, "GRADE_MISMATCH"
    if order.product_family.strip().casefold() != material.product_family.strip().casefold():
        return False, "PRODUCT_FAMILY_MISMATCH"
    if order.thickness_mm != material.thickness_mm:
        return False, "THICKNESS_MISMATCH"
    if order.width_mm is not None or order.min_width_mm is not None or order.max_width_mm is not None:
        if material.width_mm is None:
            return False, "MATERIAL_WIDTH_UNKNOWN"
        low = order.min_width_mm if order.min_width_mm is not None else order.width_mm
        high = order.max_width_mm if order.max_width_mm is not None else order.width_mm
        if low is not None and material.width_mm < low:
            return False, "MATERIAL_WIDTH_BELOW_ORDER_RANGE"
        if high is not None and material.width_mm > high:
            return False, "MATERIAL_WIDTH_ABOVE_ORDER_RANGE"
    if order.length_m is not None or order.min_length_m is not None or order.max_length_m is not None:
        if material.length_m is None:
            return False, "MATERIAL_LENGTH_UNKNOWN"
        low = order.min_length_m if order.min_length_m is not None else order.length_m
        high = order.max_length_m if order.max_length_m is not None else order.length_m
        if low is not None and material.length_m < low:
            return False, "MATERIAL_LENGTH_BELOW_ORDER_RANGE"
        if high is not None and material.length_m > high:
            return False, "MATERIAL_LENGTH_ABOVE_ORDER_RANGE"
    if order.process_route is not None:
        if material.process_route is None:
            return False, "MATERIAL_PROCESS_ROUTE_UNKNOWN"
        if order.process_route.strip().casefold() != material.process_route.strip().casefold():
            return False, "PROCESS_ROUTE_MISMATCH"
    return True, "COMPATIBLE"

def allocation_limit(order: Order, available_t: Decimal) -> Decimal:
    value = min(order.quantity_t, available_t)
    if order.max_lot_weight_t is not None:
        value = min(value, order.max_lot_weight_t)
    return max(Decimal("0"), value)
