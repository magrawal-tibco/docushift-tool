"""R008: headings that skip a level make AEM serve the page empty (Phase 94).

Rewrites published trees with `heading_skips.fix_markdown`: prose headings renumbered with the
converter's own rule, and a repeat of the page title directly under it removed.
"""

from docushift.repairs import Repair, register
from docushift.transforms import heading_skips


def detect(text: str) -> int:
    """Heading lines `fix` would change."""
    return heading_skips.fix_markdown(text).count


def fix(text: str) -> tuple[str, int]:
    fixed = heading_skips.fix_markdown(text)
    return fixed.text, fixed.count


R008 = register(Repair(
    id="R008",
    title="headings that skip a level (AEM serves the page empty) -> renumbered, repeated title removed",
    ticket="DOCOPS-344",
    # POSIX ERE for `git grep -E`: a page with an H3 or deeper; `detect` then counts exactly.
    pattern=r"^###",
    detect=detect,
    fix=fix,
    confirm="",
    phase="94",
))
