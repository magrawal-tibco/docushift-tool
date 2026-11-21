"""API reference links written as the resources repository's path (Phase 93, DOCOPS-388).

Until 21 Nov 2026 the converter linked a guide to its API reference as
`en-us-tib-<family>-userdocs-resources/en-us/<product>/api-references/<version>/...`,
the path in the `-resources` repository, because the site's form was not known (6e).
On the site that is a broken relative link. The site serves the tree at
`/us/en/<product>/resources/api-references/...` (Digital Platform's sample), the
form `apirefs.published_url` writes now.

Only links into `api-references/` (archives are not served this way, as far as
known) and only link targets are rewritten: a Markdown `](` target and an HTML `href=` / `src=`
value. Front matter, fenced and indented code and code spans are left alone
(`escapes.split_markdown`, as R002, R003 and R005).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from docushift.sync.apirefs import SERVED_RESOURCES, served_locale
from docushift.transforms import escapes

# `](` (optionally `](<`) or `href=`/`src=` with a quote, then the repository path.
_LINK = re.compile(
    r"(?P<lead>\]\(<?|\b(?:href|src)=[\"'])"
    r"(?P<tree>(?:[a-z]{2}-[a-z]{2}|loc)-[a-z0-9]+-[a-z0-9-]+?-resources)/"
    r"(?P<locale>[a-z]{2}-[a-z]{2})/(?P<slug>[^/\s)\"'>]+)/(?P<rest>api-references/[^\s)\"'>]*)"
)
_CODE_SPAN = re.compile(r"(?<!`)(?P<ticks>`+)(?!`)[^\n]*?(?<!`)(?P=ticks)(?!`)")
QUICK = "-resources/"


@dataclass
class Fixed:
    text: str
    count: int = 0


def _rewrite(chunk: str, into: Fixed, names: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        into.count += 1
        slug = names.get(match["slug"], match["slug"])
        return (f"{match['lead']}/{served_locale(match['locale'])}/{slug}/"
                f"{SERVED_RESOURCES}/{match['rest']}")

    return _LINK.sub(replace, chunk)


def _rewrite_prose(chunk: str, into: Fixed, names: dict[str, str]) -> str:
    """Outside code spans only; the link target after a code-span label is prose."""
    parts, last = [], 0
    for span in _CODE_SPAN.finditer(chunk):
        parts.append(_rewrite(chunk[last:span.start()], into, names))
        parts.append(span.group(0))
        last = span.end()
    parts.append(_rewrite(chunk[last:], into, names))
    return "".join(parts)


def fix_markdown(text: str, frontmatter: bool = True, names: dict[str, str] | None = None) -> Fixed:
    """`text` with every repository-path API link outside code in the served form. Idempotent.

    `names`: catalog slug -> published folder (`config/publish-names.yaml`, Phase 80), so a
    link written before a product folder was shortened lands on the folder that exists.
    """
    names = names or {}
    result = Fixed(text)
    if QUICK not in text:
        return result
    parts: list[str] = []
    for kind, chunk in escapes.split_markdown(text, frontmatter):
        if kind == escapes.PROSE:
            parts.append(_rewrite_prose(chunk, result, names))
        elif kind == escapes.HTML:
            parts.append(_rewrite(chunk, result, names))
        else:
            parts.append(chunk)
    result.text = "".join(parts)
    return result
