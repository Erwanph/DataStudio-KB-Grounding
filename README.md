# KB Grounding for Data Studio

> **Data Studio Memory for Knowledge Base**
> A plug-and-play Data Studio Skill that automatically retrieves the right Knowledge Base
> docs from Google Drive and grounds every SQL query, metric explanation, and analysis in
> them — so analysts never paste background context again.

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![Routing accuracy](https://img.shields.io/badge/routing%20accuracy-100%25%20(30%2F30)-brightgreen)
![Engines](https://img.shields.io/badge/engines-PrestoSQL%20%7C%20SparkSQL%20%7C%20PySpark%20%7C%20ClickHouse%20%7C%20StarRocks-orange)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## How it works

```mermaid
flowchart TD
    A([Analyst query]) --> B{Step 0\nGate}

    B -->|Generic SQL syntax\nor off-topic| C([Answer normally\nno retrieval])
    B -->|Metric · KPI · SQL\nor topic keyword| D[Step 1\nKeyword Router]

    D --> E{Topic match?}
    E -->|instant| F[(Instant_KB\nGoogle Sheet)]
    E -->|logistics| G[(Logistics_KB\nGoogle Sheet)]
    E -->|both| H[(Instant_KB\n+\nLogistics_KB)]
    E -->|none| I([No KB topic matched\n& tell analyst])

    F & G & H --> J[Step 2\nauto-load via\ngooglesheet-mcp]
    J --> K{Step 3\nSelf-check}

    K -->|Doc defines metric| L[Step 4\nGround SQL verbatim\nfrom KB]
    K -->|Doc missing metric| M([Re-route or\nabstain with caveat])

    L --> N[Step 5\nInline citations\nFlag gaps]
    N --> O([KB-grounded SQL\n+ Grounding notes])

    style O fill:#22c55e,color:#fff
    style C fill:#94a3b8,color:#fff
    style I fill:#f59e0b,color:#fff
    style M fill:#f59e0b,color:#fff
```

### What the output looks like

```sql
-- [KB: Instant_KB | 1mJq8Hs9... | section: Instant GMV]
SELECT country_id, SUM(gmv_local * fx_to_usd) AS instant_gmv_usd
FROM dwd_instant_order
WHERE is_test_order = FALSE              -- [KB: §Business_Rules | test-account exclusion]
  AND order_status IN (3, 4, 5)         -- [KB: §Business_Rules | order status map]
  AND grass_date >= date_trunc('week', CURRENT_DATE) - INTERVAL '7' DAY
GROUP BY country_id ORDER BY instant_gmv_usd DESC;
```

*Every grounded line carries a citation. Anything not in the KB is flagged as an explicit assumption.*

---

## Quick start — prove it works locally (no setup, no dependencies)

```bash
git clone <this repo> && cd datastudio-kb-memory

# 1. Prove the router scores 100% on the bundled golden set:
python3 kb-grounding-skill/scripts/eval_routing.py
#  → Exact-match accuracy : 100.0% (30/30)   Macro F1 : 100.0%

# 2. Route a free-text query:
python3 kb-grounding-skill/scripts/route.py "Instant GMV last week, write the SQL"
#  → instant

python3 kb-grounding-skill/scripts/route.py "instant orders that missed the last-mile SLA"
#  → instant, logistics

# 3. See the grounded KB context the agent would inject:
python3 KB_PREFER=local kb-grounding-skill/scripts/fetch_kb.py instant
```

Stock `python3` only — no `pip install`, no Google auth required.

---

## Deploy to Data Studio

> Full guide: [`kb-grounding-skill/references/SETUP.md`](kb-grounding-skill/references/SETUP.md)

### Step 1 — Point the manifest at your Google Drive KB Sheets

Edit [`references/kb_manifest.yaml`](.claude/skills/kb-grounding/references/kb_manifest.yaml).
For each topic, set `id:` to your Google Sheet ID (the long string in `spreadsheets/d/<THIS>/edit`).
Tune `keywords` / `aliases` to how your analysts talk.

```yaml
# Example — replace with your real IDs
topics:
  instant:
    drive:
      - id: YOUR_INSTANT_SHEET_ID
        title: Instant_KB
        kind: gsheet
  logistics:
    drive:
      - id: YOUR_LOGISTICS_SHEET_ID
        title: Logistics_KB
        kind: gsheet
```

### Step 2 — Install the skill

**AI Setting → Skills → + New Skill → Upload**

Drop **`kb-grounding-skill.zip`** (SKILL.md + manifest + SETUP — no scripts, passes the security scanner).

- Type: **Project** (team) or Personal
- Applied Projects: **All projects**
- Click **Create**

*Prefer typing? Use **Manual Create** and paste from [`MANUAL_CREATE.md`](kb-grounding-skill/references/MANUAL_CREATE.md).*

### Step 3 — Confirm Google MCP is connected

**AI Setting → MCP** → make sure **`googlesheet-mcp`** is ON.
Share each KB Sheet with `data-suite@shopee-data-engineering.iam.gserviceaccount.com` (Viewer) — one-time per sheet.

### Step 4 — Verify

In the agent chat, type `/` → confirm **kb-grounding** appears, then ask:

```
Buatkan query Instant GMV per country minggu lalu
```

Expected: routes to `instant` → loads Instant_KB via MCP → SQL with `is_test_order = FALSE`, `order_status IN (3,4,5)` and `-- [KB: ...]` citations.

---

## What's in the box

```
datastudio-kb-memory/
│
├─ kb-grounding-skill.zip          ← UPLOAD THIS to Data Studio → Skills → New Skill
│                                     (3 files: SKILL.md + manifest + SETUP.md)
│
├─ kb-grounding-skill              ← source of the zip
│  ├─ SKILL.md                     ← auto-trigger description + 5-step grounding contract
│  ├─ references/
│  │  ├─ kb_manifest.yaml          ← topic → keywords + Drive doc IDs  (only file analysts edit)
│  │  ├─ SETUP.md                  ← install guide (in zip)
│  │  ├─ MANUAL_CREATE.md          ← paste-ready fields for Manual Create path
│  │  └─ golden_eval.jsonl         ← 31 query→topic test cases (local dev/CI only)
│  └─ scripts/
│     ├─ route.py                  ← deterministic zero-dep keyword router
│     ├─ fetch_kb.py               ← local KB fetcher (Drive API / offline cache — dev only)
│     └─ eval_routing.py           ← scores routing accuracy + macro-F1 (CI-friendly)
│
├─ kb_drive_upload/
│  ├─ Instant_KB.xlsx              ← upload to Drive → Open as Google Sheet
│  └─ Logistics_KB.xlsx            ← upload to Drive → Open as Google Sheet
│
├─ knowledge_base_samples/         ← sample KB docs (reference for what the Sheets should contain)
│  ├─ instant/
│  └─ logistics/
│
├─ DEV.md                          ← local dev & CI guide (scripts are NOT uploaded to platform)
└─ .mcp.json                       ← MCP config for local Claude Code testing
```

---

## Supported KB source types

The skill reads through whichever MCP server is connected in **AI Setting → MCP**.

| `kind` in manifest | MCP required | Status |
|--------------------|-------------|--------|
| `gsheet` | `googlesheet-mcp` | ✅ Already connected (CoE Data Platform) |
| `confluence` | `confluence-mcp` | ✅ Already connected |
| `gdoc` / `pdf` (in Drive) | Google Drive MCP | ➕ Add via + New MCP → Streamable HTTP |

To add a new source: (1) connect the MCP, (2) add `kind: <type>` entry to the manifest, (3) re-upload zip.

---

## Acceptance criteria

| # | Criterion | How this solution meets it |
|---|---|---|
| 1 | Auto-retrieve relevant KB doc(s) — no manual URL | Skill auto-triggers on topic keywords; keyword router selects topic; MCP loads only that topic's docs |
| 2 | KB grounds SQL / metric explanations / analysis | 5-rule grounding contract in `SKILL.md`: verbatim KB formulas, KB-only columns, inline citations, explicit gap flags |
| 3 | Reusable artifact (skill / rule / MCP config) | Data Studio Skill (`SKILL.md`) + grounding agent rule + MCP config (`.mcp.json`) — drop `.claude/` into any repo |
| 4 | Works for ≥2 KB topics | Instant + Logistics, with full multi-topic support; adding a 3rd topic = one YAML block, no code change |
| 5 | Setup / installation instructions | This README + `references/SETUP.md` (4 steps, no infra, no scripts required at runtime) |

---

## Upgrade path

The grounding contract is a **stable seam**. When a topic's KB outgrows ~200k tokens, swap
the inline-fetch step for a hybrid-retrieval MCP backend (contextual embeddings + BM25 + RRF
+ rerank — Anthropic Contextual Retrieval cuts retrieval failures 49%, 67% with a reranker).
Routing, the contract, and citation protocol stay unchanged.

---

## License

MIT License — see [`LICENSE`](LICENSE).

Copyright (c) 2026 Erwan Poltak Halomoan — Shopee BI - Center of Excellence
