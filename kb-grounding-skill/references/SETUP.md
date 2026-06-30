# Setup — KB Grounding Skill for Data Studio (datasuite.shopee.io/studio)

Zero standing infra, no scripts, no installs. Three steps: (1) point the manifest at your
Drive KB Sheets, (2) install the skill, (3) make sure a Google MCP is connected so the
agent can auto-load the docs.

All UI paths are in **Data Studio → AI Setting** (Rules · Skills · MCP · Personalization).

---

## 1. Point the manifest at your real Drive Sheets

Edit `references/kb_manifest.yaml`. For each topic, set the `id:` to your Google **Sheet**
ID (the long string in `docs.google.com/spreadsheets/d/<THIS_ID>/edit`) and keep
`kind: gsheet`. Tune `keywords`/`aliases`/`table_hints` to how your analysts talk. This
manifest is the routing registry the agent reads to know *which* Drive doc to auto-load for
a topic — so analysts never paste a URL.

> KB content lives in Google Sheets so the workspace's existing **`googlesheet-mcp`** can
> read it with no new setup. One Sheet per topic (tabs: Metrics / Business_Rules / Schema).

## 2. Install the skill — AI Setting → Skills → **+ New Skill**

- **Upload** (recommended): drop **`kb-grounding-skill.zip`** (SKILL.md at root +
  `references/`). The bundle contains **no executable scripts** — markdown + a YAML manifest
  only, so it passes the security review.
- **Type:** `Project` (team) or `Personal`. **Applied Projects:** `All projects`.
- Click **Create**. *(Or use **Manual Create** and paste from [`MANUAL_CREATE.md`](MANUAL_CREATE.md).)*

## 3. Connect a Google MCP — AI Setting → MCP

The agent auto-loads KB docs through MCP (it never reads credentials itself).

- **KB in Google Sheets:** confirm **`googlesheet-mcp`** is enabled (already connected under
  CoE Data Platform). Make sure its account has **view** access to your KB Sheets.
- **KB in Google Docs:** add a Drive MCP via **+ New MCP** → Transport `Streamable HTTP` →
  Server URL of your Drive MCP → read-only auth header → **Test** → **Add**.

## 4. Verify

In the agent chat, type `/` and confirm **kb-grounding** is listed, then ask:
> "Write the Instant GMV by country for last week."

Expected: routes to **Instant** → loads the Instant Sheet via MCP → SQL (in the task's
engine) that includes the KB filters (e.g. `is_test_order = FALSE`,
`order_status IN (3,4,5)`) with inline `-- [KB: ...]` citations.

## Adding a 3rd+ topic

Append a block under `topics:` in the manifest (keywords/aliases/table_hints + the Sheet
`id`), re-zip, and re-upload (or edit the manual skill). No code, no scripts.
