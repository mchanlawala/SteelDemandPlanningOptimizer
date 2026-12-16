# Excel data model and compatibility contract

## Workbook sheets

The input workbook must contain Orders and Materials worksheets. The app provides a downloadable example template. Column aliases are accepted for common labels such as Order No, Open Qty, Coil ID, Mother Coil Width and Stock Weight.

## Orders

Required: order_id, grade, thickness_mm, product_family, quantity_t.

Optional: customer_id, width_mm, min_width_mm, max_width_mm, length_m, min_length_m, max_length_m, due_date, priority, process_route, min_lot_weight_t, max_lot_weight_t.

## Materials

Required: material_id, grade, thickness_mm, product_family, available_weight_t.

Optional: width_mm, length_m, process_route, status.

Material width is mother-coil/stock width. Order width is finished strip width. Therefore, a mother coil wider than the order strip is eligible for downstream slitting if it is at least as wide as the requested strip. This only establishes basic width eligibility; it does not prove a complete multi-strip pattern is feasible.

## Hard compatibility

Every material/order pair must match grade, thickness and product family. Material status must be AVAILABLE, FREE or UNRESTRICTED. If an order constrains length or route, missing material attributes fail closed. Available material weight must already exclude reservations, allocated, blocked and quality-hold stock.

## Planning mode behaviour

Projection allocates actual compatible material first, then creates virtual dummy planning material for residual demand using the configured projected mother-coil width. Production uses actual eligible stock only and reports unallocated demand as shortages.

## Output

The result workbook includes summary, order-level allocation, mother-coil/material summary, slitting proposal, shortage and dummy-material tabs. Virtual dummy material is explicitly marked and its SAP status remains NOT_SENT.

## Slitting proposal limitations

The initial pattern is width-only. It does not validate knife count, minimum slit width, trim rules, coil length, coil diameter, strip weight, line capability/capacity, pattern-run quantities or scheduling. It is a planning aid for review, not a production release.
