"""Translated versions: re-read each page flagged VERIFY_TEXT_DROPPED (untriaged) in a browser and
say, per missing sentence, whether the served article has it (read-only; user 30 Nov).

    .venv/Scripts/python.exe scratch/loc_text_recheck.py   -> cache/loc-triage/text-recheck.csv
Input: cache/loc-triage/all.tsv (unexplained findings) + the latest report per locale/version.
"""
import csv, glob, html, re, sys, time, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

def norm(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"\s+", "", s).strip("\"'“”«»")

want = {}
for line in open("cache/loc-triage/all.tsv", encoding="utf-8"):
    tag, code, path, msg = (line.rstrip("\n").split("\t") + [""] * 4)[:4]
    if code != "VERIFY_TEXT_DROPPED":
        continue
    loc = tag[:5]; rest = tag[6:]; slug, ver = rest.rsplit("-", 1)
    want.setdefault((loc, slug, ver), set()).add(re.sub(r".*/online-help/[\d-]+/", "", path))
out = []
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    for (loc, slug, ver), pages in sorted(want.items()):
        rep = sorted(glob.glob(f"reports/verify/ibi/{slug}/{ver}-{loc}-*.csv"))
        if not rep:
            print("no report", loc, slug, ver); continue
        for r in csv.DictReader(open(rep[-1], encoding="utf-8-sig")):
            p = r["new_path"].partition("#")[0]
            if p not in pages or not r.get("missing_sentences") or not r.get("staging_url"):
                continue
            sents = [s for s in r["missing_sentences"].split(" | ") if s.strip()]
            text, raw = None, ""
            for attempt in range(4):  # the site answers 429 when busy: wait and retry; empty = not loaded
                pg = b.new_page()
                try:
                    resp = pg.goto(r["staging_url"].partition("#")[0], wait_until="load", timeout=90000)
                    pg.wait_for_timeout(2500)
                    el = pg.query_selector(".topic-renderer__content")
                    if resp and resp.status == 200 and el:
                        text, raw = norm(el.inner_text()), el.inner_html()
                except Exception:
                    pass
                pg.close()
                if text:
                    break
                time.sleep(30)
            time.sleep(3)
            for s in sents:
                n = norm(s)
                found = None if not text else (n[:60] in text)
                out.append({"locale": loc, "slug": slug, "version": ver, "page": p, "found_on_staging": found,
                            "literal_tag_shown": "<span" in (text or "") or "&lt;span" in raw, "chars": len(text or ""),
                            "sentence": s[:200], "url": r["staging_url"]})
            pages.discard(p)
        print(loc, slug, ver, "done", flush=True)
    b.close()
with open("cache/loc-triage/text-recheck.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print("rows", len(out), "found", sum(o["found_on_staging"] is True for o in out), "not found", sum(o["found_on_staging"] is False for o in out), "no page", sum(o["found_on_staging"] is None for o in out))
