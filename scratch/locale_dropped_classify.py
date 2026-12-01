"""Classify untriaged VERIFY_TEXT_DROPPED findings in translated verify CSVs.

For each reported sentence, look at the translated source page:
  label-tag  -- the sentence (or a word of it) sits inside <span class="autonumber">, which the converter
                drops whole (flare.py inline_override). Ours.
  code       -- the sentence is inside <pre> in the source (translation-tool tags such as <g1>, </2 in
                code samples break the checker's sentence match). Checker.
  in-md      -- the sentence is in our Markdown once tags are stripped. Checker.
  other      -- none of these; look by hand.
A page's class is the worst of its sentences (label-tag > other > code > in-md).

    python scratch/locale_dropped_classify.py <csv>... [--out file.csv]
"""
import csv
import glob
import html
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
REPOS = ROOT.parent / "ibi-docs-aem"
REPO_OF = {"ibi-webfocus-client": "loc-ibi-webfocus-userdocs",
           "ibi-webfocus-reporting-server": "loc-ibi-wf-reporting-server-userdocs"}
RANK = {"label-tag": 3, "other": 2, "code": 1, "in-md": 0}
LABEL = re.compile(r'<span class="autonumber">(?:<span class="noteHead\w*">[^<]*</span>)?\s*([^<]+)')


def norm(s: str) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"[\\*_`#>|\[\]()\"'“”„«»‘’]", " ", s)
    return re.sub(r"\s+", "", s).lower()


def classify(sentence, src_html, md_norm):
    n = norm(sentence)
    if n and n in md_norm:
        return "in-md"
    for m in LABEL.finditer(src_html):
        frag = norm(m.group(1))
        if len(frag) >= 1 and frag in n:
            # the label-wrapped words belong to this sentence if the sentence is near this span
            near = norm(src_html[max(0, m.start() - 600):m.end() + 600])
            if n[:20] in near:
                return "label-tag"
    for m in re.finditer(r"<pre[^>]*>(.*?)</pre>", src_html, re.S):
        if n[:25] and n[:25] in norm(m.group(1)):
            return "code"
    return "other"


args = sys.argv[1:]
out = args[args.index("--out") + 1] if "--out" in args else None
files = [a for a in args if a.endswith(".csv") and a != out]
rows = []
for f in files:
    p = Path(f)
    m = re.match(r"([\d.]+)-([a-z]{2}-[a-z]{2})-", p.name)
    ver, loc, slug = m.group(1), m.group(2), p.parent.name
    for x in csv.DictReader(open(f, encoding="utf-8-sig")):
        if "VERIFY_TEXT_DROPPED" not in x["findings"].split() or x["triage"].strip():
            continue
        src = glob.glob(str(ROOT / f"families/*/extracted/{slug}/{ver}/*/{x['local_source']}".replace(
            f"/{slug}-{ver.replace('.', '-')}/", "/")))
        src = src or glob.glob(str(ROOT / f"families/*/extracted/{slug}/{ver}/{x['local_source']}"))
        src_html = open(src[0], encoding="utf-8", errors="replace").read() if src else ""
        md = REPOS / REPO_OF[slug] / loc / slug / "online-help" / ver.replace(".", "-") / x["new_path"].split("#")[0]
        md_norm = norm(md.read_text(encoding="utf-8")) if md.exists() else ""
        sents = [s for s in x["missing_sentences"].split(" | ") if s.strip()]
        kinds = [classify(s, src_html, md_norm) for s in sents] or ["other"]
        kind = max(kinds, key=RANK.get)
        rows.append({"slug": slug, "version": ver, "locale": loc, "page": x["new_path"], "class": kind,
                     "sentences": len(sents), "source_found": bool(src),
                     "example": next((s for s, k in zip(sents, kinds) if k == kind), "")[:200]})
for r in rows:
    print(f"{r['class']:9} {r['slug'][13:]:16} {r['version']} {r['locale']} {r['page'][:55]:55} "
          f"{'' if r['source_found'] else '[no source] '}{r['example'][:90]}")
if out:
    with open(out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
