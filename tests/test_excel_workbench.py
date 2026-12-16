from decimal import Decimal as D
from io import BytesIO
import pandas as pd

from steel_planning.engine import run_plan
from steel_planning.excel_io import build_excel_template, read_planning_workbook, result_frames, write_excel_result
from steel_planning.models import PlanningMode
from steel_planning.slitting import build_slitting_plan


def test_excel_template_can_be_loaded():
    buffer = BytesIO()
    build_excel_template(buffer)
    buffer.seek(0)
    orders, materials = read_planning_workbook(buffer)
    assert len(orders) == 1
    assert len(materials) == 1
    assert orders[0].order_id == "SO-1001-10"
    assert materials[0].width_mm == D("1250")


def test_slitting_plan_generates_width_combination_for_wide_mother_coil():
    orders = [{
        "order_id": "O-1", "grade": "CR3", "thickness_mm": 0.8,
        "product_family": "CR_COIL", "quantity_t": 10, "width_mm": 600
    }]
    materials = [{
        "material_id": "MC-1", "grade": "CR3", "thickness_mm": 0.8,
        "product_family": "CR_COIL", "available_weight_t": 10, "width_mm": 1250
    }]
    order_frame, material_frame = pd.DataFrame(orders), pd.DataFrame(materials)
    input_file = BytesIO()
    with pd.ExcelWriter(input_file, engine="openpyxl") as writer:
        order_frame.to_excel(writer, sheet_name="Orders", index=False)
        material_frame.to_excel(writer, sheet_name="Materials", index=False)
    input_file.seek(0)
    parsed_orders, parsed_materials = read_planning_workbook(input_file)
    result = run_plan(parsed_orders, parsed_materials, mode=PlanningMode.PRODUCTION)
    patterns = build_slitting_plan(result, parsed_orders, parsed_materials, D("10"))
    assert patterns[0]["Pattern Status"] == "WIDTH FEASIBLE"
    assert patterns[0]["Strip Combination"] == "2 x 600 mm"


def test_result_workbook_contains_required_reporting_sheets():
    buffer = BytesIO()
    build_excel_template(buffer)
    buffer.seek(0)
    orders, materials = read_planning_workbook(buffer)
    result = run_plan(orders, materials, mode=PlanningMode.PROJECTION,
                      projection_mother_width_mm=D("1250"))
    slitting = build_slitting_plan(result, orders, materials, D("10"))
    frames = result_frames(result, orders, materials, slitting)
    output = BytesIO()
    write_excel_result(frames, output)
    output.seek(0)
    workbook = pd.ExcelFile(output)
    assert "Order Summary" in workbook.sheet_names
    assert "Mother Coil Summary" in workbook.sheet_names
    assert "Slitting Plan" in workbook.sheet_names
    assert "Shortages" in workbook.sheet_names
    assert "Dummy Material" in workbook.sheet_names
