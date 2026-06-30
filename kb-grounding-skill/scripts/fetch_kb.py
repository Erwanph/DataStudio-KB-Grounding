#!/usr/bin/env python3
"""
Local KB fetcher — for dev/demo only. NOT uploaded to Data Studio.
On the platform the agent reads KB via googlesheet-mcp.

Credential reading (GOOGLE_APPLICATION_CREDENTIALS / KB_OAUTH_TOKEN) is
exactly what the platform's security scanner flags → excluded from zip.

Usage:
    # Offline cache (no creds required):
    KB_PREFER=local python3 scripts/fetch_kb.py instant
    KB_PREFER=local python3 scripts/fetch_kb.py logistics

    # Live Drive read (requires service account or OAuth token):
    GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa.json python3 scripts/fetch_kb.py instant
    KB_OAUTH_TOKEN=ya29.xxx python3 scripts/fetch_kb.py logistics
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from route import load_manifest

REPO_ROOT = Path(__file__).parent.parent.parent


def fetch_local(topic: str, manifest: dict) -> str:
    """Read the committed offline cache for a topic."""
    entries = manifest.get(topic, {}).get("drive", [])
    results = []
    for entry in entries:
        local_path = entry.get("local")
        if local_path:
            full = REPO_ROOT / local_path
            if full.exists():
                results.append(f"## {entry.get('title', topic)}\n\n{full.read_text()}")
            else:
                results.append(f"## {entry.get('title', topic)}\n\n[local cache not found: {full}]")
    return "\n\n---\n\n".join(results) if results else f"[no local cache for topic: {topic}]"


def fetch_drive(topic: str, manifest: dict) -> str:
    """Fetch live from Google Drive using service account or OAuth token."""
    sa_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    oauth_token = os.environ.get("KB_OAUTH_TOKEN")

    if not sa_path and not oauth_token:
        return "[no credentials: set GOOGLE_APPLICATION_CREDENTIALS or KB_OAUTH_TOKEN]"

    entries = manifest.get(topic, {}).get("drive", [])
    results = []

    for entry in entries:
        sheet_id = entry.get("id")
        title = entry.get("title", topic)
        kind = entry.get("kind", "gsheet")

        if kind == "gsheet" and sheet_id:
            try:
                import urllib.request, json as _json
                if oauth_token:
                    headers = {"Authorization": f"Bearer {oauth_token}"}
                else:
                    # Service account flow (requires google-auth — fallback to cache)
                    return fetch_local(topic, manifest) + "\n[SA flow: install google-auth for live reads]"

                url = f"https://sheets.googleapis.com/v4/spreadsheets/{sheet_id}/values/A1:Z1000"
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req) as resp:
                    data = _json.loads(resp.read())
                rows = data.get("values", [])
                text = "\n".join("\t".join(row) for row in rows)
                results.append(f"## {title}\n\n{text}")
            except Exception as e:
                results.append(f"## {title}\n\n[Drive fetch failed: {e}]")

    return "\n\n---\n\n".join(results) if results else f"[no drive entries for topic: {topic}]"


def fetch(topic: str) -> str:
    manifest = load_manifest()
    if topic not in manifest:
        available = ", ".join(manifest.keys())
        return f"[unknown topic '{topic}' — available: {available}]"

    prefer_local = os.environ.get("KB_PREFER", "").lower() == "local"
    if prefer_local:
        return fetch_local(topic, manifest)
    return fetch_drive(topic, manifest)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: fetch_kb.py <topic>  (or KB_PREFER=local fetch_kb.py <topic>)")
        sys.exit(1)
    print(fetch(sys.argv[1]))
