"""Which TIBCO/ibi repos are ready for Digital Platform to import to production (read-only).

Per repo: are all our fixes on `wip` (content-fix == wip), when did `wip` last change
from our side, and do the staging checks (reports/verify/INDEX.csv) cover every version
after that change with every finding understood (clean, explained or logged in Jira)?

    python scratch/import_readiness.py > reports/import-readiness-2026-11-20.csv
"""
import collections
import csv
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPOS = {"tibco": Path("C:/github/tibco-docs-aem"), "ibi": Path("C:/github/ibi-docs-aem")}
UNDERSTOOD = {"clean", "explained", "logged"}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


def wip_versions(repo: Path) -> set[tuple[str, str]]:
    """(product folder, version folder) pairs on origin/wip."""
    out = git(repo, "ls-tree", "-r", "-d", "--name-only", "origin/wip", "en-us").splitlines()
    return {tuple(p.split("/")[1:4:2]) for p in out if p.count("/") == 3}


def publish_names() -> dict[str, str]:
    names = {}
    for line in open(ROOT / "config/publish-names.yaml", encoding="utf-8"):
        m = re.match(r"\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m:
            names[m.group(1)] = m.group(2)
    return names


def main() -> None:
    names = publish_names()
    rows = list(csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig")))
    fams = collections.defaultdict(list)
    for r in rows:
        if r["bu"] in REPOS:
            fams[(r["bu"], r["family"])].append(r)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["bu", "repo", "pending_on_content_fix", "wip_last_ours", "versions", "understood",
                  "lost", "issues", "stale", "not_checked", "checked_before_last_wip", "ready"])
    for (bu, fam), vs in sorted(fams.items()):
        prefix = "en-us-tib-" if bu == "tibco" else "en-us-ibi-"
        repo = REPOS[bu] / f"{prefix}{fam.replace('_', '-')}-userdocs"
        if not (repo / ".git").exists():
            out.writerow([bu, repo.name, "no repo", "", len(vs), "", "", "", "", "", "", "no"])
            continue
        pending = int(git(repo, "rev-list", "--count", "origin/wip..origin/content-fix") or 0)
        last = git(repo, "log", "-1", "--format=%cs", "--author=Mayur", "origin/wip")
        # A version not on wip (removed on Karan's list, never published, or still on
        # content-fix) is not something production imports from this repo yet.
        on_wip = wip_versions(repo)
        vs = [r for r in vs if any((s, r["version"].replace(".", "-").lower()) in on_wip
                                   for s in (r["slug"], names.get(r["slug"], "")))]
        c = collections.Counter(r["verify_status"] for r in vs)
        understood = sum(c[s] for s in UNDERSTOOD)
        not_checked = c["not-verified"] + c[""]
        before = sum(1 for r in vs if r["verify_status"] in UNDERSTOOD | {"lost", "issues"}
                     and r["verify_date"] and r["verify_date"] < last)
        ready = ("yes" if not pending and not (c["lost"] or c["issues"] or c["stale"] or not_checked)
                 and not before else "no")
        out.writerow([bu, repo.name, pending, last, len(vs), understood, c["lost"], c["issues"],
                      c["stale"], not_checked, before, ready])


if __name__ == "__main__":
    main()
