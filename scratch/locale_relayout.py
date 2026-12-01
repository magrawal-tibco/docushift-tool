"""Phase 97: put one translated ibi help version into the English layout.

Reads a translated version tree in the Flare layout (a fresh `--locale` conversion, Markdown at the
original Flare paths) and the English version's reframe output, and writes a new tree in which:

  * each page sits at its English `new_path` (English `rename-map.csv`; old paths carry `en-us/`);
  * pages English does not place keep their place: under their translated-menu parent's new
    folder, or as they are for `unfiled/` (out of the menu, as in English);
  * `toc.yml` is the English menu, titled from the translated pages, rows English has and the
    translation lacks dropped (their children lifted), then the translation's own extra rows
    hung under their translated parent;
  * every relative link and picture is rewritten for the page's new folder; pictures and other
    files stay where they are;
  * `301.yml` and `csh.yml` are taken from the repo version and their page targets rewritten.

    python scratch/locale_relayout.py --src C:/tmp/p97/fr-fr-9.3.8/<version root> \
        --english reframed/en-us-ibi-webfocus/ibi-webfocus-client/9.3.8 \
        --repo ../ibi-docs-aem/loc-ibi-webfocus-userdocs/fr-fr/ibi-webfocus-client/online-help/9-3-8 \
        --prefix fr-fr/ibi-webfocus-client/online-help/9-3-8 --out C:/tmp/p97/out/fr-fr-9.3.8

Writes <out>/relayout-map.csv (old_path,new_path,how) and prints counts. Touches nothing else.
"""
from __future__ import annotations

import argparse
import csv
import posixpath
import re
import shutil
import sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
LINK_MD = re.compile(r"(\]\()(<[^>]*>|[^)\s]+)")
LINK_HTML = re.compile(r"""((?:src|href)=["'])([^"']+)(["'])""")
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)
TITLE = re.compile(r"^title:\s*(.*)$", re.M)


def english_map(english: Path) -> dict[str, str]:
    out = {}
    for row in csv.DictReader(open(english / "rename-map.csv", encoding="utf-8-sig")):
        old = row["old_path"]
        if old.lower().startswith("en-us/"):
            old = old[6:]
        out[old.lower()] = row["new_path"]
    return out


def walk(items, parent, visit):
    for item in items or []:
        visit(item, parent)
        walk(item.get("subfolderlist"), item, visit)


def load_toc(path: Path) -> list:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data.get("docs") or []


