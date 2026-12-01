"""Classes of the child spans inside <span class="autonumber">, and how often such a span holds text of its
own (outside its label children), per locale. Phase 97 step 1.
    python scratch/autonumber_children.py <extracted-version-dir> [locale ...]"""
import collections, glob, re, sys
from pathlib import Path
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf-8")
root = Path(sys.argv[1]); locales = sys.argv[2:] or ["en-us"]
for loc in locales:
    base = next(root.glob("*/html"))
    folder = base if loc == "en-us" else base / loc
    pat = "**/*.htm"
    kids, own, files = collections.Counter(), collections.Counter(), 0
    for f in folder.glob(pat):
        if loc == "en-us" and f.relative_to(folder).parts[0] in ("fr-fr", "de-de", "es-es", "ja-jp"):
            continue
        t = f.read_text(encoding="utf-8", errors="replace")
        if "autonumber" not in t:
            continue
        files += 1
        for s in BeautifulSoup(t, "lxml").select("span.autonumber"):
            classes = tuple(sorted(c for k in s.find_all(True, recursive=False) for c in (k.get("class") or [k.name])))
            kids[classes] += 1
            text = "".join(x for x in s.find_all(string=True, recursive=False)).strip()
            if text:
                own[classes] += 1
    print(loc, "files", files, "| child classes", kids.most_common(6), "| spans with own text", sum(own.values()), own.most_common(4))
