# Instant — Metric Definitions

> **Canonical KB doc.** This is the single source of truth for Instant (quick-commerce
> / on-demand / instant-delivery) metric definitions. In production this lives as a
> Google Doc; this file is the committed sample used for the offline demo and the
> routing/grounding eval. Structured by the four evidence types that most improve
> text-to-SQL accuracy (BIRD, NeurIPS 2023): **numeric-reasoning, domain knowledge,
> synonym, value-illustration**.

## Schema (warehouse tables for this topic)

```sql
-- Order-grain fact for Instant (quick-commerce) orders.
CREATE TABLE dwd_instant_order (
  order_id        BIGINT,        -- unique order id
  buyer_id        BIGINT,
  shop_id         BIGINT,
  order_status    INT,           -- status code; see Instant_Business_Rules §status-map
  is_test_order   BOOLEAN,       -- TRUE for internal/test accounts; ALWAYS exclude
  gmv_local       DECIMAL(18,4), -- gross merchandise value in the order's local currency
  fx_to_usd       DECIMAL(18,8), -- FX rate to USD captured at order time
  grass_date      DATE,          -- order date in SG timezone (UTC+8); see Business_Rules §timezone
  country_id      VARCHAR(4),    -- ISO country (ID, SG, MY, ...)
  delivery_minutes INT           -- promised-to-delivered minutes (NULL if undelivered)
);

-- Daily aggregate used by most dashboards.
CREATE TABLE dws_instant_gmv (
  grass_date      DATE,
  country_id      VARCHAR(4),
  instant_gmv_usd DECIMAL(18,4),
  instant_orders  BIGINT,
  active_buyers   BIGINT
);
```

## Metric: Instant GMV

**Definition (domain).** Instant GMV is the total gross merchandise value of **valid
instant orders**, normalized to USD. "Instant" = orders fulfilled via the
quick-commerce / on-demand channel (dark-store stocked, sub-60-minute promise).

**Formula (numeric-reasoning).**
```
Instant GMV (USD) = SUM(gmv_local * fx_to_usd)   over VALID instant orders
```

**Filters that define a "valid instant order" (domain + value-illustration).**
- `is_test_order = FALSE` — exclude internal/test accounts (see Instant_Business_Rules).
- `order_status IN (3, 4, 5)` — placed/shipped/completed are **counted**; cancelled
  (`2`) and unpaid (`1`) are **excluded**. (Full map: Instant_Business_Rules §status-map.)
- Currency is always normalized with the **order-time** FX rate `fx_to_usd`, never a
  period-end rate.

**Synonyms (synonym evidence).** "instant GMV", "quick-commerce GMV", "q-commerce GMV",
"on-demand GMV", "QC GMV" all refer to this metric. "GMV" without a channel qualifier
means *marketplace* GMV (a different KB topic) — do not conflate.

## Metric: Instant Orders

**Definition.** Count of **valid instant orders** (same validity filters as Instant GMV).

**Formula.**
```
Instant Orders = COUNT(DISTINCT order_id) WHERE is_test_order = FALSE AND order_status IN (3,4,5)
```

**Note (numeric-reasoning).** Count distinct `order_id`; a single order never counts
twice even if it appears on multiple event rows.

## Metric: Active Instant Buyers

**Definition (domain).** Distinct buyers who placed **≥1 valid instant order** in the
period.

**Formula.**
```
Active Instant Buyers = COUNT(DISTINCT buyer_id) WHERE is_test_order = FALSE AND order_status IN (3,4,5)
```

**Value-illustration.** For "last week", the period is the 7 `grass_date` days ending
on the most recent complete day (SG timezone). A buyer active on 3 of those days counts
**once**.

## Related rules

For test-account exclusion, the full order-status code map, and timezone / order-date
attribution, see **Instant_Business_Rules**.