def page_title(text: str, fallback: str) -> str:
    head = text.split("\n---", 1)[0] if text.startswith("---") else ""
    m = TITLE.search(head)
    if not m:
        return fallback
    t = m.group(1).strip()
    if len(t) >= 2 and t[0] == t[-1] and t[0] in "'\"":
        t = yaml.safe_load(t) if t[0] == '"' else t[1:-1].replace("''", "'")
    return t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--english", type=Path, required=True)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--prefix", required=True, help="repo-root path of the version, e.g. fr-fr/<slug>/online-help/9-3-8")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    # Git Bash turns an argument starting with "/" into a Windows path: take it without the slash.
    a.prefix = "/" + a.prefix.replace("\\", "/").split("/Git/")[-1].strip("/") + "/"

    emap = english_map(a.english)
    files = [p for p in a.src.rglob("*") if p.is_file()]
    pages = {p.relative_to(a.src).as_posix(): p for p in files if p.suffix == ".md"}
    lower = {k.lower(): k for k in pages}

    # 1. where each page goes
    new_of: dict[str, str] = {}
    how: dict[str, str] = {}
    for old in pages:
        if old.lower() in emap:
            new_of[old], how[old] = emap[old.lower()], "english"
    # the translation's own menu: parents for the pages English does not place
    src_toc = load_toc(a.src / "toc.yml")
    parent_of: dict[str, str | None] = {}
    walk(src_toc, None, lambda item, parent: parent_of.setdefault(
        (item.get("url") or "").split("#")[0], (parent or {}).get("url", "").split("#")[0] or None))
    taken = {v.lower() for v in new_of.values()}
    for old in sorted(pages):
        if old in new_of:
            continue
        if old.startswith("unfiled/") or old not in parent_of:
            new, why = old, ("unfiled" if old.startswith("unfiled/") else "kept")
        else:
            p = parent_of.get(old)
            while p and p not in new_of:
                p = parent_of.get(p)
            folder = posixpath.splitext(new_of[p])[0] if p else ""
            new, why = posixpath.join(folder, posixpath.basename(old)) if folder else old, "under-parent"
        base, n = new, 1
        while new.lower() in taken:
            stem, ext = posixpath.splitext(base)
            new, n = f"{stem}-{n}{ext}", n + 1
        taken.add(new.lower())
        new_of[old], how[old] = new, why

    # 2. write pages with links rewritten; copy every other file as it is
    if a.out.exists():
        shutil.rmtree(a.out)
    a.out.mkdir(parents=True)
    unresolved = rewritten = 0

    def fix(target: str, old: str, new: str) -> str:
        nonlocal unresolved, rewritten
        bare = target[1:-1] if target.startswith("<") else target
        if not bare or EXTERNAL.match(bare) or bare.startswith("/"):
            return target
        path, frag = (bare.split("#", 1) + [""])[:2]
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        key = lower.get(resolved.lower())
        dest = new_of[key] if key else resolved
        if not key and not (a.src / resolved).exists():
            unresolved += 1
        rel = posixpath.relpath(dest, posixpath.dirname(new) or ".")
        out = rel + (f"#{frag}" if frag else "")
        if out != bare:
            rewritten += 1
        return f"<{out}>" if target.startswith("<") else out

    for p in files:
        rel = p.relative_to(a.src).as_posix()
        if rel in ("toc.yml",):
            continue
        if rel in pages:
            new = new_of[rel]
            text = p.read_text(encoding="utf-8")
            text = LINK_MD.sub(lambda m: m.group(1) + fix(m.group(2), rel, new), text)
            text = LINK_HTML.sub(lambda m: m.group(1) + fix(m.group(2), rel, new) + m.group(3), text)
            dst = a.out / new
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text, encoding="utf-8", newline="\n")
        else:
            dst = a.out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)

    # 3. toc.yml: the English menu, translated titles; then the translation's extra rows
    inv = {v: k for k, v in new_of.items()}
    titles = {old: page_title(pages[old].read_text(encoding="utf-8"), "") for old in pages}
    src_titles: dict[str, str] = {}
    walk(src_toc, None, lambda item, parent: src_titles.setdefault((item.get("url") or "").split("#")[0], item.get("title", "")))
    placed: set[str] = set()

    def build(items) -> list:
        out = []
        for item in items or []:
            url = item.get("url") or ""
            kids = build(item.get("subfolderlist"))
            old = inv.get(url)
            if old is None:
                out.extend(kids)          # English row the translation lacks: lift its children
                continue
            placed.add(old)
            row = {"title": src_titles.get(old) or titles.get(old) or item.get("title"), "url": url}
            if kids:
                row["subfolderlist"] = kids
            out.append(row)
        return out

    toc = build(load_toc(a.english / "toc.yml"))
    index: dict[str, dict] = {}
    walk(toc, None, lambda item, parent: index.setdefault(item["url"], item))

    def add_extra(items, parent_url):
        for item in items or []:
            url = (item.get("url") or "").split("#")[0]
            if url in pages and url not in placed and not url.startswith("unfiled/"):
                row = {"title": item.get("title") or titles.get(url), "url": new_of[url]}
                host = index.get(new_of.get(parent_url, "")) if parent_url else None
                (host.setdefault("subfolderlist", []) if host else toc).append(row)
                index[row["url"]] = row
                placed.add(url)
            add_extra(item.get("subfolderlist"), url or parent_url)

    add_extra(src_toc, None)
    head = (a.src / "toc.yml").read_text(encoding="utf-8")
    title_line = re.search(r"^docs_list_title:.*$", head, re.M)
    with open(a.out / "toc.yml", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Translated help in the English layout (Phase 97, scratch/locale_relayout.py).\n")
        fh.write((title_line.group(0) if title_line else "docs_list_title: ''") + "\n")
        yaml.safe_dump({"docs": toc}, fh, allow_unicode=True, sort_keys=False, width=1000)

    # 4. 301.yml and csh.yml from the repo version, page targets rewritten
    def retarget(text: str) -> str:
        def one(m):
            path = m.group(0)[len(a.prefix):-3] + ".md"
            key = lower.get(path.lower())
            return a.prefix + new_of[key] if key else m.group(0)
        return re.sub(re.escape(a.prefix) + r"[^\"'\s]+?\.md", one, text)

    for name in ("301.yml", "csh.yml", "metadata.yml"):
        if (a.repo / name).exists():
            text = (a.repo / name).read_text(encoding="utf-8")
            (a.out / name).write_text(retarget(text) if name != "metadata.yml" else text, encoding="utf-8", newline="\n")

    with open(a.out / "relayout-map.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["old_path", "new_path", "how"])
        for old in sorted(new_of):
            w.writerow([old, new_of[old], how[old]])
    from collections import Counter
    print("pages", len(pages), dict(Counter(how.values())), "| menu rows placed", len(placed),
          "| links rewritten", rewritten, "| unresolved", unresolved)


if __name__ == "__main__":
    main()
