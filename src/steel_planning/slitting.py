"""First-pass width-only slitting pattern proposals."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
from functools import lru_cache
from .models import Allocation, Material, Order, PlanningResult

def build_slitting_plan(result: PlanningResult, orders: list[Order], materials: list[Material],
                        trim_allowance_mm: Decimal=Decimal("10"), max_strips: int=20) -> list[dict]:
    om={o.order_id:o for o in orders}; mm={m.material_id:m for m in materials}
    dm={d.material_id:d for d in result.dummy_materials}; grouped=defaultdict(list)
    for a in result.allocations:
        if om[a.order_id].width_mm is not None:
            grouped[a.material_id].append(a)
    rows=[]
    for mid,allocs in grouped.items():
        mat=mm.get(mid); dummy=dm.get(mid); stock=mat.width_mm if mat else dummy.width_mm
        if stock is None:
            rows.append({"Mother Material ID":mid,"Pattern Status":"WIDTH MISSING","Mother Width (mm)":None,
                         "Trim (mm)":None,"Utilisation (%)":None,"Strip Combination":"Mother coil width not supplied"})
            continue
        demand=defaultdict(lambda:Decimal("0"))
        for a in allocs: demand[a.order_id]+=a.allocated_weight_t
        demand_by_width=defaultdict(lambda:Decimal("0"))
        for oid,qty in demand.items(): demand_by_width[om[oid].width_mm]+=qty
        widths=sorted(demand_by_width,key=lambda w:(-demand_by_width[w],-w))[:12]
        widths=sorted(widths,reverse=True)
        usable=max(Decimal("0"),stock-trim_allowance_mm)
        # Work in 0.1 mm units. Memoized bounded unbounded-knapsack gives the fullest
        # width combination while limiting the number of strips.
        capacity=int((usable*10).to_integral_value())
        units=[max(1,int((w*10).to_integral_value())) for w in widths]
        @lru_cache(maxsize=None)
        def best(i: int, remaining: int, strips_left: int) -> int:
            if i>=len(units) or remaining<=0 or strips_left<=0: return 0
            skip=best(i+1,remaining,strips_left)
            take=0
            if units[i]<=remaining: take=units[i]+best(i,remaining-units[i],strips_left-1)
            return max(skip,take)
        counts={}; remaining=capacity; strips_left=max_strips
        for i,wunit in enumerate(units):
            count=0
            while strips_left>0 and wunit<=remaining:
                take_value=wunit+best(i,remaining-wunit,strips_left-1)
                skip_value=best(i+1,remaining,strips_left)
                if take_value<skip_value: break
                if take_value==skip_value and wunit+best(i,remaining-wunit,strips_left-1)==0: break
                count+=1; remaining-=wunit; strips_left-=1
            if count: counts[widths[i]]=count
        used=sum((w*n for w,n in counts.items()),Decimal("0"))
        combo=" + ".join(f"{n} x {w} mm" for w,n in sorted(counts.items(),reverse=True)) or "No feasible pattern"
        rows.append({"Mother Material ID":mid,"Pattern Status":"WIDTH FEASIBLE" if used else "NO FEASIBLE PATTERN",
            "Mother Width (mm)":float(stock),"Trim (mm)":float(stock-used),
            "Utilisation (%)":round(float(used/stock*100),2) if stock else None,
            "Strip Combination":combo,"Orders in Pattern":", ".join(sorted(demand)),
            "Allocated Demand (t)":float(sum(demand.values(),Decimal("0"))),
            "Note":"Width-only proposal. Optimises width fill for the selected order widths; it is not validated against knife, edge-trim, length, coil-weight or line-capacity constraints."})
    return rows
