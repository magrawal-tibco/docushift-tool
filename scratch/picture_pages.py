"""Pages whose pictures do not show on staging today, up to N per repo, different products first (read-only).

    .venv/Scripts/python.exe -I scratch/picture_pages.py [N] [family ...]

Candidates: pages with VERIFY_PUBLISHED_IMAGE_BROKEN "HTTP 404" in each version's latest check
(old Windows formats left out: row 37). Each is opened in a browser; kept only if a picture in
the article does not load now. Writes reports/picture-pages-<date>.csv.
"""
import collections
import csv
import re
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from docushift.verify.issues import page_of  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SKIP = re.compile(r"\.(wmf|emf|bmp|dib)$|\.html?/", re.I)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
ONLY = set(sys.argv[2:])

index = {(r["slug"], r["version"]): r for r in csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig"))}
db = sqlite3.connect(ROOT / "cache/state.db")
db.row_factory = sqlite3.Row
latest = db.execute("SELECT v.* FROM verify_result v JOIN (SELECT slug, version, MAX(at) AS at FROM verify_result "
                    "GROUP BY slug, version) m ON v.slug=m.slug AND v.version=m.version AND v.at=m.at ORDER BY v.at DESC").fetchall()

# family -> product -> [(version, page, staging_url, broken count)]
cands: dict = collections.defaultdict(lambda: collections.defaultdict(list))
for v in latest:
    meta = index.get((v["slug"], v["version"]))
    if not meta or meta["bu"] not in ("tibco", "ibi") or (ONLY and meta["family"] not in ONLY) or not meta["report"]:
        continue
    pages = collections.Counter()
    for f in db.execute("SELECT path, message FROM findings WHERE run_id=? AND slug=? AND version=? AND "
                        "code='VERIFY_PUBLISHED_IMAGE_BROKEN' AND message LIKE '%HTTP 404%'", (v["run_id"], v["slug"], v["version"])):
        rel = f["message"].split(": HTTP 404")[0].strip()
        if not SKIP.search(rel):
            pages[page_of(f["path"] or "", v["target"] or "")] += 1
    if not pages:
        continue
    urls = {}
    for row in csv.DictReader(open(meta["report"], encoding="utf-8-sig")):
        p = row.get("new_path", "").partition("#")[0]
        if p in pages and row.get("staging_url"):
            urls.setdefault(p, row["staging_url"])
    for p, n in pages.most_common():
        if p in urls:
            cands[(meta["bu"], meta["family"])][v["slug"]].append((v["version"], p, urls[p], n))

out = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    for (bu, fam), products in sorted(cands.items()):
        # round-robin over products (most pages first), so different products come first
        queues = [list(items[:6]) for _, items in sorted(products.items(), key=lambda kv: -len(kv[1]))]
        slugs = [s for s, _ in sorted(products.items(), key=lambda kv: -len(kv[1]))]
        kept, tried = [], 0
        while len(kept) < N and any(queues) and tried < 4 * N:
            for slug, q in zip(slugs, queues):
                if not q or len(kept) >= N:
                    continue
                version, page, url, n = q.pop(0)
                if any(k["product"] == slug for k in kept) and any(qq for s, qq in zip(slugs, queues) if s not in {k["product"] for k in kept}):
                    q.insert(0, (version, page, url, n))  # another product still untried: take that first
                    continue
                tried += 1
                pg = browser.new_page()
                try:
                    pg.goto(url, wait_until="load", timeout=90000)
                    pg.wait_for_timeout(3000)
                    imgs = pg.eval_on_selector_all(".topic-renderer__content img",
                                                   "is => is.map(i => [i.getAttribute('src') || '', i.naturalWidth])")
                except Exception:  # noqa: BLE001
                    imgs = None
                pg.close()
                if bu == "ibi":
                    time.sleep(4)
                if not imgs:
                    continue
                bad = [s for s, w in imgs if w == 0]
                if bad:
                    kept.append({"bu": bu, "family": fam, "product": slug, "version": version, "page": page, "url": url,
                                 "pictures_on_page": len(imgs), "not_shown": len(bad),
                                 "placeholder": sum("placeholder" in s for s in bad), "example_src": bad[0]})
        print(f"{bu}/{fam}: {len(kept)} page(s) ({len({k['product'] for k in kept})} products), {tried} tried")
        for k in kept:
            print(f"   {k['not_shown']}/{k['pictures_on_page']} not shown  {k['product']} {k['version']}  {k['url']}")
        out += kept
    browser.close()
path = ROOT / f"reports/picture-pages-{date.today().isoformat()}.csv"
with open(path, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]) if out else ["url"])
    w.writeheader()
    w.writerows(out)
print("->", path)
