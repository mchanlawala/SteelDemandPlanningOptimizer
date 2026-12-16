"""First-pass width-only slitting pattern proposals."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
from .models import Allocation, Material, Order, PlanningResult

def build_slitting_plan(result: PlanningResult, orders: list[Order], materials: list[Material],
                        trim_allowance_mm: Decimal=Decimal("10"), max_strips: int=20) -> list[dict]:
 om={o.order_id:o for o in orders}; mm={m.material_id:m for m in materials}
 dm={d.material_id:d for d in result.dummy_materials}; grouped=defaultdict(list)
 for a in result.allocations:
  if om[a.order_id].width_mm is not None: grouped[a.material_id].append(a)
 rows=[]
 for mid,allocs in grouped.items():
  mat=mm.get(mid); dummy=dm.get(mid); stock=mat.width_mm if mat else dummy.width_mm
  if stock is None:
   rows.append({"Mother Material ID":mid,"Pattern Status":"WIDTH MISSING","Mother Width (mm)":None,
    "Trim (mm)":None,"Utilisation (%)":None,"Strip Combination":"Mother coil width not supplied"}); continue
  demand=defaultdict(lambda:Decimal("0"))
  for a in allocs: demand[a.order_id]+=a.allocated_weight_t
  widths=sorted({om[oid].width_mm for oid in demand},reverse=True); usable=stock-trim_allowance_mm
  best={}; best_used=Decimal("0")
  def visit(i,used,counts):
   nonlocal best,best_used
   if used>best_used: best_used=used; best=counts.copy()
   if i>=len(widths): return
   w=widths[i]
   if w<=0: return
   limit=min(max_strips,int((usable-used)//w))
   for n in range(limit,-1,-1):
    if n: counts[w]=n
    else: counts.pop(w,None)
    visit(i+1,used+w*n,counts)
   counts.pop(w,None)
  visit(0,Decimal("0"),{})
  combo=" + ".join(f"{n} x {w} mm" for w,n in sorted(best.items(),reverse=True)) or "No feasible pattern"
  rows.append({"Mother Material ID":mid,"Pattern Status":"WIDTH FEASIBLE" if best_used else "NO FEASIBLE PATTERN",
   "Mother Width (mm)":float(stock),"Trim (mm)":float(stock-best_used),
   "Utilisation (%)":round(float(best_used/stock*100),2) if stock else None,"Strip Combination":combo,
   "Orders in Pattern":", ".join(sorted(demand)),"Allocated Demand (t)":float(sum(demand.values(),Decimal("0"))),
   "Note":"Width-only proposal; not yet validated against knife, edge trim, length, coil weight or line capacity."})
 return rows
