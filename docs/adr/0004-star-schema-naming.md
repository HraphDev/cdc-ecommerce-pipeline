# ADR 0004 – Star schema naming convention

- **Status**: Accepted
- **Date**: 2026-12-12
- **Context**: Session 5 of the PFA B05 project (star schema modeling).

## Context

Two naming conventions appeared in earlier documents:

- Session 2 specification: `fact_order_items`, `dim_customer`,
  `dim_product`, `dim_seller`, `dim_date`.
- README / architecture draft: `fct_orders`, `dim_customers`,
  `dim_products`, `dim_dates`.

We must pick one before writing any marts model.

## Decision

Adopt the **Session 2 convention**, which was already validated by the
supervisor:

- Fact table: `fact_order_items` (plural, one row per order line).
- Dimensions: `dim_customer`, `dim_product`, `dim_seller`, `dim_date`
  (singular).

Rationale:

- Matches the validated specification.
- Singular dimension names read naturally in joins
  (`fact_order_items` joined to `dim_product`).
- Plural fact name reflects the grain (many rows per order).
- Aligns with Kimball & Ross, *The Data Warehouse Toolkit*.

## Consequences

- Positive: no ambiguity for readers, consistent with the spec, easy to
  extend (future `fact_*` tables).
- Negative: minor — some BI tools auto-pluralize; we will not rely on that.
- Neutral: file names in `models/marts/` will follow the same convention.

## Alternatives considered

- `fct_orders` / `dim_customers`: rejected because it diverges from the
  validated spec and pluralizing dimensions reads oddly in joins.