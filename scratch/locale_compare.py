"""Phase 97 step 3: compare a fresh relaid-out tree with the repo version relaid out the same way.

    python scratch/locale_compare.py <fresh-tree> <repo-tree> [--show N] [--csv out.csv]

Prints: pages only in one tree, pages identical, pages that differ, and for the differing ones a
count of the changed-line kinds (a crude label per line pair) plus N sample diffs.
"""
import collections
import csv
import difflib
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
args = sys.argv[1:]
show = int(args[args.index("--show") + 1]) if "--show" in args else 0
out_csv = args[args.index("--csv") + 1] if "--csv" in args else None
fresh, repo = Path(args[0]), Path(args[1])
f = {p.relative_to(fresh).as_posix() for p in fresh.rglob("*.md")}
r = {p.relative_to(repo).as_posix() for p in repo.rglob("*.md")}
print("only fresh", len(f - r), sorted(f - r)[:5])
print("only repo", len(r - f), sorted(r - f)[:5])


def kind(a: str, b: str) -> str:
    if a.replace("&#92;", "\\") == b.replace("&#92;", "\\") or b.replace("&#92;", "\\") == a.replace("&#92;", "\\"):
        return "backslash form (R002)"
    if "madcap" in (a + b).lower():
        return "MadCap tag (R005)"
    if "](" in a + b and a.split("](")[0] == b.split("](")[0]:
        return "link target"
    if a.strip() == "" or b.strip() == "":
        return "blank line / added or removed line"
    return "text"


same = 0
kinds = collections.Counter()
pages_by_kind = collections.defaultdict(set)
samples = []
rows = []
for rel in sorted(f & r):
    a = (repo / rel).read_text(encoding="utf-8").splitlines()
    b = (fresh / rel).read_text(encoding="utf-8").splitlines()
    if a == b:
        same += 1
        continue
    page_kinds = collections.Counter()
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        olds, news = a[i1:i2], b[j1:j2]
        for k in range(max(len(olds), len(news))):
            x = olds[k] if k < len(olds) else ""
            y = news[k] if k < len(news) else ""
            page_kinds[kind(x, y)] += 1
    for k, n in page_kinds.items():
        kinds[k] += n
        pages_by_kind[k].add(rel)
    rows.append({"page": rel, **{k: page_kinds[k] for k in page_kinds}})
    if len(samples) < show:
        samples.append((rel, list(difflib.unified_diff(a, b, "repo", "fresh", n=0, lineterm=""))[:14]))
print("identical", same, "| differ", len(rows))
for k, n in kinds.most_common():
    print(f"  {k:38} {n:6} lines on {len(pages_by_kind[k]):5} pages")
for rel, d in samples:
    print("\n==", rel)
    print("\n".join(x[:220] for x in d))
if out_csv:
    keys = ["page"] + sorted(kinds)
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
