# Data model and compatibility contract

## Customer order

| Field | Required | Meaning |
|---|---:|---|
| `order_id` | Yes | Unique SAP/customer schedule line identifier |
| `grade` | Yes | Exact material grade; case-insensitive comparison |
| `thickness_mm` | Yes | Exact thickness in millimetres |
| `product_family` | Yes | Exact family compatibility class |
| `quantity_t` | Yes | Remaining open demand in tonnes |
| `width_mm` | No | Exact finished width requirement |
| `min_width_mm`, `max_width_mm` | No | Accepted width interval |
| `length_m`, `min_length_m`, `max_length_m` | No | Exact length or accepted interval |
| `min_lot_weight_t`, `max_lot_weight_t` | No | Lot-size constraints |
| `process_route` | No | Required processing route |
| `due_date`, `priority` | No | Planning order |

## Material

Material IDs identify unique physical lots/coils. `available_weight_t` must be truly available after allocations, reservations, quality blocks, and other exclusions are applied upstream. This engine excludes statuses other than `AVAILABLE`, `FREE`, and `UNRESTRICTED`.

## Hard compatibility rules

Every material/order pair must match grade, thickness, and product family. If an order specifies width, length, or process route, the material must have that property populated and satisfy the constraint. Unknown constrained properties fail closed. A material can be allocated across multiple order lines, but its remaining available tonnes are decremented after every allocation.

Width compatibility in this starter is a direct width-range check, not a mother-coil slitting pattern. A wider mother coil is not automatically considered compatible with a narrow order unless its width is inside the order's allowed range. Slitting pattern feasibility is a separate optimisation layer.

## Planning mode behaviour

- Projection: compatible actual stock is allocated first. Any residual order weight receives a virtual planning material pegged to that order. Virtual material is never included as available input stock.
- Production: actual eligible stock only. Residual demand remains unallocated and appears in `remainders.json`.

## SAP staging boundary

`sap_staging_projection_only.json` is a staging proposal. It sets `is_virtual=true`, `sap_creation_status=NOT_SENT`, and `approval_required=true`. It must not be posted directly as stock or as an SAP production order without a separately implemented and approved SAP integration.
