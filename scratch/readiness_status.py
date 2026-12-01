"""Import readiness per repo, with a status Digital Platform can read (read-only).

    python scratch/readiness_status.py            # writes reports/import-readiness-<date>.csv and .md

Statuses, furthest from ready first:
  Fix to merge                      our fixes on content-fix, not on wip yet
  Waiting for staging build         merged to wip, staging has not rebuilt it yet
  Re-check pending: older findings  built; last check predates the rebuild and had open findings
  Findings open                     checked after the rebuild; findings to triage or fix
  Ready pending re-check            every finding understood; the confirming check after the rebuild is left
  Ready                             fixes on wip, rebuilt, checked after that, every finding understood
  Not in this plan                  Spotfire (separate hand-over) or no repo
"""
import collections
import csv
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_readiness import REPOS, git, publish_names, wip_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UNDERSTOOD = {"clean", "explained", "logged"}
ORDER = ["Fix to merge", "Waiting for staging build", "Re-check pending: older findings",
         "Findings open", "Ready pending re-check", "Ready", "Not in this plan"]


def weekend():
    state = json.loads((ROOT / "cache/weekend/state.json").read_text(encoding="utf-8")).get("merges", {})
    queue = list(csv.DictReader(open(ROOT / "cache/weekend/merge-queue.csv", encoding="utf-8")))
    by_repo = {Path(r["repo"]).name: r for r in queue}
    merges = collections.defaultdict(list)
    for key, m in state.get("merges", {}).items():
        merges[Path(m["repo"]).name].append(m)
    batches = {}
    for f in sorted((ROOT / "cache/weekend").glob("[ri][0-9]*.txt")):
        name = f.stem
        summary = f.with_suffix(".summary")
        done = summary.exists() and "DONE" in summary.read_text(encoding="utf-8", errors="replace")
        for line in f.read_text(encoding="utf-8").splitlines():
            if " verify " in f" {line} " and "--product" in line and "--version" in line:
                parts = line.split()
                batches[(parts[parts.index("--product") + 1], parts[parts.index("--version") + 1])] = (
                    name, done)
    return by_repo, merges, batches, [r["id"] for r in queue]


def same_tree(repo: Path) -> bool:
    out = subprocess.run(["git", "-C", str(repo), "merge-tree", "--write-tree", "origin/wip", "origin/content-fix"],
                         capture_output=True, text=True)
    return out.returncode == 0 and out.stdout.split()[0] == git(repo, "rev-parse", "origin/wip^{tree}")



def github_only(bu: str, org: str, repo: Path) -> dict:
    """A resources folder with no local clone (or an empty one): ask GitHub."""
    env = dict(__import__("os").environ)
    env.pop("GH_TOKEN", None)
    if bu == "tibco":
        env["GH_TOKEN"] = subprocess.run(["gh", "auth", "token", "--user", "magrawal-tibco"], capture_output=True,
                                         text=True).stdout.strip()
    def gh(path, jq):
        out = subprocess.run(["gh", "api", f"repos/{org}/{repo.name}/{path}", "--jq", jq], capture_output=True,
                             text=True, env=env)
        return out.stdout.strip() if out.returncode == 0 else None
    row = {"bu": bu, "repo": repo.name, "versions": ""}
    branches = gh("branches", "[.[].name]|join(\",\")")
    if branches is None:
        row["status"], row["note"] = "Not in this plan", "resources: no GitHub repo (local archive index only)"
    elif not branches:
        row["status"], row["note"] = "Not in this plan", "resources: GitHub repo is empty (nothing to publish)"
    elif "wip" in branches.split(",") and "content-fix" in branches.split(","):
        ahead = gh("compare/wip...content-fix", ".ahead_by")
        row["status"] = "Ready" if ahead == "0" else "Fix to merge"
        row["note"] = ("resources; wip = content-fix on GitHub (no local clone)" if ahead == "0"
                       else f"resources; content-fix {ahead} commit(s) ahead (no local clone)")
    else:
        row["status"], row["note"] = "Not in this plan", f"resources: branches {branches}"
    return row


