# Manual Create — paste-ready fields

For **Data Studio → AI Setting → Skills → + New Skill → Manual Create**.
Copy each block into the matching field. Replace `REPLACE_WITH_*` with your real Google
Drive doc IDs before saving. (The **Upload** path is preferred — it keeps the manifest
bundled — but this works when you'd rather paste.)

---

## Skill name
```
kb-grounding
```

## Skill Description
```
Grounds SQL/query generation (any Data Studio engine — PrestoSQL, SparkSQL, PySpark,
ClickHouse, StarRocks), metric definitions, and analysis in the team's authoritative
Knowledge Base (Google Drive) before answering. Use whenever a query
concerns business metrics, KPIs, metric definitions, SQL/queries against the warehouse,
or any of these domains: Instant (instant delivery, quick commerce, q-commerce,
on-demand, instant GMV, instant orders), or Logistics (last-mile, first-mile, shipping,
fulfillment, parcels, SLA, delivery time, on-time rate, courier, 3PL). Triggers on metric
names, table names, "how is X defined", "write a query for", "calculate", "GMV", "orders",
"SLA". Always consult the matching Google Drive KB doc and cite it; do not invent metric
formulas, filters, or column names from prior knowledge.
```

## Skill Detail
```md
# KB Grounding (multi-engine)

Data Studio starts fresh every session and runs multiple engines (PrestoSQL, SparkSQL,
PySpark, SparkJAR, ClickHouse, StarRocks). Metric definitions and business rules live in the
Google Drive Knowledge Base, not in your weights. Route the query to a topic, auto-load
that topic's Drive doc(s) via the connected Google MCP (you already know the IDs from the
table below — never ask the analyst for a URL), and ground every SQL filter / join / metric
formula in those docs, with citations, rendered in whatever engine the task uses.

## Topic → Google Drive doc registry (edit the IDs)
- Topic **instant** — keywords: instant, quick commerce, q-commerce, on-demand,
  instant gmv, instant order(s), dark store, 10-minute delivery; tables: dwd_instant_order,
  dws_instant_gmv. Doc:
  - Instant_KB (gsheet) id=REPLACE_WITH_INSTANT_KB_SHEET_ID
    (tabs: Metrics, Business_Rules, Schema)
- Topic **logistics** — keywords: logistics, last-mile, first-mile, shipping, fulfillment,
  parcel(s), sla, delivery time, on-time rate, courier, 3pl, lead time; tables:
  dwd_parcel_event, dws_logistics_sla. Doc:
  - Logistics_KB (gsheet) id=REPLACE_WITH_LOGISTICS_KB_SHEET_ID
    (tabs: Metrics, SLA_Thresholds, Carrier_Map, Schema)

## Workflow
0. **Gate** — ground only when the query is about a metric/KPI, a definition, or writing/
   fixing SQL. Generic Presto-syntax or off-topic → answer normally, no retrieval.
1. **Route** — lowercase the query, count keyword/table hits per topic, pick the highest.
   If two topics tie, load BOTH. If none hit, say so (don't guess).
2. **Auto-load via MCP** — read the routed topic's docs by ID through the connected Google
   MCP: Sheets (`kind gsheet`) via `googlesheet-mcp`; Docs (`kind gdoc`) via the Drive MCP.
   Load ONLY the matched topic's docs.
3. **Self-check** — confirm the doc actually defines the asked metric; if not, re-search or
   abstain. Never ground on a doc missing the rule.
4. **Ground (engine-aware)** — use KB formulas, filters, date logic, and column/table names
   VERBATIM (these are engine-agnostic). Render SQL in the task's selected engine: PrestoSQL
   date_trunc('week', grass_date) / SparkSQL date_trunc('WEEK', ...) / ClickHouse
   toStartOfWeek(...) / PySpark DataFrame code. COUNT(DISTINCT ...) where supported. If the
   engine is unclear, ask or default to PrestoSQL.
5. **Cite & flag** — inline `-- [KB: <doc> | <id> | §section]` on every grounded line; for
   prose `(source: <doc> §section)`. Mark anything NOT in the KB as an explicit assumption —
   never silently invent a filter or column.

## Output
Topic(s) routed; KB docs used (title | id); engine; the query with inline [KB: ...] citations;
Grounding notes listing each metric's formula+source and any assumptions/gaps.

## Why
Attaching KB evidence is the top text-to-SQL accuracy lever (BIRD: 34.88%→54.89%, +20pp).
Load only the matched topic (irrelevant context hurts — Lost-in-the-Middle). Skip retrieval
when nothing matches (Self-RAG/Adaptive-RAG).
```

## Type
`Personal` (just you) — or `Project` for a team rollout.

## Applied Projects
`All projects` (or scope to your BI project).
