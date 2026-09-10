---
name: kb-grounding
description: >-
  Grounds SQL/query generation (any Data Studio engine — PrestoSQL, SparkSQL,
  PySpark, ClickHouse, StarRocks), metric definitions, and analysis in the team's
  authoritative Knowledge Base (Google Drive) before answering. Use whenever a
  query concerns business metrics, KPIs, metric definitions, SQL/queries against
  the warehouse, or any of these domains: Instant (instant delivery, quick
  commerce, q-commerce, on-demand, instant GMV, instant orders), or Logistics
  (last-mile, first-mile, shipping, fulfillment, parcels, SLA, delivery time,
  on-time rate, courier, 3PL). Triggers on metric names, table names, "how is X
  defined", "write a query for", "calculate", "GMV", "orders", "SLA". Always
  consult the matching KB doc from Google Drive and cite it; do not invent metric
  formulas, filters, or column names from prior knowledge.
---

# KB Grounding for Data Studio

Data Studio starts fresh every session and runs **multiple query engines** (PrestoSQL,
SparkSQL, PySpark, SparkJAR, ClickHouse, StarRocks, …). The team's metric definitions and
business rules live in a **Google Drive Knowledge Base** (Google Docs / Sheets), not in the
model's weights. Your job: route the query to the right KB topic, **auto-load that topic's
Drive docs through the connected Google MCP** (the analyst never pastes a URL — the doc IDs
are in the manifest), and ground every SQL filter / join / metric formula in those docs —
with citations — rendered in whatever engine the task uses.

Grounding KB evidence into the prompt is the single highest-leverage accuracy lever for
text-to-SQL: on the BIRD benchmark, attaching short external-knowledge "evidence"
snippets lifted GPT-4 execution accuracy from 34.88% to 54.89% (+20 pp). Do not skip
this step for in-scope queries.

## Step 0 — Decide whether to ground (do NOT always retrieve)

Retrieve ONLY when the query touches KB-covered territory. Irrelevant context measurably
hurts answer quality (Lost-in-the-Middle, Adaptive-RAG), so skip grounding for generic
SQL-syntax questions, tooling help, or off-topic asks.

Ground when the query mentions: a metric/KPI, "how is X defined / calculated", a request
to write/fix SQL, or any trigger keyword in the manifest below. If none match → answer
normally and state that no KB topic applied.

## Step 1 — Route the query to a topic (keyword-first)

Read the manifest `references/kb_manifest.yaml`. It maps each topic to `keywords`,
`aliases`, `table_hints`, and the Google Drive `drive` doc IDs/URLs.

Routing logic (cheapest signal first — no extra LLM call):
1. Lowercase the query. Count keyword/alias/table_hint hits per topic.
2. Pick the topic with the most hits as the primary route.
3. If two topics tie or both clear the bar (e.g. "instant last-mile SLA"), this is a
   MULTI-TOPIC query → load BOTH topics' docs (see "Two or more topics").
4. If zero topics hit, do not guess — tell the user no KB topic matched, or proceed
   ungrounded with an explicit caveat.

Do this routing yourself by reading the manifest — no script or external call needed.

## Step 2 — Auto-load the matched topic's Drive docs via MCP (no manual URL)

For each routed topic, take its `drive[]` entries from the manifest and fetch **only
those docs** through the connected Google MCP server. The doc IDs come from the manifest,
so you never ask the analyst for a link.

- **Google Sheets KB docs** (`kind: gsheet`) → read with the workspace's
  **`googlesheet-mcp`** server (already connected under CoE Data Platform), using the
  sheet ID/URL from the manifest.
- **Google Docs KB docs** (`kind: gdoc`) → read with the connected Google Drive MCP
  server (see `references/SETUP.md` to add one if absent), using the doc ID/URL.
- If no Google MCP is connected, do NOT try to read credentials or fetch the doc yourself.
  Tell the analyst to enable `googlesheet-mcp` (or add a Drive MCP) per `references/SETUP.md`,
  then retry.

