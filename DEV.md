# Local dev & testing (NOT part of the uploaded skill)

The Data Studio skill bundle (`kb-grounding-skill.zip`) ships **markdown + a YAML manifest
only** — no executable scripts — so it passes the platform's security review. The Python
helpers below live in the repo for local development, proof, and CI; they are **not**
uploaded and are **not** required at runtime (on the platform the agent loads KB via MCP).

## Scripts (`kb-grounding-skill/scripts/`)

- `route.py` — deterministic keyword router; mirrors the SKILL.md routing logic.
- `eval_routing.py` — scores routing on `references/golden_eval.jsonl` (zero deps).
- `fetch_kb.py` — optional local fetcher (Drive API via service account / OAuth token, or
  offline cache). Reads credentials from env, so it is **deliberately excluded** from
  the uploaded skill — that pattern is exactly what the platform's secret scanner flags.

```bash
# From repo root:
python3 kb-grounding-skill/scripts/eval_routing.py
python3 kb-grounding-skill/scripts/route.py "instant orders that missed the last-mile SLA"
KB_PREFER=local python3 kb-grounding-skill/scripts/fetch_kb.py instant   # offline cache, no creds
```

## Rebuilding the upload bundle (scripts excluded)

```bash
cd kb-grounding-skill
rm -f ../kb-grounding-skill.zip
zip -r -X ../kb-grounding-skill.zip SKILL.md references/kb_manifest.yaml references/SETUP.md \
  --exclude '*.pyc' --exclude '__pycache__/*' --exclude '.DS_Store'
```

The bundle must contain only: `SKILL.md`, `references/kb_manifest.yaml`, `references/SETUP.md`.

## `.mcp.json`

For local Claude Code testing only. Data Studio configures MCP through its **MCP** tab, not
this file. Replace the placeholder URL with the actual internal Shopee MCP server URL.
