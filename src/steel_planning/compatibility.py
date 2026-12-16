"""Shared, strict material/order compatibility rules."""
from .models import Material, Order

def compatible(order: Order, material: Material) -> tuple[bool,str]:
    if material.is_virtual: return False,"VIRTUAL_MATERIAL_NOT_ELIGIBLE_AS_INPUT"
    if material.status.upper() not in {"AVAILABLE","FREE","UNRESTRICTED"}: return False,"MATERIAL_NOT_AVAILABLE"
    if order.grade.strip().casefold()!=material.grade.strip().casefold(): return False,"GRADE_MISMATCH"
    if order.product_family.strip().casefold()!=material.product_family.strip().casefold(): return False,"PRODUCT_FAMILY_MISMATCH"
    if order.thickness_mm!=material.thickness_mm: return False,"THICKNESS_MISMATCH"
    # Material.width_mm is mother-coil/stock width; order.width_mm is finished strip width.
    # A wider stock coil is eligible for downstream slitting, subject to a later pattern check.
    required_width=order.width_mm if order.width_mm is not None else order.min_width_mm
    if required_width is not None:
        if material.width_mm is None: return False,"MATERIAL_WIDTH_UNKNOWN"
        if material.width_mm < required_width: return False,"MOTHER_COIL_TOO_NARROW"
    if order.length_m is not None or order.min_length_m is not None or order.max_length_m is not None:
        if material.length_m is None: return False,"MATERIAL_LENGTH_UNKNOWN"
        low=order.min_length_m if order.min_length_m is not None else order.length_m
        high=order.max_length_m if order.max_length_m is not None else order.length_m
        if low is not None and material.length_m<low: return False,"MATERIAL_LENGTH_BELOW_ORDER_RANGE"
        if high is not None and material.length_m>high: return False,"MATERIAL_LENGTH_ABOVE_ORDER_RANGE"
    if order.process_route is not None:
        if material.process_route is None: return False,"MATERIAL_PROCESS_ROUTE_UNKNOWN"
        if order.process_route.strip().casefold()!=material.process_route.strip().casefold(): return False,"PROCESS_ROUTE_MISMATCH"
    return True,"COMPATIBLE"
