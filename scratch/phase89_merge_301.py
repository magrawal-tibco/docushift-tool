"""Phase 89 step 1: add the rebuilt page rows to a published `301.yml`, nothing else.

Reads the rows `phase89_origins.py` wrote (`to` relative to the version folder),
turns each into the served form (`/<locale>/<product>/<doc-class>/<segment>/<to>`),
and adds the rows whose old URL the published file does not have. Existing rows
are never changed; a rebuilt row that disagrees with one is reported. Every new
target's file must exist in the repo's committed tree (`git ls-files`); otherwise the
version is refused, or with `--skip-missing` that row is left out. Rows stay sorted by old URL, as `sync` writes them.

    python scratch/phase89_merge_301.py <repo> <product-folder> <segment> <rebuilt 301.yml> [--apply]
"""
import subprocess
import sys
from pathlib import Path

import yaml

repo, product, segment, rebuilt = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
APPLY = "--apply" in sys.argv
folder = f"en-us/{product}/online-help/{segment}"
published = repo / folder / "301.yml"
lines = published.read_text(encoding="utf-8").splitlines()
header = [line for line in lines if not line.startswith('"')]
rows = {}
for line in lines:
    if line.startswith('"'):
        old, new = yaml.safe_load("{" + line + "}").popitem()
        rows[old] = new
committed = set(subprocess.run(["git", "-C", str(repo), "ls-files", folder], capture_output=True,
                               text=True, check=True).stdout.splitlines())

added, differ, missing = {}, 0, []
for row in yaml.safe_load(rebuilt.read_text(encoding="utf-8"))["redirects"]:
    served = f"/{folder}/{row['to']}"
    if row["from"] in rows:
        differ += rows[row["from"]] != served
        continue
    if served.split("#")[0].lstrip("/") not in committed:
        missing.append(served)
        continue
    added[row["from"]] = served

print(f"{folder}: {len(rows)} rows now, {len(added)} to add, {differ} existing rows differ "
      f"(left as they are), {len(missing)} new targets not committed")
for target in missing[:5]:
    print("   missing:", target)
if missing and "--skip-missing" not in sys.argv:
    sys.exit("refused: a new row points at a page the repo does not have (--skip-missing leaves those rows out)")
if APPLY and added:
    merged = {**rows, **added}
    body = [f'"{old}": "{merged[old]}"' for old in sorted(merged)]
    published.write_text("\n".join(header + body) + "\n", encoding="utf-8", newline="\n")
    print("   written")