def main() -> None:
    names = publish_names()
    index = list(csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig")))
    fams = collections.defaultdict(list)
    for r in index:
        fams[(r["bu"], r["family"])].append(r)
    by_repo, merges, batches, queue_ids = weekend()
    rows = []
    for (bu, fam), vs in sorted(fams.items()):
        if bu not in REPOS:
            rows.append({"bu": bu, "repo": f"({fam})", "versions": len(vs), "status": "Not in this plan",
                         "note": "Spotfire: handed over separately"})
            continue
        prefix = "en-us-tib-" if bu == "tibco" else "en-us-ibi-"
        repo = REPOS[bu] / f"{prefix}{fam.replace('_', '-')}-userdocs"
        if not (repo / ".git").exists():
            rows.append({"bu": bu, "repo": repo.name, "versions": len(vs), "status": "Not in this plan",
                         "note": "no repo"})
            continue
        git(repo, "fetch", "-q", "origin")
        on_wip = wip_versions(repo)
        vs = [r for r in vs if any((s, r["version"].replace(".", "-").lower()) in on_wip
                                   for s in (r["slug"], names.get(r["slug"], "")))]
        last = git(repo, "log", "-1", "--format=%cs", "--author=Mayur", "origin/wip")
        c = collections.Counter(r["verify_status"] for r in vs)
        understood = sum(c[s] for s in UNDERSTOOD)
        open_now = len(vs) - understood
        after = [r for r in vs if r["verify_date"] and r["verify_date"] >= last]
        after_open = [r for r in after if r["verify_status"] not in UNDERSTOOD]
        before = [r for r in vs if r not in after]
        pending = not same_tree(repo)
        ms = merges.get(repo.name, [])
        unbuilt = [m for m in ms if m["sha"] not in ("nochange", "DRY") and not m.get("live") and not m.get("started")]
        in_batch = sorted({batches[(r["slug"], r["version"])][0] for r in before if (r["slug"], r["version"]) in batches})
        row = {"bu": bu, "repo": repo.name, "versions": len(vs), "understood": understood, "open": open_now,
               "checked_after_last_change": len(after), "last_change_on_wip": last}
        if pending:
            qid = by_repo.get(repo.name, {}).get("id", "")
            pos = queue_ids.index(qid) + 1 if qid in queue_ids else ""
            row["status"] = "Fix to merge"
            row["note"] = (f"in the merge queue ({by_repo[repo.name]['kind']}, row {pos} of {len(queue_ids)})"
                           if qid else "not in the merge queue")
        elif unbuilt:
            row["status"] = "Waiting for staging build"
            row["note"] = "merged " + ", ".join(m["at"][:16].replace("T", " ") for m in unbuilt)
        elif before and any(r["verify_status"] not in UNDERSTOOD for r in before):
            row["status"] = "Re-check pending: older findings"
            row["note"] = f"{len(before)} version(s) to re-check" + (f" in {', '.join(in_batch)}" if in_batch else "")
        elif after_open:
            row["status"] = "Findings open"
            row["note"] = f"{len(after_open)} version(s): triage or fix"
        elif before:
            row["status"] = "Ready pending re-check"
            row["note"] = f"{len(before)} version(s) to re-check" + (f" in {', '.join(in_batch)}" if in_batch else "")
        else:
            row["status"] = "Ready"
            row["note"] = ""
        rows.append(row)
    # Resources repos (API references, archives): copied as-is, not covered by verify. Ready once
    # everything is on wip and staging has built it.
    for bu, root in REPOS.items():
        org = "tibco" if bu == "tibco" else "csg-engops-product-docs"
        for repo in sorted(root.glob("*-resources")):
            if "spotfire" in repo.name:
                continue
            if not (repo / ".git").exists() or not git(repo, "branch", "-a"):
                rows.append(github_only(bu, org, repo))
                continue
            git(repo, "fetch", "-q", "origin")
            files = git(repo, "ls-tree", "-r", "--name-only", "origin/wip", "en-us").splitlines()
            nver = len({"/".join(f.split("/")[1:4]) for f in files if f.count("/") >= 4})
            pending = not same_tree(repo)
            ms = merges.get(repo.name, [])
            unbuilt = [m for m in ms if m["sha"] not in ("nochange", "DRY") and not m.get("live")]
            row = {"bu": bu, "repo": repo.name, "versions": nver,
                   "last_change_on_wip": git(repo, "log", "-1", "--format=%cs", "--author=Mayur", "origin/wip")}
            if pending:
                qid = by_repo.get(repo.name, {}).get("id", "")
                pos = queue_ids.index(qid) + 1 if qid in queue_ids else ""
                row["status"], row["note"] = "Fix to merge", (f"resources; in the merge queue (row {pos} of {len(queue_ids)})"
                                                              if qid else "resources; not in the merge queue")
            elif unbuilt:
                row["status"] = "Waiting for staging build"
                row["note"] = "resources; merged " + ", ".join(m["at"][:16].replace("T", " ") for m in unbuilt)
            else:
                row["status"], row["note"] = "Ready", "resources (API references/archives; copied as-is, not checked line by line)"
            rows.append(row)
    rows.sort(key=lambda r: (ORDER.index(r["status"]) * -1, r["bu"], r["repo"]))
    stamp = date.today().isoformat()
    fields = ["bu", "repo", "status", "versions", "understood", "open", "checked_after_last_change",
              "last_change_on_wip", "note"]
    with open(ROOT / f"reports/import-readiness-status-{stamp}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    counts = collections.Counter(r["status"] for r in rows)
    md = [f"# Import readiness, {stamp}", "", "| Status | Repos |", "|---|---|"]
    md += [f"| {s} | {counts[s]} |" for s in reversed(ORDER) if counts[s]]
    md += ["", "| BU | Repo | Status | Versions | Understood | Open | Note |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['bu']} | {r['repo']} | {r['status']} | {r['versions']} | {r.get('understood', '')} | "
           f"{r.get('open', '')} | {r.get('note', '')} |" for r in rows]
    (ROOT / f"reports/import-readiness-status-{stamp}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
