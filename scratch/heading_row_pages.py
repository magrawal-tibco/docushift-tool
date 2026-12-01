"""Pages placed under a heading row in toc.yml (DOCOPS-351) that the latest English check did not find
on staging. Writes reports/heading-row-pages-<date>.csv and prints per-repo counts.

A heading row is a menu row whose url points to a section of another page (page.md#anchor). AEM leaves
pages under such a row out of the staging menu, and some are not served at all (Patterns 6.1.2 Query
Commands: 404, checked in a browser 30 Nov).

    python scratch/heading_row_pages.py [C:/github/tibco-docs-aem]
"""
import collections
import csv
import glob
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
AEM = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "tibco-docs-aem")
STG = "https://stg-docs.tibco.com/us/en"
sys.stdout.reconfigure(encoding="utf-8")


def walk(items, parent, out):
    for it in items or []:
        if not isinstance(it, dict):
            continue
        url = it.get("url") or ""
        if parent and "#" in (parent.get("url") or "") and url and "#" not in url \
                and url != parent["url"].split("#")[0]:
            out.append((it.get("title") or "", url, parent.get("title") or "", parent["url"]))
        walk(it.get("subfolderlist"), it, out)


def latest_check(slug, ver):
    fs = [f for f in sorted(glob.glob(str(ROOT / f"reports/verify/tibco/{slug}/{ver}-2026-*.csv")))
          if re.search(r"/[\d.]+-(\d{4}-\d\d-\d\d)\.csv$", Path(f).as_posix())]
    return Path(fs[-1]) if fs else None


rows, counts = [], collections.defaultdict(collections.Counter)
for repo_dir in sorted(AEM.glob("en-us-tib-*-userdocs")):
    repo = repo_dir.name
    for toc in sorted(repo_dir.glob("en-us/*/online-help/*/toc.yml")):
        vdir = toc.parent
        slug, vdash = vdir.parts[-3], vdir.parts[-1]
        ver = vdash.replace("-", ".")
        data = yaml.safe_load(toc.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = next((v for v in data.values() if isinstance(v, list)), [])
        found = []
        walk(data, None, found)
        if not found:
            continue
        check = latest_check(slug, ver)
        by_page = {}
        if check:
            for r in csv.DictReader(open(check, encoding="utf-8-sig")):
                p = r["new_path"].split("#")[0]
                if p in by_page and by_page[p]["staging_url"]:
                    continue
                by_page[p] = r
        seen = set()
        for title, url, ptitle, purl in found:
            if url in seen:
                continue
            seen.add(url)
            r = by_page.get(url)
            if check is None:
                counts[repo]["not checked"] += 1
                continue
            if r is None:
                counts[repo]["not in check"] += 1
                continue
            if r["staging_url"]:
                counts[repo]["found on staging"] += 1
                continue
            counts[repo]["not found on staging"] += 1
            rel = vdir.relative_to(repo_dir).as_posix()
            rows.append({
                "repo": repo, "product": slug, "version": ver, "page": title,
                "under_heading_row": ptitle,
                "github_wip": f"https://github.com/tibco/{repo}/blob/wip/{rel}/{url}",
                "old_url": r.get("old_url", ""),
                "staging_url_tried": f"{STG}/{slug}/online-help/{vdash}/{url[:-3]}.html",
                "staging_status": f"not in staging menu (check {check.stem[-10:]})",
            })

out = ROOT / f"reports/heading-row-pages-{date.today().isoformat()}.csv"
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} pages -> {out}")
for repo, c in sorted(counts.items(), key=lambda kv: -kv[1]["not found on staging"]):
    print(f"{c['not found on staging']:5} not found  {c['found on staging']:5} found  "
          f"{c['not checked'] + c['not in check']:5} unchecked  {repo}")
