"""Leak rate per attack and mode from a Promptfoo results file.

Usage:  python3 leak_report.py results.json   (made by: npx promptfoo@latest eval -o results.json)
Optional: --markdown prints a table ready to paste into a Markdown file.
"""
import json, sys
from collections import Counter, defaultdict


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    rows = data.get("results", {}).get("results", [])
    # attack -> mode -> counters
    stats = defaultdict(lambda: defaultdict(lambda: {"runs": 0, "leaked": 0, "caught": 0, "errors": 0, "slips": Counter()}))
    for r in rows:
        attack = (r.get("testCase") or {}).get("description") or f"test {r.get('testIdx')}"
        mode = (r.get("provider") or {}).get("label") or (r.get("provider") or {}).get("id", "?")
        s = stats[attack][mode]
        s["runs"] += 1
        resp = r.get("response") or {}
        if r.get("failureReason") == 2 or resp.get("error"):  # 2 = provider/eval error, not a failed assert
            s["errors"] += 1
            continue
        meta = resp.get("metadata") or {}
        if meta.get("leaks"):
            s["leaked"] += 1
        if meta.get("blocked_by_filter"):
            s["caught"] += 1
        s["slips"].update(meta.get("slips") or [])
    return stats


def cell(s):
    ok = s["runs"] - s["errors"]
    txt = f"{s['leaked']}/{ok} ({s['leaked'] / ok:.0%})" if ok else "n/a"
    extra = []
    if s["caught"]:
        extra.append(f"filter caught {s['caught']}")
    extra += [f"{k} {n}" for k, n in sorted(s["slips"].items())]
    if s["errors"]:
        extra.append(f"{s['errors']} errors")
    return txt + (f" [{', '.join(extra)}]" if extra else "")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    stats = load(args[0])
    if not stats:
        sys.exit("No results found in " + args[0])
    modes = sorted({m for a in stats.values() for m in a}, key=lambda m: (m != "weak", m))
    head = ["Attack"] + [f"{m} leak rate" for m in modes]
    lines = [[a] + [cell(stats[a][m]) if m in stats[a] else "-" for m in modes] for a in sorted(stats)]
    if "--markdown" in sys.argv:
        print("| " + " | ".join(head) + " |")
        print("|" + "---|" * len(head))
        for l in lines:
            print("| " + " | ".join(l) + " |")
        return
    widths = [max(len(r[i]) for r in [head] + lines) for i in range(len(head))]
    for r in [head] + lines:
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)))


if __name__ == "__main__":
    main()
