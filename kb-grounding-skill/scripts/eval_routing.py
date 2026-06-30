#!/usr/bin/env python3
"""
Score routing accuracy against the golden eval set.
Zero dependencies — stock python3 only.

Usage:
    python3 scripts/eval_routing.py
    python3 scripts/eval_routing.py --verbose

Exits non-zero if exact-match accuracy < 100% (CI-friendly).
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from route import load_manifest, route

GOLDEN_PATH = Path(__file__).parent.parent / "references" / "golden_eval.jsonl"


def load_golden(path: Path = GOLDEN_PATH):
    cases = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            cases.append(json.loads(line))
    return cases


def evaluate(verbose: bool = False):
    manifest = load_manifest()
    cases = load_golden()

    correct = 0
    per_label_tp = defaultdict(int)
    per_label_fp = defaultdict(int)
    per_label_fn = defaultdict(int)

    for case in cases:
        query = case["query"]
        expected = set(case["expected"])
        predicted = set(route(query, manifest))
        match = predicted == expected
        if match:
            correct += 1
        note = case.get("note", "")
        if verbose:
            status = "✓" if match else "✗"
            print(f"{status} [{', '.join(sorted(expected)) or 'none':20s}] "
                  f"→ [{', '.join(sorted(predicted)) or 'none':20s}]  {query[:60]}"
                  + (f"  [{note}]" if note else ""))
        for label in expected | predicted:
            if label in expected and label in predicted:
                per_label_tp[label] += 1
            elif label in predicted:
                per_label_fp[label] += 1
            elif label in expected:
                per_label_fn[label] += 1

    total = len(cases)
    acc = correct / total * 100

    labels = sorted(set(per_label_tp) | set(per_label_fp) | set(per_label_fn))
    f1s = []
    for label in labels:
        tp = per_label_tp[label]
        fp = per_label_fp[label]
        fn = per_label_fn[label]
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        f1s.append(f1)

    macro_f1 = sum(f1s) / len(f1s) * 100 if f1s else 0.0

    print(f"\nExact-match accuracy : {acc:.1f}% ({correct}/{total})"
          f"   Macro F1 : {macro_f1:.1f}%")

    if acc < 100.0:
        sys.exit(1)


if __name__ == "__main__":
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    evaluate(verbose=verbose)
