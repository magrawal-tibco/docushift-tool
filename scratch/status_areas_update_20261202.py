"""One-off: refresh the hand-kept notes in config/status-areas.yaml (2 Dec 2026)."""
import re
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "config/status-areas.yaml"
lines = p.read_text(encoding="utf-8").split("\n")


def q(s: str) -> str:
    return '"' + s.replace('"', '\\"') + '"'


UPD = {
    "Publishing to the new site": dict(
        note="All 30 repositories are ready for production under Digital Platform's rule (no major content problem "
             "open; checked 30 Nov and 1 Dec): the last findings on Flogo, Foresight and General were checked on "
             "staging and needed no page change. Production list v4 to be sent.",
        next="2026-12-03", next_step="Send production list v4 (30 repositories) to Digital Platform"),
    "Checking the new site (staging)": dict(
        note="Every published version is checked on staging (725 of 725). The 94 versions earlier shown as not "
             "checked were all switched off on purpose (not migrated) and are no longer counted.",
        next="2026-12-09", next_step="Re-check what changed since the last checks, before the go / no-go on Fri 11 Dec"),
    "Problems found by the checks": dict(
        note="The last content findings holding repositories back were cleared 30 Nov. Translated help checks "
             "(French, German, Spanish, Japanese) sorted 30 Nov: the converter lost the text of 420 notes, and links "
             "to Japanese and accented headings missed; both fixed 1 Dec and going out with the translated layout change.",
        next="2026-12-11", next_step="Go / no-go: every finding logged, explained or fixed"),
    "Go-live blockers on the new site": dict(
        note="Pages placed under a heading row in the menu are left out of the staging menu, and some are not served "
             "at all (Patterns 6.1.2 Query Commands answers 404): 1,236 pages in 18 repositories listed for Digital "
             "Platform (UAT row 22, updated 30 Nov). Per Digital Platform's rule these do not hold repositories back "
             "from production.",
        next="to confirm", next_step="Digital Platform answers on pages under heading rows (UAT row 22)"),
    "Translated help": dict(
        note="Translated help goes live on 14 Dec as it is; each language of each version then moves to the same "
             "layout as English, newest first, one at a time to keep the load on the site low. WebFOCUS Client 9.3.8 "
             "French, German and Spanish are done (1-2 Dec); Japanese 9.3.8 and the 9.3.7 languages are prepared.",
        next="2026-12-04", next_step="Japanese 9.3.8, then WebFOCUS Client 9.3.7 in each language, one at a time"),
}
IBI = ("All 202 versions checked in English, every finding understood; all 7 ibi guide repositories ready for "
       "production. Open with Digital Platform: some pictures not in the picture library (UAT). Translated help goes "
       "live 14 Dec as it is, then moves to the English layout one language and version at a time (French, German "
       "and Spanish WebFOCUS 9.3.8 done 1-2 Dec).")

cur, out, in_ibi, changed = None, [], False, 0
for line in lines:
    m = re.match(r"\s+name:\s*(.*)$", line)
    if m:
        cur = m.group(1).strip().strip('"')
    if re.match(r"\s+IBI:\s*$", line):
        in_ibi = True
    elif in_ibi and re.match(r"\s+reason:\s", line):
        line = re.sub(r"(\s+reason:\s).*", lambda mm: mm.group(1) + q(IBI), line)
        in_ibi, changed = False, changed + 1
    if cur in UPD:
        for key in ("note", "next", "next_step"):
            m2 = re.match(r"(\s+)" + key + r":\s", line)
            if m2:
                value = UPD[cur][key]
                line = f"{m2.group(1)}{key}: {value if key == 'next' else q(value)}"
                changed += 1
    out.append(line)
p.write_text("\n".join(out), encoding="utf-8")
print("fields changed:", changed)
