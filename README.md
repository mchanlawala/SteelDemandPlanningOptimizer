# Steel Demand Planning Optimizer

A shared optimisation foundation for steel service-centre **Projection Planning** and **Production Planning**.

## Planning modes

- **Projection**: allocate compatible existing material first, then create clearly marked *virtual/dummy planning material* for residual demand. These records are planning proposals only; they are not physical inventory. The adapter emits SAP-ready staging records but never calls SAP or creates SAP orders.
- **Production**: allocate only actual, available material to compatible orders. No dummy material is generated. Unallocated quantities are reported as shortages.

Both modes use the same mandatory compatibility rules for **grade, thickness and product family**, plus optional width, length, weight and process constraints.

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
steel-plan examples/orders.json examples/materials.json --mode projection --output out-projection
steel-plan examples/orders.json examples/materials.json --mode production --output out-production
pytest
```

## Important behaviour

The same `run_plan()` engine is used for both modes. It processes orders by due date, priority and stable order ID, then ranks compatible material candidates deterministically. A physical material lot can be split across orders, but its available weight is decremented after allocation and cannot be consumed twice.

| Behaviour | Projection | Production |
|---|---|---|
| Use existing compatible material | Yes | Yes |
| Mandatory grade/thickness/product-family match | Yes | Yes |
| Generate virtual material for residual demand | Yes | No |
| Report shortage as unallocated | No (virtually pegged) | Yes |
| SAP staging output | Projection only; not posted | No |

## Scope of this starter release

This is a deterministic, quantity-based material allocation baseline. It does **not** yet implement mother-coil cutting patterns, slitting optimisation, CTL nesting, rolling mill capacity planning, machine sequencing, or SAP posting. Width checks currently use a direct width/range match. A wider mother coil is not assumed to be slittable into a narrow order until a dedicated cutting-pattern feasibility engine is added.

Input units: tonnes for weights, millimetres for width/thickness, and metres for length. `available_weight_t` must already exclude allocations, reservations, quality holds, and blocked stock. See `docs/data-model.md` for the input contract.

## SAP boundary

Projection dummy materials are virtual pegging references (`is_virtual=true`, `sap_creation_status=NOT_SENT`). `sap_staging_projection_only.json` is an approval/staging artifact, **not** an instruction to create physical stock or post an order automatically. SAP integration and order creation require a separate validated adapter and business approval.
