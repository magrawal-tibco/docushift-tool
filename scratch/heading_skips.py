"""Pages whose Markdown headings skip levels (outside code), per repo on origin/wip (read-only).

first: the first heading after the H1 is ### or deeper (Digital Platform, UAT ibi row 11: such
pages are served empty).  any: a jump of 2+ levels somewhere else on the page.

    python scratch/heading_skips.py <repo> [<repo> ...]   -> cache/heading-skips.csv
"""
import collections
import csv
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
FENCE = re.compile(r"^\s*(```|~~~)")
H = re.compile(r"^(#{1,6})\s+\S")


def levels(text: str) -> list[int]:
    out, code = [], False
    for line in text.splitlines():
        if FENCE.match(line):
            code = not code
            continue
        if not code and (m := H.match(line)):
            out.append(len(m.group(1)))
    return out


rows = []
for repo in sys.argv[1:]:
    files = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "--name-only", "origin/wip", "en-us"],
                           capture_output=True, text=True).stdout.split()
    files = [f for f in files if f.endswith(".md") and "/online-help/" in f]
    data = subprocess.run(["git", "-C", repo, "cat-file", "--batch"],
                          input="".join(f"origin/wip:{f}\n" for f in files).encode(), capture_output=True).stdout
    i, c = 0, collections.Counter()
    for f in files:
        j = data.index(b"\n", i)
        size = int(data[i:j].split()[2])
        body = data[j + 1:j + 1 + size].decode("utf-8", "replace")
        i = j + 1 + size + 1
        lv = levels(body)
        first = len(lv) >= 2 and lv[0] == 1 and lv[1] >= 3
        anyskip = any(b - a >= 2 for a, b in zip(lv, lv[1:]))
        c["pages"] += 1
        if first or anyskip:
            kind = "first" if first else "any"
            c[kind] += 1
            rows.append((repo.replace("\\", "/").split("/")[-1], f, kind, ",".join(map(str, lv[:10]))))
    print(repo.replace("\\", "/").split("/")[-1], dict(c), flush=True)
with open("C:/github/docushift-tool/cache/heading-skips.csv", "w", encoding="utf-8", newline="") as fh:
    csv.writer(fh).writerows(rows)
