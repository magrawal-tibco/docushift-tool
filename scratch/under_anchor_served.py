"""For pages listed by pages_under_anchor_rows.py, report whether the latest English check found them on staging.
Usage: python scratch/under_anchor_served.py C:/tmp/under_anchor.tsv"""
import collections
import csv
import glob
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
rows = [line.rstrip("\n").split("\t") for line in open(sys.argv[1], encoding="utf-8")]
by = collections.defaultdict(set)
for d, _t, u, _p in rows:
    by[d].add(u)
tot = collections.Counter()
miss = []
for d, pages in by.items():
    parts = d.split("/")
    slug, ver = parts[2], parts[4].replace("-", ".")
    fs = [f for f in sorted(glob.glob(f"reports/verify/tibco/{slug}/{ver}-2026-*.csv"))
          if re.search(r"/[\d.]+-2026-\d\d-\d\d\.csv$", Path(f).as_posix())]
    if not fs:
        tot["no check"] += len(pages)
        continue
    seen = {}
    for r in csv.DictReader(open(fs[-1], encoding="utf-8-sig")):
        p = r["new_path"].split("#")[0]
        if p in pages:
            seen[p] = seen.get(p) or bool(r["staging_url"])
    for p in sorted(pages):
        if p not in seen:
            tot["not in check"] += 1
        elif seen[p]:
            tot["served"] += 1
        else:
            tot["NOT served"] += 1
            miss.append((d, p, Path(fs[-1]).name))
print(dict(tot))
for m in miss:
    print(*m, sep="\t")
