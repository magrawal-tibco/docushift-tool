"""Exact R002 count for every published version (read-only).

`repair census` counts raw `git grep` matches for versions never recorded as fixed,
code samples included, so R002 reads `needed` almost everywhere. This reads only the
files the pattern matches and counts with R002's own `detect` (prose only), grouped
by (repo, product folder, segment). Nothing is written except the CSV.

    python scratch/r002_exact_census.py <out.csv> <target-dir> [<target-dir> ...]
"""
import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

from docushift.repairs.r002_escapes import R002

out = sys.argv[1]
counts, files = Counter(), Counter()
for target in map(Path, sys.argv[2:]):
    for repo in sorted(p for p in target.iterdir() if (p / ".git").exists()):
        found = subprocess.run(["git", "-C", str(repo), "grep", "-l", "-z", "-E", R002.pattern, "--", "*.md"],
                               capture_output=True, text=True, encoding="utf-8").stdout
        for rel in filter(None, found.split("\0")):
            parts = Path(rel).parts
            if len(parts) < 5:
                continue
            text = (repo / rel).read_text(encoding="utf-8", errors="replace")
            n = R002.detect(text)
            if n:
                key = (repo.name, parts[1], parts[2], parts[3])
                counts[key] += n
                files[key] += 1
with open(out, "w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["repo", "product", "doc_class", "segment", "places", "files"])
    for key, n in sorted(counts.items()):
        writer.writerow([*key, n, files[key]])
print(f"{sum(counts.values())} prose places in {sum(files.values())} files, {len(counts)} version folders")
for key, n in counts.most_common(15):
    print(n, files[key], *key)
