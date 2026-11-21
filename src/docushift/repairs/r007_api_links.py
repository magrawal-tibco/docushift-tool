"""R007: API reference links written as the resources repository's path (Phase 93).

Rewrites published trees with `api_links.fix_markdown`, the form the converter
writes now (`apirefs.published_url`): `/us/en/<product>/resources/api-references/...`.
"""

import re
from functools import cache
from pathlib import Path

from docushift.repairs import Repair, register
from docushift.transforms import api_links

_NAMES = Path(__file__).resolve().parents[3] / "config" / "publish-names.yaml"


@cache
def _names() -> dict[str, str]:
    """Catalog slug -> published folder, the active lines of `config/publish-names.yaml`."""
    names = {}
    if _NAMES.is_file():
        for line in _NAMES.read_text(encoding="utf-8").splitlines():
            if m := re.match(r"\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line):
                names[m.group(1)] = m.group(2)
    return names


def detect(text: str) -> int:
    """Repository-path API links outside code -- what `fix` would rewrite."""
    return api_links.fix_markdown(text, names=_names()).count


def fix(text: str) -> tuple[str, int]:
    fixed = api_links.fix_markdown(text, names=_names())
    return fixed.text, fixed.count


R007 = register(Repair(
    id="R007",
    title="API reference link written as the resources repo's path -> the site's /us/en/<product>/resources/ form",
    ticket="DOCOPS-388",
    # POSIX ERE for `git grep -E`; `detect` then counts exactly.
    pattern=r"userdocs-resources/[a-z][a-z]-[a-z][a-z]/",
    detect=detect,
    fix=fix,
    confirm="",
    phase="93",
))
