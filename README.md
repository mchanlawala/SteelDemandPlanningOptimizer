# Steel Demand Planning Optimizer

Excel-driven steel service-centre planning workbench with a shared engine for Projection Planning and Production Planning.

## Run the Excel application

Python 3.11+ is required.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[app,dev]"
streamlit run app.py
```

Upload an Excel workbook containing two worksheets: Orders and Materials. Download the starter workbook from the application. Select Projection Planning or Production Planning, run the engine, review the order summary, mother-coil summary, slitting proposal, material allocation and shortages, then download the multi-sheet Excel result.

## Workbook contract

Orders required columns: order_id, grade, thickness_mm, product_family, quantity_t.
Optional: customer_id, width_mm, mother_coil_width_mm, min_width_mm, max_width_mm, length_m, min_length_m, max_length_m, due_date, priority, process_route, min_lot_weight_t, max_lot_weight_t.

Materials required columns: material_id, grade, thickness_mm, product_family, available_weight_t.
Optional: width_mm, length_m, process_route, status.

Weights are metric tonnes; widths and thickness are mm; lengths are metres. Materials width means mother-coil/stock width. Order width means required finished strip width.

## Planning modes

- Projection: allocate existing compatible material first. Residual demand is represented by virtual dummy planning material. The planner does not enter a projected mother-coil width manually. Projection dummy material uses the order-level mother_coil_width_mm field when supplied from the source workbook. Dummy material is not physical stock and the SAP staging status remains NOT_SENT.
- Production: allocate actual available compatible stock only. No dummy material is created; residual demand is reported as shortage.
- Both modes share mandatory grade, thickness and product-family checks. A mother coil wider than the finished order width is allowed as a slitting candidate.

## Output workbook

The downloadable result contains Summary, Order Summary, Mother Coil Summary, Material Allocation, Slitting Plan, Shortages and Dummy Material worksheets. The screen also displays the main planning tables.

## Important optimisation boundary

The current slitting worksheet is a **width-feasibility proposal**, not a certified executable shop-floor slitting schedule. It estimates a width combination against a mother-coil width and trim allowance. It does not yet enforce line-specific knife limits, minimum strip width, side trim rules, coil length/diameter, strip weight, telescoping, quality restrictions, line capacity, campaign sequencing or exact pattern-run quantities. Do not release it directly to production.

The allocation baseline is deterministic and quantity-based; it is not yet a global MILP/column-generation solution. Mother-coil demand is currently represented by order-pegged virtual records using the configured projection width; aggregation of residual demand into optimal standard mother-coil campaigns is a subsequent optimisation phase.

## Tests

```bash
pytest
```
