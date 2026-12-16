"""JSON input/output helpers."""
from __future__ import annotations
import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any
from .models import Material, Order, PlanningResult

def load_orders(path: str | Path) -> list[Order]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Order(order_id=str(r["order_id"]), grade=str(r["grade"]), thickness_mm=Decimal(str(r["thickness_mm"])),
        product_family=str(r["product_family"]), quantity_t=Decimal(str(r["quantity_t"])),
        width_mm=_decimal(r.get("width_mm")), min_width_mm=_decimal(r.get("min_width_mm")), max_width_mm=_decimal(r.get("max_width_mm")),
        length_m=_decimal(r.get("length_m")), min_length_m=_decimal(r.get("min_length_m")), max_length_m=_decimal(r.get("max_length_m")),
        min_lot_weight_t=_decimal(r.get("min_lot_weight_t")), max_lot_weight_t=_decimal(r.get("max_lot_weight_t")),
        due_date=date.fromisoformat(r["due_date"]) if r.get("due_date") else None, priority=int(r.get("priority", 0)),
        process_route=r.get("process_route"), customer_id=r.get("customer_id")) for r in rows]

def load_materials(path: str | Path) -> list[Material]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [Material(material_id=str(r["material_id"]), grade=str(r["grade"]), thickness_mm=Decimal(str(r["thickness_mm"])),
        product_family=str(r["product_family"]), available_weight_t=Decimal(str(r["available_weight_t"])),
        width_mm=_decimal(r.get("width_mm")), length_m=_decimal(r.get("length_m")), process_route=r.get("process_route"),
        status=str(r.get("status", "AVAILABLE")), is_virtual=bool(r.get("is_virtual", False))) for r in rows]

def write_result(result: PlanningResult, output_dir: str | Path) -> None:
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    _write_json(out / "summary.json", result.summary)
    _write_json(out / "allocations.json", [asdict(x) for x in result.allocations])
    _write_json(out / "remainders.json", [asdict(x) for x in result.remainders])
    _write_json(out / "dummy_materials.json", [asdict(x) for x in result.dummy_materials])
    staging = [{"planning_material_id": x.material_id, "source_order_id": x.source_order_id, "grade": x.grade,
        "thickness_mm": str(x.thickness_mm), "product_family": x.product_family, "projected_weight_t": str(x.projected_weight_t),
        "width_mm": _str_or_none(x.width_mm), "length_m": _str_or_none(x.length_m), "is_virtual": True,
        "sap_creation_status": "NOT_SENT", "approval_required": True} for x in result.dummy_materials]
    _write_json(out / "sap_staging_projection_only.json", staging)

def _decimal(value: Any) -> Decimal | None:
    return None if value is None else Decimal(str(value))

def _str_or_none(value: Decimal | None) -> str | None:
    return None if value is None else str(value)

def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, default=_json_default) + "\n", encoding="utf-8")

def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal): return str(value)
    if isinstance(value, date): return value.isoformat()
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")
