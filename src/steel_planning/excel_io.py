"""Excel workbook ingestion and result workbook export."""
from __future__ import annotations
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from io import BytesIO
import pandas as pd
from .models import Material, Order, PlanningResult

ORDER_ALIASES = {
 "order_id":["order_id","order","sales_order","sales order","order_number","order no","order_no"],
 "grade":["grade","material_grade","steel_grade"], "thickness_mm":["thickness_mm","thickness","thk"],
 "product_family":["product_family","product family","family","product"],
 "quantity_t":["quantity_t","open_qty","open quantity","open_weight","order_qty","quantity","weight_t"],
 "width_mm":["width_mm","width","finished_width","fg_width"], "mother_coil_width_mm":["mother_coil_width_mm","mother coil width","mother_coil_width"], "min_width_mm":["min_width_mm","min_width"],
 "max_width_mm":["max_width_mm","max_width"], "length_m":["length_m","length"],
 "min_length_m":["min_length_m","min_length"], "max_length_m":["max_length_m","max_length"],
 "due_date":["due_date","delivery_date","schedule_date"], "priority":["priority","order_priority"],
 "process_route":["process_route","route","process"], "customer_id":["customer_id","customer","customer_code"],
 "min_lot_weight_t":["min_lot_weight_t","min_coil_weight","min_weight"],
 "max_lot_weight_t":["max_lot_weight_t","max_coil_weight","max_weight"]}
MATERIAL_ALIASES = {
 "material_id":["material_id","material","coil_id","batch","batch_number","coil_number"],
 "grade":["grade","material_grade","steel_grade"], "thickness_mm":["thickness_mm","thickness","thk"],
 "product_family":["product_family","product family","family","product"],
 "available_weight_t":["available_weight_t","available_weight","free_weight","weight_t","weight","stock_weight"],
 "width_mm":["width_mm","width","coil_width","mother_coil_width"], "length_m":["length_m","length","coil_length"],
 "process_route":["process_route","route","process"], "status":["status","coil_status","stock_status"]}

def _norm(v: Any) -> str:
 return str(v).strip().casefold().replace("-","_")

def _columns(frame: pd.DataFrame, aliases: dict, sheet: str) -> pd.DataFrame:
 lookup={_norm(c):c for c in frame.columns}; rename={}; missing=[]
 required={"order_id","grade","thickness_mm","product_family","quantity_t"} if sheet=="Orders" else {"material_id","grade","thickness_mm","product_family","available_weight_t"}
 for field,names in aliases.items():
  found=next((lookup[_norm(n)] for n in names if _norm(n) in lookup),None)
  if found is not None: rename[found]=field
  elif field in required: missing.append(field)
 if missing: raise ValueError(f"{sheet} sheet is missing required columns: {', '.join(missing)}")
 return frame.rename(columns=rename)

def _dec(v: Any):
 return None if pd.isna(v) or v=="" else Decimal(str(v))

def _date(v: Any):
 if pd.isna(v) or v=="": return None
 if isinstance(v,datetime): return v.date()
 if isinstance(v,date): return v
 return pd.to_datetime(v).date()

def _txt(v: Any):
 return None if v is None or pd.isna(v) or str(v).strip()=="" else str(v).strip()

def read_planning_workbook(file: Any) -> tuple[list[Order],list[Material]]:
 book=pd.ExcelFile(file); sheets={s.casefold():s for s in book.sheet_names}
 os=sheets.get("orders") or sheets.get("order"); ms=sheets.get("materials") or sheets.get("material") or sheets.get("stock")
 if not os or not ms: raise ValueError("Workbook must contain Orders and Materials worksheets.")
 odf=_columns(pd.read_excel(book,sheet_name=os),ORDER_ALIASES,"Orders").dropna(how="all")
 mdf=_columns(pd.read_excel(book,sheet_name=ms),MATERIAL_ALIASES,"Materials").dropna(how="all")
 orders=[]
 for _,r in odf.iterrows():
  orders.append(Order(order_id=str(r.order_id).strip(),grade=str(r.grade).strip(),thickness_mm=Decimal(str(r.thickness_mm)),
   product_family=str(r.product_family).strip(),quantity_t=Decimal(str(r.quantity_t)),width_mm=_dec(r.get("width_mm")),mother_coil_width_mm=_dec(r.get("mother_coil_width_mm")),
   min_width_mm=_dec(r.get("min_width_mm")),max_width_mm=_dec(r.get("max_width_mm")),length_m=_dec(r.get("length_m")),
   min_length_m=_dec(r.get("min_length_m")),max_length_m=_dec(r.get("max_length_m")),
   min_lot_weight_t=_dec(r.get("min_lot_weight_t")),max_lot_weight_t=_dec(r.get("max_lot_weight_t")),
   due_date=_date(r.get("due_date")),priority=int(_dec(r.get("priority")) or Decimal("0")),
   process_route=_txt(r.get("process_route")),customer_id=_txt(r.get("customer_id"))))
 materials=[]
 for _,r in mdf.iterrows():
  materials.append(Material(material_id=str(r.material_id).strip(),grade=str(r.grade).strip(),
   thickness_mm=Decimal(str(r.thickness_mm)),product_family=str(r.product_family).strip(),
   available_weight_t=Decimal(str(r.available_weight_t)),width_mm=_dec(r.get("width_mm")),
   length_m=_dec(r.get("length_m")),process_route=_txt(r.get("process_route")),status=_txt(r.get("status")) or "AVAILABLE"))
 return orders,materials

