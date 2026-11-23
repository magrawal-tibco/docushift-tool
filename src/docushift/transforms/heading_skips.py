"""Markdown headings that skip a level, which AEM serves as an empty page (Phase 94, R008).

A page whose headings go from H1 straight to H3 or deeper, or jump two or more levels further
down, is served by staging with its title only (Digital Platform on UAT ibi row 11; measured
23 Nov 2026: 49 of 52 such pages empty). The converter renumbers headings when it writes a
topic (`headings.compact`); the skips come from merging topics into pages afterwards.

Only prose headings are read and rewritten (`escapes.split_markdown`): a `#` line in code, raw
HTML or front matter is left alone. The levels are renumbered with the converter's own rule.
A heading that repeats the H1's words directly under it, with nothing but blank lines between,
is removed first: it is an old procedure heading ("# X" then "#### X"), and renumbering would
show the title twice. Heading words never change, so anchors, menus and links are unaffected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from docushift.transforms import escapes
from docushift.transforms.headings import compact

_HEADING = re.compile(r"^(?P<marks>#{1,6})(?P<rest>[ \t]+\S.*)$")


@dataclass
class Fixed:
    text: str
    count: int = 0


def _words(rest: str) -> str:
    return re.sub(r"\s+#+\s*$", "", rest).strip().lower()


def fix_markdown(text: str) -> Fixed:
    """`text` with heading levels that no longer skip. Idempotent. `count` = lines changed."""
    if "\n#" not in text and not text.startswith("#"):
        return Fixed(text)
    chunks = escapes.split_markdown(text)
    lines: list[str] = []
    prose: list[bool] = []
    for kind, chunk in chunks:
        for line in chunk.splitlines(keepends=True):
            lines.append(line)
            prose.append(kind == escapes.PROSE)
    heads = [i for i, line in enumerate(lines) if prose[i] and _HEADING.match(line.rstrip("\r\n"))]
    if len(heads) < 2:
        return Fixed(text)
    count = 0
    # A repeat of the title directly under it.
    first, second = heads[0], heads[1]
    m1 = _HEADING.match(lines[first].rstrip("\r\n"))
    m2 = _HEADING.match(lines[second].rstrip("\r\n"))
    between = lines[first + 1:second]
    if (len(m1["marks"]) == 1 and len(m2["marks"]) > 1 and _words(m1["rest"]) == _words(m2["rest"])
            and all(not b.strip() for b in between)):
        levels_before = [len(_HEADING.match(lines[i].rstrip("\r\n"))["marks"]) for i in heads]
        if any(b - a >= 2 for a, b in zip(levels_before, levels_before[1:])):
            # drop the repeated heading and the blank line after it
            drop = [second]
            if second + 1 < len(lines) and not lines[second + 1].strip():
                drop.append(second + 1)
            for i in drop:
                lines[i] = ""
            heads = heads[:1] + heads[2:]
            count += 1
    levels = [len(_HEADING.match(lines[i].rstrip("\r\n"))["marks"]) for i in heads]
    new = compact(levels)
    for i, old, level in zip(heads, levels, new):
        if level != old:
            m = _HEADING.match(lines[i].rstrip("\r\n"))
            ending = lines[i][len(lines[i].rstrip("\r\n")):]
            lines[i] = "#" * level + m["rest"] + ending
            count += 1
    if not count:
        return Fixed(text)
    return Fixed("".join(lines), count)
