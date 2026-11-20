"""Flare's own `<madcap:…>` tags, which make AEM serve an empty article (Phase 90).

A page that still holds one -- almost always inside raw HTML the converter passes
through (`tables.passthrough`) -- is served by staging with its title and nothing
else: EMS "Configuring the FTL Server Cluster" 10.4.3-10.5.1, BusinessEvents
"Domain Object Override Settings Reference", Reward 22.3.0's Analytics User Guide,
iProcess Engine 11.10.0 "Lists" (DOCOPS-344, found 2026-11-21). Two kinds occur in
the published trees: `conditionaltext` (1,798) and `xref` (25).

The tags are removed and what they hold is kept: `i10.0-<madcap:conditionaltext>u
</madcap:conditionaltext>` reads `i10.0-u`, and an `xref` keeps its link text as
plain text -- its `href` names an old `.htm` file or a Word bookmark, neither of
which exists on AEM. Front matter, fenced and indented code and code spans are left
alone (`escapes.split_markdown`, the classification R002 and R003 use), so a tag
shown as an example stays as typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from docushift.transforms import escapes

# One start, end or empty `madcap:` tag, attributes and line breaks inside it allowed.
_TAG = re.compile(r"</?madcap:[a-z][\w.-]*(?:\s[^<>]*)?/?>", re.IGNORECASE)
_START = re.compile(r"<madcap:", re.IGNORECASE)

# Prose: a code span is skipped whole, so a tag inside one stays as typed.
_PROSE = re.compile(r"(?P<code>(?<!`)(?P<ticks>`+)(?!`)[^\n]*?(?<!`)(?P=ticks)(?!`))|(?P<tag>" + _TAG.pattern + ")",
                    re.IGNORECASE)


@dataclass
class Fixed:
    text: str
    count: int = 0


def _drop(chunk: str, into: Fixed) -> str:
    def replace(match: re.Match[str]) -> str:
        if not match.group(0).startswith("</"):
            into.count += 1
        return ""

    return _TAG.sub(replace, chunk)


def _drop_prose(chunk: str, into: Fixed) -> str:
    def replace(match: re.Match[str]) -> str:
        if match.group("code") is not None:
            return match.group(0)
        if not match.group("tag").startswith("</"):
            into.count += 1
        return ""

    return _PROSE.sub(replace, chunk)


def fix_markdown(text: str, frontmatter: bool = True) -> Fixed:
    """`text` with every `madcap:` tag outside code removed, its content kept. Idempotent.

    The count is the start (or empty) tags removed; a lone end tag goes uncounted.
    """
    result = Fixed(text)
    if not _START.search(text) and "</madcap:" not in text.lower():
        return result
    # Raw HTML comes one line per run; join each block so a tag broken over lines
    # is still one match.
    runs: list[tuple[str, str]] = []
    for kind, chunk in escapes.split_markdown(text, frontmatter):
        if runs and kind == escapes.HTML and runs[-1][0] == escapes.HTML:
            runs[-1] = (kind, runs[-1][1] + chunk)
        else:
            runs.append((kind, chunk))
    parts: list[str] = []
    for kind, chunk in runs:
        if kind == escapes.PROSE:
            parts.append(_drop_prose(chunk, result))
        elif kind == escapes.HTML:
            parts.append(_drop(chunk, result))
        else:
            parts.append(chunk)
    result.text = "".join(parts)
    return result
