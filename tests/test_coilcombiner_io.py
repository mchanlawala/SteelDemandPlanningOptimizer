from decimal import Decimal as D
from io import BytesIO
import pandas as pd

from steel_planning.coilcombiner_io import read_coilcombiner_workbook, read_cpo_constraints

def test_coilcombiner_input_and_cpo_exact_match():
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        pd.DataFrame([{"PLAN_ID":1,"SCENARIO_TYPE":0}]).to_excel(writer, sheet_name="Planning Parameter", index=False, startrow=1)
        pd.DataFrame([{"MOTHER_BATCH_NUMBER":"MC-1","PARENT_BATCH_NUMBER":"MC-1","BATCH_NUMBER":"MC-1",
            "GRADE":"G1","PRODUCT_FAMILY":"F1","THICKNESS":0.8,"WIDTH":1250,"WEIGHT":20000,
            "LENGTH":1000,"AGE":1,"DATE":"2026-01-01","STOCK_TYPE":"COIL","COIL_STATUS":"RM"}]).to_excel(
                writer, sheet_name="Material", index=False, startrow=1)
        pd.DataFrame([{"ORDER_NUMBER":"SO-1","ORDER_LINE_NUMBER":10,"GRADE":"G1","PRODUCT_FAMILY":"F1",
            "ORDER_DATE":"2026-01-01","THICKNESS":0.8,"WIDTH":800,"WEIGHT":12000,"MIN_WEIGHT":10000,
            "MAX_WEIGHT":14000,"FG_MIN_WEIGHT":5000,"FG_MAX_WEIGHT":7000,"LENGTH":1000,
            "MIN_LENGTH":900,"MAX_LENGTH":1100,"FG_MIN_LENGTH":100,"FG_MAX_LENGTH":200,
            "ORDER_TYPE":"COIL","DELIVERY_DATE":"2026-02-01","MOTHER_COIL_WIDTH":1250}]).to_excel(
                writer, sheet_name="Order", index=False, startrow=1)
        pd.DataFrame([{"NUMBER":1,"GRADE":"G1","PRODUCT_FAMILY":"F1","THICKNESS":0.8,
            "MIN_WIDTH":700,"MAX_WIDTH":1300,"MIN_WEIGHT":10000,"MAX_WEIGHT":30000,
            "MIN_LENGTH":500,"MAX_LENGTH":2000,"MIN_FG_LENGTH":100,"MAX_FG_LENGTH":500,
            "DENSITY":7850,"SIDE_TRIM":5}]).to_excel(writer, sheet_name="CPO Constraint", index=False, startrow=1)
    buffer.seek(0)
    orders, materials = read_coilcombiner_workbook(buffer)
    assert len(orders) == 1 and len(materials) == 1
    assert orders[0].order_id == "SO-1-10"
    assert orders[0].quantity_t == D("12.0")
    assert orders[0].mother_coil_width_mm == D("1250")
    assert materials[0].available_weight_t == D("20.0")
    assert materials[0].status == "AVAILABLE"
    cpo, audit = read_cpo_constraints(buffer, orders)
    assert len(cpo) == 1
    assert audit.iloc[0]["CPO Rule Status"] == "MATCHED"
