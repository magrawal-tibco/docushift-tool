"""List menu entries that open a whole page but sit under a parent row that points to a heading (#anchor) of another page.
Usage: python scratch/pages_under_anchor_rows.py <version-dir> [...]"""
import sys, yaml
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
def walk(items, parent, out):
    for it in items or []:
        url = it.get("url") or ""
        if parent and "#" in parent and url and "#" not in url and url != parent.split("#")[0]:
            out.append((parent, url, it.get("title")))
        walk(it.get("subfolderlist"), url, out)
args = sys.argv[1:]
if args and args[0] == "--list": args = open(args[1], encoding="utf-8").read().split()
for d in args:
    out = []
    toc = yaml.safe_load(open(Path(d) / "toc.yml", encoding="utf-8"))
    if isinstance(toc, dict): toc = next(v for v in toc.values() if isinstance(v, list))
    walk(toc, "", out)
    for p, u, t in out: print(f"{d}\t{t}\t{u}\tparent={p}")
