"""R005: Flare's `<madcap:…>` tags left in pages make AEM serve an empty article (Phase 90).

Rewrites published trees with `madcap_tags.fix_markdown`, the rule the converter
applies to every page, so a repaired page reads as a fresh conversion would: the
tags gone, their words kept, code left alone.
"""

from docushift.repairs import Repair, register
from docushift.transforms import madcap_tags


def detect(text: str) -> int:
    """`madcap:` start tags outside code -- what `fix` would remove."""
    return madcap_tags.fix_markdown(text).count


def fix(text: str) -> tuple[str, int]:
    fixed = madcap_tags.fix_markdown(text)
    return fixed.text, fixed.count


R005 = register(Repair(
    id="R005",
    title="<madcap:…> tags left in a page (AEM serves it empty) -> removed, words kept",
    ticket="DOCOPS-344",
    # POSIX ERE for `git grep -E`, either case; `detect` then counts exactly.
    pattern=r"<[mM][aA][dD][cC][aA][pP]:",
    detect=detect,
    fix=fix,
    # The empty article shows as anchors missing on the served page; a staging look
    # at a fixed page is the confirmation.
    confirm="",
    phase="90",
))
