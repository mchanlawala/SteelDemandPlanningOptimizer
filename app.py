"""Streamlit Excel upload and planning workbench."""
from __future__ import annotations
from io import BytesIO
from decimal import Decimal
import pandas as pd
import streamlit as st
from steel_planning.engine import run_plan
from steel_planning.excel_io import read_planning_workbook,result_frames,write_excel_result,build_excel_template
from steel_planning.models import PlanningMode
from steel_planning.slitting import build_slitting_plan

st.set_page_config(page_title="Steel Demand Planning Optimizer",page_icon="🏭",layout="wide")
st.title("🏭 Steel Demand Planning Optimizer")
st.caption("One planning engine for Projection Planning and Production Planning")
with st.sidebar:
 st.header("Planning configuration")
 label=st.radio("Planning mode",["Projection Planning","Production Planning"])
 mode=PlanningMode.PROJECTION if label.startswith("Projection") else PlanningMode.PRODUCTION
 trim=st.number_input("Slitting trim allowance (mm)",min_value=0.0,value=10.0,step=1.0)
 projected_width=st.number_input("Projected mother-coil width (mm)",min_value=1.0,value=1250.0,step=10.0,disabled=(mode is PlanningMode.PRODUCTION))
 st.info("Projection creates virtual dummy material for residual demand. Production uses actual stock only.")
template=BytesIO(); build_excel_template(template); template.seek(0)
st.download_button("Download Excel input template",template.getvalue(),"steel_planning_input_template.xlsx",
 mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
uploaded=st.file_uploader("Upload planning workbook (.xlsx)",type=["xlsx"])
st.markdown("Workbook must contain Orders and Materials worksheets. Required columns: order_id, grade, thickness_mm, product_family, quantity_t; and material_id, grade, thickness_mm, product_family, available_weight_t.")
if uploaded:
 signature=hash(uploaded.getvalue())
 if st.session_state.get("upload_signature") != signature:
  for key in ["plan_excel","plan_result","plan_frames","plan_mode"]:
   st.session_state.pop(key,None)
  st.session_state["upload_signature"]=signature
 try:
  orders,materials=read_planning_workbook(uploaded)
  c1,c2,c3=st.columns(3); c1.metric("Order lines",len(orders)); c2.metric("Material lots",len(materials))
  c3.metric("Open demand (t)",f"{sum((o.quantity_t for o in orders),Decimal('0')):,.3f}")
  with st.expander("Preview uploaded orders"):
   st.dataframe(pd.DataFrame([{"Order":o.order_id,"Grade":o.grade,"Thickness":float(o.thickness_mm),
    "Family":o.product_family,"Width":float(o.width_mm) if o.width_mm else None,"Open Qty (t)":float(o.quantity_t)} for o in orders]),use_container_width=True)
  if st.button("Run planning engine",type="primary",use_container_width=True):
   with st.spinner("Allocating material and generating slitting proposals..."):
    result=run_plan(orders,materials,mode=mode,projection_mother_width_mm=Decimal(str(projected_width)) if mode is PlanningMode.PROJECTION else None)
    slitting=build_slitting_plan(result,orders,materials,Decimal(str(trim)))
    frames=result_frames(result,orders,materials,slitting); buffer=BytesIO()
    write_excel_result(frames,buffer); st.session_state["plan_excel"]=buffer.getvalue()
    st.session_state["plan_result"]=result; st.session_state["plan_frames"]=frames; st.session_state["plan_mode"]=mode.value
  if st.session_state.get("plan_mode")==mode.value and "plan_result" in st.session_state:
   result=st.session_state["plan_result"]; frames=st.session_state["plan_frames"]
   st.subheader("Planning results")
   vals=st.columns(4)
   vals[0].metric("Allocated (t)",f"{sum((a.allocated_weight_t for a in result.allocations),Decimal('0')):,.3f}")
   vals[1].metric("Unallocated (t)",f"{sum((r.unallocated_weight_t for r in result.remainders),Decimal('0')):,.3f}")
   vals[2].metric("Mother materials",len(frames["Mother Coil Summary"]))
   vals[3].metric("Slitting patterns",len(frames["Slitting Plan"]))
   tabs=st.tabs(["Order Summary","Mother Coil Summary","Slitting Plan","Material Allocation","Shortages"])
   for tab,name in zip(tabs,["Order Summary","Mother Coil Summary","Slitting Plan","Material Allocation","Shortages"]):
    with tab: st.dataframe(frames[name],use_container_width=True,hide_index=True)
   st.download_button("Download complete planning output (.xlsx)",st.session_state["plan_excel"],
    f"steel_{mode.value}_planning_result.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
 except Exception as exc:
  st.error(f"Planning failed: {exc}"); st.exception(exc)
else:
 st.info("Upload an Excel workbook to start. Both modes share the same grade, thickness and product-family checks.")
