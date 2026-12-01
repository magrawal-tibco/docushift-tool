"""Count text the converter drops because it sits inside an autonumber (note label) span in translated packages.

Translated Flare output writes `<span class="autonumber"><span class="noteHead">Remarquer: </span>TEXT</span>`;
English writes the text after the label span. The converter drops the autonumber span (AEM adds its own
label), so TEXT is lost. Counts per product/version/locale, plus normal notes for scale.

    python scratch/locale_note_label_text.py [locale ...]     # default fr-fr de-de es-es ja-jp
"""
import collections
import glob
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
locales = sys.argv[1:] or ["fr-fr", "de-de", "es-es", "ja-jp"]
# text inside an autonumber span other than the noteHead label: a sentence after the label, or
# words wrapped on their own (<span class="autonumber">minorGrid</span>)
INSIDE = re.compile(r'<span class="autonumber">(?:<span class="noteHead\w*">[^<]*</span>)?\s*[^<\s][^<]*')
NORMAL = re.compile(r'<span class="autonumber"><span class="noteHead\w*">[^<]*</span></span>')
tot, pages, normal = collections.Counter(), collections.Counter(), collections.Counter()
for loc in locales:
    for f in glob.iglob(str(ROOT / f"families/en-us-ibi-*/extracted/*/*/*/html/{loc}/**/*.htm"), recursive=True):
        parts = Path(f).relative_to(ROOT).parts           # families/<fam>/extracted/<slug>/<ver>/...
        key = (parts[3], parts[4], loc)
        t = open(f, encoding="utf-8", errors="replace").read()
        if "autonumber" not in t:
            continue
        n = len(INSIDE.findall(t))
        if n:
            tot[key] += n
            pages[key] += 1
        normal[key] += len(NORMAL.findall(t))
for k in sorted(set(tot) | set(normal)):
    print(f"{k[0]:32} {k[1]:7} {k[2]}  text-inside-label: {tot[k]:5} notes on {pages[k]:4} pages | label-only: {normal[k]}")
print("TOTAL", sum(tot.values()), "notes,", sum(pages.values()), "pages")
