"""For untriaged VERIFY_TEXT_DROPPED rows in translated verify CSVs: is each reported sentence in our
Markdown after normalising (tags stripped, entities decoded, whitespace and punctuation collapsed)?

    python scratch/locale_dropped_probe.py <csv>...      # repo: ../ibi-docs-aem/loc-ibi-webfocus-userdocs
Prints one line per page: found/total sentences, and the sentences not found.
"""
import csv
import html
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2] / "ibi-docs-aem" / "loc-ibi-webfocus-userdocs"


def norm(s: str) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = re.sub(r"[\\*_`#>|\[\]()\"'“”„«»‘’]", " ", s)
    return re.sub(r"\s+", "", s).lower()


for f in sys.argv[1:]:
    name = Path(f).name                       # 9.3.6-fr-fr-2026-11-28.csv
    m = re.match(r"([\d.]+)-([a-z]{2}-[a-z]{2})-", name)
    ver, loc = m.group(1), m.group(2)
    slug = Path(f).parent.name
    for x in csv.DictReader(open(f, encoding="utf-8-sig")):
        if "VERIFY_TEXT_DROPPED" not in x["findings"].split() or x["triage"].strip():
            continue
        md = REPO / loc / slug / "online-help" / ver.replace(".", "-") / x["new_path"].split("#")[0]
        body = norm(md.read_text(encoding="utf-8")) if md.exists() else ""
        sents = [s.strip() for s in x["missing_sentences"].split(" | ") if s.strip()]
        missing = [s for s in sents if norm(s) not in body]
        print(f"{slug[13:]} {ver} {loc} {x['new_path'][:55]:55} found {len(sents) - len(missing)}/{len(sents)}"
              + ("" if md.exists() else "  [md not found]"))
        for s in missing[:3]:
            print("      MISSING:", s[:160])
