# Logistics — Metric Definitions

> **Canonical KB doc** for the Logistics topic (last-mile / first-mile / shipping /
> fulfillment / SLA / courier / 3PL). Sample/offline version of the production Google
> Doc. Structured by BIRD's four evidence types.

## Schema (warehouse tables for this topic)

```sql
-- Parcel-level shipment events (one row per status event).
CREATE TABLE dwd_parcel_event (
  parcel_id      BIGINT,
  order_id       BIGINT,
  carrier_code   VARCHAR(16),   -- 3PL code; see Logistics_SLA_Reference for code->name
  lane           VARCHAR(32),   -- origin->destination region lane
  country_id     VARCHAR(4),
  event_type     VARCHAR(24),   -- 'pickup','in_transit','delivered','failed_delivery',...
  event_time     TIMESTAMP,     -- event timestamp (UTC)
  grass_date     DATE           -- attribution date, SG timezone (UTC+8)
);

-- Daily SLA aggregate.
CREATE TABLE dws_logistics_sla (
  grass_date      DATE,
  lane            VARCHAR(32),
  carrier_code    VARCHAR(16),
  delivered_cnt   BIGINT,
  ontime_cnt      BIGINT,
  failed_cnt      BIGINT,
  shipped_cnt     BIGINT
);
```

## Metric: On-Time Delivery Rate (OTD / on-time rate)

**Definition (domain).** Share of delivered parcels whose **delivery lead time** met
the **SLA threshold** for their lane. The SLA threshold (in hours) is lane/region
specific — see **Logistics_SLA_Reference**.

**Formula (numeric-reasoning).**
```
On-Time Rate = ontime_delivered_parcels / total_delivered_parcels
where a parcel is "on time" if  delivery_lead_time_hours <= sla_threshold_hours[lane]
```

**Filters (domain).**
- Denominator is **delivered** parcels only (`event_type = 'delivered'`); parcels still
  in transit are excluded.
- A parcel is counted once at its **final** delivered event.

**Synonyms (synonym evidence).** "on-time rate", "OTD", "on-time delivery", "SLA
attainment", "on-time %", "delivery performance" all mean this metric.

## Metric: Delivery Lead Time

**Definition (domain).** Hours from the **clock-start** event to the **clock-stop**
event for a parcel.
- **Clock start** = `event_type = 'pickup'` (first-mile pickup), **not** order
  placement.
- **Clock stop** = `event_type = 'delivered'`.

**Formula (numeric-reasoning).**
```
delivery_lead_time_hours = (delivered_event_time - pickup_event_time) / 3600 seconds
```

**Value-illustration.** A parcel picked up Mon 09:00 and delivered Tue 09:00 has a
lead time of 24.0 hours. If the lane SLA is 48h, it is **on time**.

## Metric: Failed-Delivery Rate

**Definition.** Share of delivery attempts that failed.

**Formula.**
```
Failed-Delivery Rate = failed_delivery_parcels / (delivered_parcels + failed_delivery_parcels)
where failed = COUNT(event_type = 'failed_delivery')
```

**Domain note.** A parcel can have multiple `failed_delivery` events before a final
`delivered`; for the rate, count a parcel as failed only if it has **no** later
`delivered` event.

## Related references

SLA thresholds by lane/region and the carrier/3PL code→name mapping live in
**Logistics_SLA_Reference** (a Google Sheet).
