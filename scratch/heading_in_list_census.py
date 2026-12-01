"""Census: Markdown headings indented inside a list item (AEM drops them and what follows). Read-only, origin/wip.

    python scratch/heading_in_list_census.py   ->  reports/heading-in-list-<date>.csv
"""
import csv, re, subprocess, sys, collections
from datetime import date
from pathlib import Path
ROOTS = [Path("C:/github/tibco-docs-aem"), Path("C:/github/ibi-docs-aem")]
HEAD = re.compile(r"^( {2,})(#{1,6}) \S")
FENCE = re.compile(r"^\s*(```|~~~)")
rows = []
for root in ROOTS:
    for repo in sorted(root.glob("en-us-*-userdocs")):
        if not (repo / ".git").exists() or "spotfire" in repo.name: continue
        files = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "origin/wip", "en-us"], capture_output=True, text=True).stdout.split("\n")
        files = [f for f in files if f.endswith(".md") and "/online-help/" in f and "/unfiled/" not in f]
        if not files: continue
        data = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], input=("\n".join(f"origin/wip:{f}" for f in files) + "\n").encode(), capture_output=True).stdout
        i = 0
        for f in files:
            nl = data.index(b"\n", i); size = int(data[i:nl].split()[2]); body = data[nl + 1:nl + 1 + size].decode("utf-8", "replace"); i = nl + 1 + size + 1
            fence = False; hits = []
            for n, line in enumerate(body.splitlines(), 1):
                if FENCE.match(line): fence = not fence; continue
                if fence: continue
                m = HEAD.match(line)
                if m: hits.append(n)
            if hits:
                parts = f.split("/")
                rows.append({"repo": repo.name, "product": parts[1], "version": parts[3], "page": "/".join(parts[4:]), "headings_in_lists": len(hits), "first_line": hits[0]})
out = Path("C:/github/docushift-tool/reports") / f"heading-in-list-{date.today().isoformat()}.csv"
with open(out, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["repo", "product", "version", "page", "headings_in_lists", "first_line"]); w.writeheader(); w.writerows(rows)
by = collections.Counter(r["repo"] for r in rows); vers = collections.defaultdict(set)
for r in rows: vers[r["repo"]].add((r["product"], r["version"]))
for k, n in by.most_common(): print(f"{k:45} {n:5} pages {len(vers[k]):4} versions")
print("total", len(rows), "pages ->", out)
