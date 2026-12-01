"""Compare the UAT sheet's "TIBCO Stage Missing Products" tab with our catalog (read-only).

Digital Platform matched the old site's product index (736 names) with staging's Products A-Z
list by name. This matches each of their product names to our catalog by display name, then
says why a "Missing on Stage" product is missing: not migrated by decision, migrated and
served (listed on A-Z under a slug-like name, or not listed), or not in our catalog.

    python scratch/stage_missing_compare.py   ->  reports/uat-stage-missing-compare-<date>.csv
"""
import collections
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scratch"))
import read_xlsx  # noqa: E402


def norm(s: str) -> str:
    s = re.sub("[®™©�]", "", s or "").lower()
    s = s.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tab = read_xlsx.read(str(ROOT / "cache/TIbco_IBI_Spotfire UAT Sheet.xlsx"))["TIBCO Stage Missing Products"]
    head = next(i for i, r in enumerate(tab) if r and r[0] == "Prod S.No.")
    rows = [r for r in tab[head + 1:] if r and r[1]]
    products = {p["slug"]: p for p in csv.DictReader(open(ROOT / "config/products.csv", encoding="utf-8-sig"))}
    by_name = collections.defaultdict(list)
    for p in products.values():
        by_name[norm(p["display_name"])].append(p["slug"])
    versions = collections.defaultdict(list)
    for v in csv.DictReader(open(ROOT / "config/versions.csv", encoding="utf-8-sig")):
        versions[v["slug"]].append(v)
    names = {}
    for line in open(ROOT / "config/publish-names.yaml", encoding="utf-8"):
        m = re.match(r"\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m:
            names[m.group(1)] = m.group(2)
    az = json.load(open(ROOT / "cache/weekend/stg-a-z-2026-11-23.json", encoding="utf-8"))
    az_titles = {t for t, _, _ in az}
    az_paths = {p.rsplit("/", 1)[-1].removesuffix(".html") for _, p, _ in az}
    out = []
    for r in rows:
        name, status = r[1], r[2]
        slugs = by_name.get(norm(name), [])
        slug = slugs[0] if slugs else ""
        vs = versions.get(slug, [])
        synced = [v for v in vs if v["_sync_status"] in ("synced", "out-of-date")]
        decisions = collections.Counter(v["migrate_decision"] for v in vs)
        folder = names.get(slug, slug)
        on_az = bool(slug) and (slug in az_titles or folder in az_titles or any(
            folder.startswith(p) or p.startswith(folder[:40]) for p in az_paths if len(p) >= 20))
        if not slug:
            why = "not matched to our catalog by name (check by hand)"
        elif synced:
            why = ("migrated; listed on Products A-Z" if on_az else
                   "migrated and in the repos, NOT listed on Products A-Z")
        elif vs:
            why = "not migrated by decision: " + ", ".join(f"{k or 'none'} {n}" for k, n in decisions.most_common())
        else:
            why = "in our catalog with no versions"
        out.append({"product": name, "sheet_status": status, "slug": slug, "versions_migrated": len(synced),
                    "versions_total": len(vs), "our_reading": why})
    stamp = date.today().isoformat()
    path = ROOT / f"reports/uat-stage-missing-compare-{stamp}.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(out[0]))
        w.writeheader()
        w.writerows(out)
    c = collections.Counter((o["sheet_status"], o["our_reading"].split(":")[0].split(";")[0]) for o in out)
    for k, n in sorted(c.items(), key=lambda x: -x[1]):
        print(f"{n:4}  {k[0]:20} {k[1]}")
    print(path)


if __name__ == "__main__":
    main()
