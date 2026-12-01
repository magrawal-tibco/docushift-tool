"""Quick build status per merged PR: sample up to N version folders the merge changed, read one page's
'Published' date from staging; a version counts as built when the date is on or after the merge day.

    python scratch/pr_build_status.py <repo> <merge-sha> <base-url> [N]
prints: built/sampled  (dates)
"""
import re, subprocess, sys, urllib.request, random
from datetime import datetime, date
repo, sha, base = sys.argv[1:4]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 5
day = date.fromisoformat(subprocess.run(["git","-C",repo,"log","-1","--format=%cs",sha],capture_output=True,text=True).stdout.strip())
files = subprocess.run(["git","-C",repo,"diff","--name-only","--no-renames",f"{sha}^1",sha],capture_output=True,text=True).stdout.split()
vers = sorted({"/".join(f.split("/")[:4]) for f in files if f.count("/") >= 4 and "/online-help/" in f})
random.seed(1); sample = random.sample(vers, min(n, len(vers)))
DATE = re.compile(r"[Pp]ublished(?:\s|:|<[^>]{0,80}>){0,8}([A-Z][a-z]{2} \d{1,2}, \d{4})")
built = 0; seen = []
for v in sample:
    toc = subprocess.run(["git","-C",repo,"show",f"{sha}:{v}/toc.yml"],capture_output=True).stdout.decode("utf-8","replace")
    m = re.search(r'url: "?([^"\n#]+)\.md', toc)
    page = m.group(1).split("/")[-1].lower() if m else ""
    u = f"{base}/us/en/{v[6:]}/{page}.html" if page else f"{base}/us/en/{v[6:]}.html"
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "docs-migration-check/1.0"}), timeout=40).read().decode("utf-8", "replace")
        d = DATE.search(h); d = datetime.strptime(d.group(1), "%b %d, %Y").date() if d else None
    except Exception:
        d = "404"
    seen.append(str(d))
    if isinstance(d, date) and d >= day: built += 1
print(f"{built}/{len(sample)} of {len(vers)} versions  ({', '.join(seen)})")
