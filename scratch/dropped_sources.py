"""Phase 96: for each page still missing text or a picture on wip, show where it sits in the source (read-only).

    .venv/Scripts/python.exe -I scratch/dropped_sources.py [family]

Reads reports/dropped-text-findings-2026-11-26.csv (rows whose `now` starts with "still"), finds
the source topics that became the page (state output map, merged pages included), and prints the
source HTML around the missing sentence or picture, plus the Markdown around the nearest text
that did survive, so the patch can go in the right place.
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")
from docushift.config import ConfigManager  # noqa: E402

cfg = ConfigManager(root_dir=ROOT)
state = cfg.state_store()
index = {(r["slug"], r["version"]): r for r in csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig"))}
ONLY = sys.argv[1] if len(sys.argv) > 1 else None


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


todo = defaultdict(list)
for r in csv.DictReader(open(ROOT / "reports/dropped-text-findings-2026-11-26.csv", encoding="utf-8")):
    if r["now"].startswith("still") and (not ONLY or r["family"] == ONLY):
        what = r["now"].split(":", 1)[1].strip().strip("'\"")
        todo[(r["family"], r["slug"], r["version"], r["page"].partition("#")[0])].append((r["code"], what))

for (fam, slug, ver, page), items in sorted(todo.items()):
    meta = index[(slug, ver)]
    extracted = cfg.extract_path(meta["bu"], fam, slug, ver)
    outmap = state.get_output_map(slug, ver)
    sources = [s for s, o in outmap.items() if o.partition("#")[0] == page or o.endswith("/" + page)]
    if not sources:  # merged or reframed page: search the whole package
        sources = [p.relative_to(extracted).as_posix() for p in extracted.rglob("*.htm*")]
    print(f"\n=== {fam} {slug} {ver} :: {page}")
    print(f"    sources ({len(sources)}): {sources[:4]}")
    for code, what in items:
        key = what[:40].replace("…", "")
        print(f"  -- {code[7:]}: {what}")
        hit = False
        for s in sources:
            p = extracted / s
            try:
                html = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            i = html.find(key) if code == "VERIFY_TEXT_DROPPED" else html.lower().find(Path(what).name.lower())
            if i < 0:
                i = norm(html).find(key)
                if i >= 0:
                    print(f"     (found after removing tags in {s})")
                continue
            hit = True
            print(f"     in {s} @ {i}:")
            print("     " + html[max(0, i - 700):i + 400].replace("\n", "\n     "))
            break
        if not hit:
            print("     NOT found in the mapped sources")
