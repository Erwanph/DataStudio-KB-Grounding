# Instant — Business Rules

> Canonical business-rule doc for the Instant topic. Pairs with **Instant_Metrics**.
> Provides the value-illustration and domain evidence (status codes, exclusions,
> timezone) that SQL must encode.

## §test-accounts — Test / internal account exclusion

Every Instant metric **must exclude test orders**. The warehouse marks them with
`dwd_instant_order.is_test_order = TRUE`. Test orders come from:
- internal QA / load-test buyer accounts,
- employee sandbox shops,
- synthetic monitoring orders.

**Rule:** always add `AND is_test_order = FALSE`. Never report GMV/orders/buyers
without it — test traffic can inflate a country's daily GMV by double digits during
load tests.

## §status-map — Order status code → state (value-illustration)

| `order_status` | State      | Counts toward GMV/orders? |
|----------------|------------|---------------------------|
| 1              | unpaid     | ❌ no                     |
| 2              | cancelled  | ❌ no                     |
| 3              | placed     | ✅ yes                    |
| 4              | shipped    | ✅ yes                    |
| 5              | completed  | ✅ yes                    |
| 6              | refunded   | ❌ no (net of refunds)    |

**Rule:** "valid instant order" = `order_status IN (3, 4, 5)`. Refunded (`6`) is
excluded because Instant GMV is reported **net of refunds**.

## §timezone — Order-date attribution

- `grass_date` is the order date in **Singapore time (UTC+8)**, regardless of the
  buyer's country. This is the company-standard reporting calendar ("grass date").
- "Today" / "yesterday" / "last week" are all evaluated on `grass_date`, **not** on
  any UTC or local-country timestamp.
- **Rule:** date filters use `grass_date`. Do not derive the date from a raw
  `create_time` UTC column.

## §currency — Currency normalization

- Report Instant GMV in **USD** using the **order-time** FX rate `fx_to_usd` stored on
  the order row. Do not apply a single period-end rate across the whole period.