def result_frames(result: PlanningResult, orders: list[Order], materials: list[Material], slitting_rows: list[dict]) -> dict[str,pd.DataFrame]:
 om={o.order_id:o for o in orders}; mm={m.material_id:m for m in materials}
 alloc=[]
 for a in result.allocations:
  o=om[a.order_id]; m=mm.get(a.material_id)
  alloc.append({"Order ID":a.order_id,"Customer":o.customer_id,"Material ID":a.material_id,
   "Material Type":"VIRTUAL / PROJECTED" if a.virtual_material else "ACTUAL","Grade":o.grade,
   "Thickness (mm)":float(o.thickness_mm),"Product Family":o.product_family,
   "Order Width (mm)":float(o.width_mm) if o.width_mm is not None else None,
   "Mother Coil Width (mm)":float(m.width_mm) if m and m.width_mm is not None else (float(o.mother_coil_width_mm) if a.virtual_material and o.mother_coil_width_mm is not None else None),
   "Allocated Weight (t)":float(a.allocated_weight_t),"Due Date":o.due_date})
 order_rows=[]
 for r in result.remainders:
  o=om[r.order_id]
  order_rows.append({"Order ID":r.order_id,"Customer":o.customer_id,"Grade":o.grade,
   "Thickness (mm)":float(o.thickness_mm),"Product Family":o.product_family,
   "Order Width (mm)":float(o.width_mm) if o.width_mm is not None else None,
   "Order Qty (t)":float(r.requested_weight_t),"Allocated (t)":float(r.allocated_weight_t),
   "Unallocated (t)":float(r.unallocated_weight_t),"Status":"SHORTAGE" if r.unallocated_weight_t else "COVERED"})
 bymat={}
 for a in result.allocations: bymat[a.material_id]=bymat.get(a.material_id,Decimal("0"))+a.allocated_weight_t
 dummies={d.material_id:d for d in result.dummy_materials}; mother=[]
 for mid,qty in bymat.items():
  m=mm.get(mid); d=dummies.get(mid); ref=m or d
  mother.append({"Mother Material ID":mid,"Material Type":"VIRTUAL / PROJECTED" if d else "ACTUAL",
   "Grade":ref.grade,"Thickness (mm)":float(ref.thickness_mm),"Product Family":ref.product_family,
   "Mother Coil Width (mm)":float(ref.width_mm) if ref.width_mm is not None else None,
   "Available / Projected (t)":float(m.available_weight_t) if m else float(d.projected_weight_t),
   "Allocated (t)":float(qty),"Remaining (t)":float(m.available_weight_t-qty) if m else 0.0})
 return {"Summary":pd.DataFrame([{"Metric":k,"Value":v} for k,v in result.summary.items()]),
  "Order Summary":pd.DataFrame(order_rows),"Mother Coil Summary":pd.DataFrame(mother),
  "Material Allocation":pd.DataFrame(alloc),"Slitting Plan":pd.DataFrame(slitting_rows),
  "Shortages":pd.DataFrame([r for r in order_rows if r["Unallocated (t)"]>0]),
  "Dummy Material":pd.DataFrame([{"Dummy Material ID":d.material_id,"Source Order":d.source_order_id,
   "Grade":d.grade,"Thickness (mm)":float(d.thickness_mm),"Product Family":d.product_family,
   "Projected Weight (t)":float(d.projected_weight_t),"Is Virtual":True,
   "SAP Creation Status":d.sap_creation_status} for d in result.dummy_materials])}

def write_excel_result(frames: dict[str,pd.DataFrame], output: Any) -> None:
 with pd.ExcelWriter(output,engine="openpyxl") as writer:
  for name,frame in frames.items():
   frame.to_excel(writer,sheet_name=name[:31],index=False); ws=writer.sheets[name[:31]]
   ws.freeze_panes="A2"; ws.auto_filter.ref=ws.dimensions
   for col in ws.columns:
    width=min(max(max(len(str(c.value or "")) for c in col)+2,12),36)
    ws.column_dimensions[col[0].column_letter].width=width

def build_excel_template(output: Any) -> None:
 orders=pd.DataFrame([{"order_id":"SO-1001-10","customer_id":"CUST-01","grade":"CR3","thickness_mm":0.8,
  "product_family":"CR_COIL","quantity_t":12.5,"width_mm":800,"mother_coil_width_mm":1250,"due_date":"2027-01-15","priority":1,"process_route":"SLITTING"}])
 materials=pd.DataFrame([{"material_id":"MC-001","grade":"CR3","thickness_mm":0.8,"product_family":"CR_COIL",
  "available_weight_t":20,"width_mm":1250,"status":"AVAILABLE","process_route":"SLITTING"}])
 with pd.ExcelWriter(output,engine="openpyxl") as writer:
  orders.to_excel(writer,sheet_name="Orders",index=False); materials.to_excel(writer,sheet_name="Materials",index=False)
