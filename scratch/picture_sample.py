"""Sample picture loading on staging: renamed product folders (publish-names.yaml) vs not renamed (read-only).

    .venv/Scripts/python.exe -I scratch/picture_sample.py [per_family]
"""
import csv, re, sys, random, collections
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
names = {}
for line in (ROOT / "config/publish-names.yaml").read_text(encoding="utf-8").splitlines():
    m = re.match(r"^([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
    if m: names[m.group(1)] = m.group(2)
per = int(sys.argv[1]) if len(sys.argv) > 1 else 2
idx = [r for r in csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig")) if r["bu"] == "tibco" and r["report"]]
newest = {}
for r in idx:
    newest.setdefault(r["slug"], r)  # INDEX lists newest first per product? keep first seen
by_fam = collections.defaultdict(lambda: {"renamed": [], "kept": []})
for slug, r in newest.items():
    by_fam[r["family"]]["renamed" if slug in names else "kept"].append(r)
random.seed(7)
picks = []
for fam, g in sorted(by_fam.items()):
    if not g["renamed"]: continue
    picks += [("renamed", r) for r in random.sample(g["renamed"], min(per, len(g["renamed"])))]
    picks += [("kept", r) for r in random.sample(g["kept"], min(1, len(g["kept"])))]
def page_with_pictures(r):
    folder = names.get(r["slug"], r["slug"]); seg = r["version"].replace(".", "-").lower()
    repo = ROOT.parent / "tibco-docs-aem" / f"en-us-tib-{r['family'].replace('_','-')}-userdocs" / "en-us" / folder / "online-help" / seg
    for row in csv.DictReader(open(r["report"], encoding="utf-8-sig")):
        p = row.get("new_path", "").partition("#")[0]; u = row.get("staging_url", "")
        if not p or not u: continue
        try: md = (repo / p).read_text(encoding="utf-8")
        except OSError: continue
        if re.search(r"!\[[^\]]*\]\((?!http)|<img ", md): return u
    return ""
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    tally = collections.Counter()
    for kind, r in picks:
        u = page_with_pictures(r)
        if not u: print(f"{kind:8} {r['family']:16} {r['slug']} {r['version']}: no page with pictures found"); continue
        pg = b.new_page()
        try:
            pg.goto(u, wait_until="load", timeout=90000); pg.wait_for_timeout(3000)
            imgs = pg.eval_on_selector_all(".topic-renderer__content img", "is => is.map(i => [i.getAttribute('src') || '', i.naturalWidth])")
            n, ok = len(imgs), sum(1 for _, w in imgs if w > 0)
        except Exception as e:
            n, ok = -1, -1
        pg.close()
        state = "ok" if n > 0 and ok == n else ("none load" if n > 0 and ok == 0 else ("no img" if n == 0 else f"{ok}/{n}"))
        tally[(kind, state)] += 1
        print(f"{kind:8} {r['family']:16} {r['slug']} {r['version']}: {ok}/{n} loaded  {u.split('/us/en/')[-1][:80]}")
        if n > 0 and ok < n:
            import subprocess
            from urllib.parse import unquote, urlsplit
            repo = ROOT.parent / "tibco-docs-aem" / f"en-us-tib-{r['family'].replace('_','-')}-userdocs"
            for src, w in [x for x in imgs if x[1] == 0][:2]:
                path = unquote(urlsplit(src).path); m = re.match(r"/content/dam/tibco/us/en/(.+)", path)
                found = m and subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", "origin/wip", "en-us/" + m.group(1)], capture_output=True, text=True).stdout.strip()
                print(f"      broken: {'in repo' if found else 'NOT in repo'}  {path[:130]}")
    b.close()
print(dict(tally))
