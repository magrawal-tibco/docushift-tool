"""R006 (Phase 89 step 3, DOCOPS-360): a literal entity name in the source shows as its character.

Source text that literally reads `&amp;` (HTML `&amp;amp;`) was written to Markdown as `&amp;`
by conversions before 12 Nov, so AEM shows `&`. XMLENCOD reads "For &, the result is &amp;."
where the source says "For &, the result is &amp;.". The converter escapes it since 12 Nov.

Works from the census (scratch/census_entity_text.py), never from the Markdown alone: a bare
rule cannot tell the source's literal `&lt;` from the `&lt;` R002 writes for `<`.
Per census row, a key: the run with up to 24 characters of its sentence on each side (stopping
at characters Markdown may escape). In the version's pages, in prose only (not code, not raw
HTML blocks, not code spans), the key is replaced with the run escaped (`&` -> `&amp;`) when the
pages hold it at least once and no more often than the source does. Anything else is reported.

    python scratch/r006_apply.py <census.csv> [--apply] [--slug S]

Changes the repo (`content-fix` working tree), output/ and reframed/ alike. Writes
reports/repairs/apply-R006-<date>.csv (one row per key) and prints per-version counts.
"""
from __future__ import annotations

import csv
import glob
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from docushift.transforms import escapes  # noqa: E402

RUN = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);")
STOP = set("<>*_[]\\`|#")
SIDE = 24
TREES = [Path("C:/github/tibco-docs-aem"), Path("C:/github/ibi-docs-aem")]
CODE_SPAN = re.compile(r"(?<!`)(?P<ticks>`+)(?!`)[^\n]*?(?<!`)(?P=ticks)(?!`)")


def publish_names() -> dict[str, str]:
    names = {}
    for line in open(ROOT / "config/publish-names.yaml", encoding="utf-8"):
        m = re.match(r"\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m:
            names[m.group(1)] = m.group(2)
    return names


def keys_of(text: str, truncated: bool) -> list[str]:
    """One key per run in `text`: the run and its neighbourhood, clipped at escapable characters."""
    out = []
    for m in RUN.finditer(text):
        left = m.start()
        while left > 0 and m.start() - left < SIDE and text[left - 1] not in STOP:
            left -= 1
        right = m.end()
        limit = len(text) - (12 if truncated else 0)   # the census cut texts at 160 characters
        while right < limit and right - m.end() < SIDE and text[right] not in STOP:
            right += 1
        key = text[left:right].strip()
        if len(key) > len(m.group(0)) + 3:
            out.append(key)
    return out


def escaped(key: str) -> str:
    return RUN.sub(lambda m: "&amp;" + m.group(0)[1:], key)


def prose_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) of prose outside code spans."""
    spans, pos = [], 0
    for kind, chunk in escapes.split_markdown(text):
        if kind == escapes.PROSE:
            last = 0
            for c in CODE_SPAN.finditer(chunk):
                spans.append((pos + last, pos + c.start()))
                last = c.end()
            spans.append((pos + last, pos + len(chunk)))
        pos += len(chunk)
    return spans


def find(text: str, key: str, spans: list[tuple[int, int]]) -> list[int]:
    hits, start = [], 0
    while (i := text.find(key, start)) >= 0:
        start = i + 1
        end = i + len(key)
        if not any(a <= i and end <= b for a, b in spans):
            continue
        # already escaped (`&amp;amp;` holds `&amp;`): skip
        if text.startswith("amp;", end) and key.endswith("&amp;"):
            continue
        hits.append(i)
    return hits


def folders(slug: str, version: str, names: dict[str, str]) -> tuple[list[Path], list[Path]]:
    pub, seg = names.get(slug, slug), version.replace(".", "-").lower()
    repo = [Path(p) for t in TREES for p in glob.glob(f"{t}/*/en-us/{pub}/*/{seg}")
            if "-resources" not in p]
    work = [Path(p) for d in ("output", "reframed") for p in glob.glob(f"{ROOT}/{d}/*/{slug}/{version}")]
    return repo, work


def md_files(dirs: list[Path]) -> list[Path]:
    return [p for d in dirs for p in d.rglob("*.md")]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    census, apply = sys.argv[1], "--apply" in sys.argv
    only = sys.argv[sys.argv.index("--slug") + 1] if "--slug" in sys.argv else ""
    names = publish_names()
    wanted: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for r in csv.DictReader(open(census, encoding="utf-8")):
        if r["slug"].startswith(("spotfire-statistica", "spotfire-data-science", "tibco-data-virtualization")):
            continue
        if only and r["slug"] != only:
            continue
        # one row per run; a text with k runs appears k times: count its keys once per text row group
        wanted[(r["slug"], r["version"])][(r["source"], r["text"])] += 1
    ledger, per_version = [], Counter()
    for (slug, version), texts in sorted(wanted.items()):
        keys: Counter = Counter()
        for (source, text), n_rows in texts.items():
            ks = keys_of(text, len(text) >= 160)
            # rows for one (source, text) = its runs; the same text may occur several times in the page
            times = max(1, n_rows // max(1, len(RUN.findall(text))))
            for k in ks:
                keys[k] += times
        repo, work = folders(slug, version, names)
        if not repo:
            ledger.append({"slug": slug, "version": version, "key": "", "source_count": "", "found": "",
                           "result": "no repo folder"})
            continue
        texts_by_file = {}
        for p in md_files(repo):
            t = p.read_text(encoding="utf-8")
            if any(k in t for k in keys):
                texts_by_file[p] = t
        spans = {p: prose_spans(t) for p, t in texts_by_file.items()}
        plan: dict[str, int] = {}
        for key, n_src in keys.items():
            found = sum(len(find(t, key, spans[p])) for p, t in texts_by_file.items())
            result = ("fix" if 0 < found <= n_src else "not found" if not found else "more than source")
            ledger.append({"slug": slug, "version": version, "key": key, "source_count": n_src, "found": found,
                           "result": result})
            if result == "fix":
                plan[key] = found
        if not plan:
            continue
        per_version[(slug, version)] = sum(plan.values())
        if not apply:
            continue
        for tree_files in (list(texts_by_file), md_files(work)):
            for p in tree_files:
                t = texts_by_file.get(p) or p.read_text(encoding="utf-8")
                if not any(k in t for k in plan):
                    continue
                sp = spans.get(p) or prose_spans(t)
                edits = sorted((i, key) for key in plan for i in find(t, key, sp))
                if not edits:
                    continue
                out, last = [], 0
                for i, key in edits:
                    if i < last:
                        continue
                    out.append(t[last:i])
                    out.append(escaped(key))
                    last = i + len(key)
                out.append(t[last:])
                p.write_bytes("".join(out).encode("utf-8"))
    rep = ROOT / f"reports/repairs/apply-R006-{date.today()}.csv"
    with open(rep, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["slug", "version", "key", "source_count", "found", "result"])
        w.writeheader()
        w.writerows(ledger)
    res = Counter(r["result"] for r in ledger)
    print(f"{'APPLIED' if apply else 'DRY RUN'}: {sum(per_version.values())} places in {len(per_version)} versions; "
          f"keys: {dict(res)}; ledger {rep}")
    for (s, v), n in per_version.most_common():
        print(f"  {n:5} {s} {v}")


if __name__ == "__main__":
    main()
