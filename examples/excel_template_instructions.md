# Excel input template

Create an .xlsx workbook with two worksheets named Orders and Materials.

## Orders worksheet

Required: order_id, grade, thickness_mm, product_family, quantity_t.

Optional: width_mm, min_width_mm, max_width_mm, length_m, min_length_m, max_length_m, due_date, priority, process_route, customer_id, min_lot_weight_t, max_lot_weight_t.

## Materials worksheet

Required: material_id, grade, thickness_mm, product_family, available_weight_t.

Optional: width_mm, length_m, process_route, status.

Use actual mother-coil width in Materials and required finished strip width in Orders. Weights are tonnes; thickness and width are mm; length is metres. The app creates a downloadable template.

The initial slitting output is a width-feasibility proposal only. It does not yet model plant-specific knife limits, edge trim rules, coil diameter, mother-coil length, strip weight limits or line capacity.
