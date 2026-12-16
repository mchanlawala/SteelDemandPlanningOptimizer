"""Adapter for the CoilCombiner Excel workbook layout."""
from __future__ import annotations
from decimal import Decimal
from datetime import date, datetime
from typing import Any
import pandas as pd
from .models import Order, Material

def is_coilcombiner_workbook(file: Any) -> bool:
    if hasattr(file, "seek"):
        file.seek(0)
    book = pd.ExcelFile(file)
    names = {s.casefold() for s in book.sheet_names}
    return "order" in names and "material" in names

def _dec(value: Any):
    if pd.isna(value) or value == "":
        return None
    return Decimal(str(value))

def _date(value: Any):
    if pd.isna(value) or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return pd.to_datetime(value).date()

def _text(value: Any):
    if value is None or pd.isna(value) or str(value).strip() == "":
        return None
    return str(value).strip()

def read_coilcombiner_workbook(file: Any) -> tuple[list[Order], list[Material]]:
    if hasattr(file, "seek"):
        file.seek(0)
    book = pd.ExcelFile(file)
    sheets = {s.casefold(): s for s in book.sheet_names}
    if "order" not in sheets or "material" not in sheets:
        raise ValueError("CoilCombiner workbook requires Order and Material worksheets.")
    odf = pd.read_excel(book, sheet_name=sheets["order"], header=1).dropna(how="all")
    mdf = pd.read_excel(book, sheet_name=sheets["material"], header=1).dropna(how="all")
    odf.columns = [str(c).strip().upper() for c in odf.columns]
    mdf.columns = [str(c).strip().upper() for c in mdf.columns]
    required_order = {"ORDER_NUMBER", "ORDER_LINE_NUMBER", "GRADE", "PRODUCT_FAMILY", "THICKNESS", "WIDTH", "WEIGHT"}
    required_material = {"BATCH_NUMBER", "GRADE", "PRODUCT_FAMILY", "THICKNESS", "WIDTH", "WEIGHT"}
    missing_order = required_order - set(odf.columns)
    missing_material = required_material - set(mdf.columns)
    if missing_order:
        raise ValueError("Order sheet missing columns: " + ", ".join(sorted(missing_order)))
    if missing_material:
        raise ValueError("Material sheet missing columns: " + ", ".join(sorted(missing_material)))
    orders = []
    for _, row in odf.iterrows():
        if pd.isna(row.get("ORDER_NUMBER")):
            continue
        weight = _dec(row.get("WEIGHT"))
        if weight is None or weight <= 0:
            continue
        line = _text(row.get("ORDER_LINE_NUMBER")) or "0"
        min_weight = _dec(row.get("MIN_WEIGHT"))
        max_weight = _dec(row.get("MAX_WEIGHT"))
        orders.append(Order(
            order_id=str(row["ORDER_NUMBER"]).strip() + "-" + line,
            grade=str(row["GRADE"]).strip(),
            thickness_mm=Decimal(str(row["THICKNESS"])),
            product_family=str(row["PRODUCT_FAMILY"]).strip(),
            quantity_t=weight / Decimal("1000"),
            width_mm=_dec(row.get("WIDTH")),
            mother_coil_width_mm=_dec(row.get("MOTHER_COIL_WIDTH")),
            min_lot_weight_t=min_weight / Decimal("1000") if min_weight is not None else None,
            max_lot_weight_t=max_weight / Decimal("1000") if max_weight is not None else None,
            length_m=_dec(row.get("LENGTH")),
            min_length_m=_dec(row.get("MIN_LENGTH")),
            max_length_m=_dec(row.get("MAX_LENGTH")),
            due_date=_date(row.get("DELIVERY_DATE")),
            customer_id=_text(row.get("CUSTOMER_ID"))
        ))
    materials = []
    for _, row in mdf.iterrows():
        if pd.isna(row.get("BATCH_NUMBER")):
            continue
        weight = _dec(row.get("WEIGHT"))
        if weight is None or weight < 0:
            continue
        raw_status = (_text(row.get("COIL_STATUS")) or "AVAILABLE").upper()
        status = "AVAILABLE" if raw_status in {"RM", "WIP", "FG", "COIL", "AVAILABLE", "FREE", "UNRESTRICTED"} else raw_status
        materials.append(Material(
            material_id=str(row["BATCH_NUMBER"]).strip(),
            grade=str(row["GRADE"]).strip(),
            thickness_mm=Decimal(str(row["THICKNESS"])),
            product_family=str(row["PRODUCT_FAMILY"]).strip(),
            available_weight_t=weight / Decimal("1000"),
            width_mm=_dec(row.get("WIDTH")),
            length_m=_dec(row.get("LENGTH")),
            status=status
        ))
    return orders, materials

def read_cpo_constraints(file: Any, orders: list[Order] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    if hasattr(file, "seek"):
        file.seek(0)
    book = pd.ExcelFile(file)
    sheets = {s.casefold(): s for s in book.sheet_names}
    if "cpo constraint" not in sheets:
        return pd.DataFrame(), pd.DataFrame()
    frame = pd.read_excel(book, sheet_name=sheets["cpo constraint"], header=1).dropna(how="all")
    frame.columns = [str(c).strip().upper() for c in frame.columns]
    required = {"GRADE", "PRODUCT_FAMILY", "THICKNESS"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError("CPO Constraint sheet missing key columns: " + ", ".join(sorted(missing)))
    if not orders:
        return frame, pd.DataFrame()
    keys = {
        (str(row["GRADE"]).strip().casefold(), str(row["PRODUCT_FAMILY"]).strip().casefold(), round(float(row["THICKNESS"]), 6))
        for _, row in frame.iterrows()
        if pd.notna(row.get("GRADE")) and pd.notna(row.get("PRODUCT_FAMILY")) and pd.notna(row.get("THICKNESS"))
    }
    audit = []
    for order in orders:
        key = (order.grade.strip().casefold(), order.product_family.strip().casefold(), round(float(order.thickness_mm), 6))
        audit.append({
            "Order ID": order.order_id, "Grade": order.grade, "Product Family": order.product_family,
            "Thickness (mm)": float(order.thickness_mm),
            "CPO Rule Status": "MATCHED" if key in keys else "NO_EXACT_CPO_RULE"
        })
    return frame, pd.DataFrame(audit)
