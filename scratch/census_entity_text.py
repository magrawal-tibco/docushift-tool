"""Phase 89 step 2 (read-only): source text that literally shows an entity name.

Input: a list of source files whose HTML holds `&amp;name;` / `&amp;#n;` (from rg).
Each file is parsed with the converter's own parser. A run counts when it sits in
visible text (not `<pre>`, `<code>`, a script or a comment) and the version is
published (`_sync_status` synced in config/versions.csv). Pages converted before
12 Nov wrote such a run unescaped, so AEM shows its character instead (DOCOPS-360).

    python scratch/census_entity_text.py <file-list> <out.csv>
"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from docushift.transforms.markdown import is_text, parse

RUN = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
SKIP = {"pre", "code", "script", "style", "samp", "kbd", "tt"}
published = {(r["slug"], r["version"]) for r in
             csv.DictReader(open("config/versions.csv", encoding="utf-8-sig"))
             if r["_sync_status"] in ("synced", "out-of-date")}

out, per_version, files = [], Counter(), Counter()
for line in open(sys.argv[1], encoding="utf-8"):
    path = Path(line.strip())
    parts = path.parts  # families/<family>/extracted/<slug>/<version>/...
    if len(parts) < 6:
        continue
    slug, version = parts[3], parts[4]
    if (slug, version) not in published:
        continue
    try:
        soup = parse(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        continue
    hits = 0
    for node in soup.find_all(string=True):
        if not is_text(node) or any(p.name in SKIP for p in node.parents):
            continue
        for match in RUN.finditer(str(node)):
            text = " ".join(str(node).split())
            out.append((slug, version, "/".join(parts[5:]), match.group(0), text[:160]))
            hits += 1
    if hits:
        per_version[(slug, version)] += hits
        files[(slug, version)] += 1

with open(sys.argv[2], "w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["slug", "version", "source", "run", "text"])
    writer.writerows(out)
print(f"{len(out)} runs in {sum(files.values())} source pages, {len(per_version)} published versions")
for (slug, version), count in per_version.most_common(25):
    print(f"{count:6d} runs {files[(slug, version)]:5d} pages  {slug} {version}")
