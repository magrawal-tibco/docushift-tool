"""Phase 97: sort each changed hunk between a fresh relaid-out tree and the repo's relaid-out tree into the
changes the fixes are expected to make, so anything else stands out.

    python scratch/locale_diff_kinds.py <fresh-tree> <repo-tree> [--show N]
"""
import collections
import difflib
import re
import sys
import unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
fresh, repo = Path(sys.argv[1]), Path(sys.argv[2])
show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 0
ANCHOR = re.compile(r"(#)([^)\"'\s]+)")


def fold(s: str) -> str:
    """The old anchor rule's fold: drop accents and voicing marks."""
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


kinds, ex = collections.Counter(), collections.defaultdict(list)
for p in fresh.rglob("*.md"):
    rel = p.relative_to(fresh)
    if not (repo / rel).exists():
        continue
    a = (repo / rel).read_text(encoding="utf-8").splitlines()
    b = p.read_text(encoding="utf-8").splitlines()
    if a == b:
        continue
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        old, new = "\n".join(a[i1:i2]), "\n".join(b[j1:j2])
        if ANCHOR.sub(lambda m: "#" + fold(m.group(2)), new) == old:
            k = "anchor keeps accents/voicing"
        elif re.sub(r"\s+", "", old) == re.sub(r"\s+", "", new):
            k = "whitespace only"
        elif any(x in new for x in ("&amp;amp;", "&amp;nbsp;", "&amp;gt;", "&amp;lt;", "&amp;quot;", "&amp;apos;")):
            k = "entity shown literally"
        elif fold(re.sub(r"\W+", "", old)) in fold(re.sub(r"\W+", "", ANCHOR.sub("#", new))) and len(new) > len(old):
            k = "text added (label text kept)"
        elif ANCHOR.sub("#", old) == ANCHOR.sub("#", new):
            k = "anchor changed (same text)"
        else:
            k = "other"
        kinds[k] += 1
        ex[k].append((str(rel), old[:200], new[:200]))
print(dict(kinds))
for rel, o, n in ex["other"][:show]:
    print("\n[other]", rel, "\n -", o.replace("\n", " / "), "\n +", n.replace("\n", " / "))