Load only the matched topic's docs (never the whole KB — distractors lower accuracy). KB
topics are well under the ~200k-token threshold where inlining beats vector RAG (Anthropic
Contextual Retrieval). Put the loaded definitions near the START of your working context;
mid-context facts are recalled worse (Lost-in-the-Middle).

## Step 3 — Self-check the doc actually covers the query (Self-RAG critique)

Before grounding, verify the loaded doc actually DEFINES the metric/topic asked about. If
it does not (wrong doc, stale section, metric absent): re-route, search the Drive doc for
the specific metric name, or abstain and tell the user the KB has no definition for it.
Never ground SQL on a doc that doesn't contain the relevant rule.

## Step 4 — Grounding contract (REQUIRED for every in-scope answer)

When you generate SQL/query code, explain a metric, or do analysis, you MUST:

1. **Use KB definitions verbatim.** Metric formulas, filters (status codes, test-account
   exclusions), date logic, and column/table names come from the KB doc — not from priors.
   If the KB says "GMV excludes cancelled and test orders", your SQL MUST include those
   filters. **KB definitions are engine-agnostic — they never change with the dialect.**
2. **Render in the task's selected engine/dialect.** Data Studio runs PrestoSQL, SparkSQL,
   PySpark, SparkJAR, ClickHouse, StarRocks, etc. — use the engine the analyst picked in the
   Language selector (or that they name). Keep the KB logic identical; only adapt syntax.
   Example — week truncation: PrestoSQL `date_trunc('week', grass_date)`, SparkSQL
   `date_trunc('WEEK', grass_date)`, ClickHouse `toStartOfWeek(grass_date)`; for PySpark
   emit DataFrame code. Use `COUNT(DISTINCT ...)` where supported. Match the KB's
   column/table names exactly. If the engine is unclear, ask or default to PrestoSQL.
3. **Cite every grounded claim** inline:
   `-- [KB: Instant_Metrics | <drive_id> | section: GMV]`
   For prose: `(source: Instant_Metrics §GMV)`. Citing is not the same as grounding — the
   cited section must actually entail the claim (ALCE found ~50% of cited generations were
   not fully supported).
4. **Map analyst jargon → KB term → column** using the doc's synonym/value sections (BIRD's
   four evidence types: numeric-reasoning, domain, synonym, value-illustration).
5. **Flag gaps & self-correct.** If a needed metric/filter is NOT in the KB, say so and mark
   that part of the SQL as an assumption — do not silently invent it. After drafting, re-read
   the grounded definitions and confirm each filter/join/aggregate traces to a cited passage.

Output template:
```
Topic(s) routed: <Instant|Logistics|both>
KB docs used: <title | drive_id>, ...
Engine: <PrestoSQL|SparkSQL|PySpark|ClickHouse|StarRocks>
SQL/code:
  <query in the task's engine, with inline -- [KB: ...] citations on grounded lines>
Grounding notes:
  - <metric> defined as <formula> (source: <doc §section>)
  - Assumptions / gaps: <anything NOT covered by KB>
```

## Two or more topics (Instant + Logistics)

The manifest defines ≥2 topics, so cross-domain queries are first-class:
- "Instant order on-time rate" hits Instant (instant, order) AND Logistics (on-time rate,
  SLA) → load BOTH topics' docs.
- Ground each part of the SQL in its owning topic's doc and cite both (Instant doc for the
  order/GMV definition, Logistics doc for the SLA/on-time formula). If the two docs conflict
  on a shared term, surface the conflict rather than picking one silently.

## Limits (be honest)

- Routing is keyword-based: novel jargon with no manifest keyword will miss. Keep
  `keywords`/`aliases` current; a low-confidence route falls back to asking the user.
- No semantic recall: pure-keyword routing can't catch paraphrases sharing no vocabulary
  with the manifest. Accepted tradeoff for zero infra. Upgrade path: contextual embeddings
  + BM25 + rerank (Anthropic Contextual Retrieval: 49% fewer retrieval failures, 67% with
  rerank) exposed as a retrieval MCP — routing and this contract stay unchanged.
- Grounding ≠ correctness: if the KB doc itself is stale, faithful SQL is still wrong. Keep
  the manifest doc IDs pointed at the canonical, maintained Drive docs.
