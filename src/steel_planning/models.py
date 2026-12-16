"""Typed domain models for steel demand and material planning."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

class PlanningMode(str, Enum):
    PROJECTION = "projection"
    PRODUCTION = "production"

@dataclass(frozen=True, slots=True)
class Order:
    order_id: str
    grade: str
    thickness_mm: Decimal
    product_family: str
    quantity_t: Decimal
    width_mm: Decimal | None = None
    mother_coil_width_mm: Decimal | None = None
    min_width_mm: Decimal | None = None
    max_width_mm: Decimal | None = None
    length_m: Decimal | None = None
    min_length_m: Decimal | None = None
    max_length_m: Decimal | None = None
    min_lot_weight_t: Decimal | None = None
    max_lot_weight_t: Decimal | None = None
    due_date: date | None = None
    priority: int = 0
    process_route: str | None = None
    customer_id: str | None = None

@dataclass(frozen=True, slots=True)
class Material:
    material_id: str
    grade: str
    thickness_mm: Decimal
    product_family: str
    available_weight_t: Decimal
    width_mm: Decimal | None = None
    length_m: Decimal | None = None
    process_route: str | None = None
    status: str = "AVAILABLE"
    is_virtual: bool = False

@dataclass(frozen=True, slots=True)
class Allocation:
    allocation_id: str
    order_id: str
    material_id: str
    allocated_weight_t: Decimal
    virtual_material: bool = False

@dataclass(frozen=True, slots=True)
class DummyMaterial:
    """Virtual projection peg; never represents physical or available stock."""
    material_id: str
    source_order_id: str
    grade: str
    thickness_mm: Decimal
    product_family: str
    projected_weight_t: Decimal
    width_mm: Decimal | None
    length_m: Decimal | None
    is_virtual: bool = True
    sap_creation_status: str = "NOT_SENT"

@dataclass(frozen=True, slots=True)
class OrderRemainder:
    order_id: str
    requested_weight_t: Decimal
    allocated_weight_t: Decimal
    unallocated_weight_t: Decimal
    reason: str

@dataclass(slots=True)
class PlanningResult:
    mode: PlanningMode
    allocations: list[Allocation] = field(default_factory=list)
    dummy_materials: list[DummyMaterial] = field(default_factory=list)
    remainders: list[OrderRemainder] = field(default_factory=list)
    input_order_count: int = 0
    input_material_count: int = 0

    @property
    def summary(self) -> dict[str, Any]:
        allocated = sum((a.allocated_weight_t for a in self.allocations), Decimal("0"))
        unallocated = sum((r.unallocated_weight_t for r in self.remainders), Decimal("0"))
        return {"mode": self.mode.value, "orders": self.input_order_count, "materials": self.input_material_count,
                "allocation_count": len(self.allocations), "allocated_weight_t": str(allocated),
                "unallocated_weight_t": str(unallocated), "dummy_material_count": len(self.dummy_materials),
                "dummy_weight_t": str(sum((m.projected_weight_t for m in self.dummy_materials), Decimal("0")))}
