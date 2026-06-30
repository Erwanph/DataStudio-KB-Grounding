#!/usr/bin/env python3
"""
Deterministic keyword router — mirrors the SKILL.md routing logic.
Zero dependencies: no PyYAML, no pip install required.

Usage:
    python3 scripts/route.py "Instant GMV last week"
    python3 scripts/route.py "instant orders that missed the last-mile SLA"
"""

import re
import sys
from pathlib import Path

MANIFEST_PATH = Path(__file__).parent.parent / "references" / "kb_manifest.yaml"


def _mini_parse(text: str) -> dict:
    """Minimal YAML parser for the manifest structure (no PyYAML needed)."""
    topics = {}
    current_topic = None
    current_list_key = None
    in_drive = False
    current_drive_entry = {}

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.lstrip()
        indent = len(line) - len(stripped)

        if stripped.startswith("#") or not stripped:
            continue

        # Top-level topics block
        if line.startswith("topics:"):
            continue

        # Topic name (2-space indent, ends with colon, no dash)
        if indent == 2 and stripped.endswith(":") and not stripped.startswith("-"):
            current_topic = stripped[:-1]
            topics[current_topic] = {
                "keywords": [],
                "aliases": [],
                "table_hints": [],
                "drive": [],
            }
            current_list_key = None
            in_drive = False
            continue

        if current_topic is None:
            continue

        # List-key headers (keywords/aliases/table_hints/drive)
        if indent == 4 and stripped.endswith(":") and not stripped.startswith("-"):
            key = stripped[:-1]
            if key in ("keywords", "aliases", "table_hints", "drive"):
                current_list_key = key
                if key == "drive":
                    in_drive = True
                    if current_drive_entry:
                        topics[current_topic]["drive"].append(current_drive_entry)
                        current_drive_entry = {}
                else:
                    in_drive = False
            continue

        # Drive list entries
        if in_drive and indent == 6 and stripped.startswith("- "):
            if current_drive_entry:
                topics[current_topic]["drive"].append(current_drive_entry)
            current_drive_entry = {}
            rest = stripped[2:]
            if ":" in rest:
                k, v = rest.split(":", 1)
                current_drive_entry[k.strip()] = v.strip()
            continue

        if in_drive and indent == 8 and ":" in stripped and not stripped.startswith("-"):
            k, v = stripped.split(":", 1)
            k = k.strip()
            if k not in ("covers",):
                current_drive_entry[k.strip()] = v.strip()
            continue

        # Simple list items for keywords/aliases/table_hints
        if (
            not in_drive
            and current_list_key in ("keywords", "aliases", "table_hints")
            and indent == 6
            and stripped.startswith("- ")
        ):
            topics[current_topic][current_list_key].append(stripped[2:].strip())
            continue

    # Flush last drive entry
    if current_topic and current_drive_entry:
        topics[current_topic]["drive"].append(current_drive_entry)

    return topics


def load_manifest(path: Path = MANIFEST_PATH) -> dict:
    return _mini_parse(path.read_text())


def _contains(query: str, term: str) -> bool:
    """Word-boundary-aware match so 'sla' doesn't hit inside 'translate'."""
    pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
    return bool(re.search(pattern, query))


def route(query: str, manifest: dict) -> list[str]:
    """Return list of matched topic names (empty = no match)."""
    q = query.lower()
    scores = {}
    for topic, data in manifest.items():
        hits = 0
        for signal in data.get("keywords", []) + data.get("aliases", []) + data.get("table_hints", []):
            if _contains(q, signal.lower()):
                hits += 1
        if hits > 0:
            scores[topic] = hits
    if not scores:
        return []
    max_hits = max(scores.values())
    return [t for t, h in scores.items() if h == max_hits or h >= 1]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: route.py <query>")
        sys.exit(1)
    query = " ".join(sys.argv[1:])
    manifest = load_manifest()
    result = route(query, manifest)
    print(", ".join(result) if result else "none")
