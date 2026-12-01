"""Production readiness per repo by Digital Platform's rule (read-only; user, 26 Nov).

A repo is ready when it has no major *content* issue. An issue that is AEM's to fix
(configuration or code) does not hold a repo back.

    python scratch/production_readiness.py      # writes reports/production-readiness-<date>.csv and .md

Every version's latest `verify` findings are triaged as `verify --retriage` does, and each
finding is put on one side:
  content   ours to fix: decision `ours`, a `logged` issue of ours still open in Jira,
            or not triaged yet. Major when the finding is an error (text, page or picture lost);
            a warning (menu order, a moved row) is minor.
  aem       decision `platform`, or a `logged` issue Digital Platform owns.
  none      accepted, as in the source documents, a checker issue (not content),
            or a logged issue of ours already Done in Jira (fixed; the next check confirms).
"""
import collections
import csv
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from docushift.verify import triage  # noqa: E402
from docushift.verify.issues import page_of  # noqa: E402

# Jira issues named by triage entries, by side (Jira status read 26 Nov).
AEM = {"DOCOPS-344", "DOCOPS-345", "DOCOPS-346", "DOCOPS-347", "DOCOPS-351", "DOCOPS-353", "DOCOPS-365",
       "DOCOPS-371", "DOCOPS-376", "DOCOPS-377", "DOCOPS-322", "DOCOPS-348"}
CHECKER = {"DOCOPS-366", "DOCOPS-386"}           # the checker's own false findings / old-site menu order
DONE = {"DOCOPS-250", "DOCOPS-352", "DOCOPS-354", "DOCOPS-313", "DOCOPS-343", "DOCOPS-349", "DOCOPS-360", "DOCOPS-362", "DOCOPS-363", "DOCOPS-364"}
CONTENT_TICKETS = {"DOCOPS-336", "DOCOPS-370", "DOCOPS-372", "DOCOPS-373", "DOCOPS-374"}


def side(entry, severity: str) -> str:
    if entry is None:
        return "content-major" if severity == "error" else "content-minor"
    d, t = entry.decision, entry.ticket
    if d in ("accepted", "source"):
        return "none"
    if d == "platform" or t in AEM:
        return "aem"
    if t in CHECKER or t in DONE:
        return "none"
    return "content-major" if severity == "error" else "content-minor"


def main() -> None:
    entries = triage.load(ROOT / "config/verify-triage.yaml")
    db = sqlite3.connect(ROOT / "cache/state.db")
    db.row_factory = sqlite3.Row
    repairs = {(r["slug"], r["version"], r["repair"]): r["state"] for r in db.execute("SELECT * FROM repair_status")}
    latest = {(r["slug"], r["version"]): r for r in db.execute(
        "SELECT v.* FROM verify_result v JOIN (SELECT slug, version, MAX(at) AS at FROM verify_result "
        "GROUP BY slug, version) m ON v.slug = m.slug AND v.version = m.version AND v.at = m.at")}
    index = list(csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig")))
    repos: dict[tuple[str, str], dict] = {}
    why: dict[tuple[str, str], collections.Counter] = collections.defaultdict(collections.Counter)
    # Versions switched off (convert_eligible false: do_not_migrate, or removed at the user's request)
    # are not in the repos and not published; INDEX still lists them from an earlier sync (1 Dec).
    eligible = {(c["slug"], c["version"]) for c in csv.DictReader(open(ROOT / "config/versions.csv", encoding="utf-8-sig"))
                if c["convert_eligible"] == "true"}
    for r in index:
        if r["bu"] not in ("tibco", "ibi") or (r["slug"], r["version"]) not in eligible:
            continue
        key = (r["bu"], r["family"])
        row = repos.setdefault(key, collections.Counter())
        row["versions"] += 1
        res = latest.get((r["slug"], r["version"]))
        if res is None:
            row["not checked"] += 1
            continue
        hit = collections.Counter()
        for f in db.execute("SELECT * FROM findings WHERE run_id = ? AND slug = ? AND version = ? AND stage = 'verify'",
                            (res["run_id"], r["slug"], r["version"])):
            if (f["severity"] or "").lower() == "note":
                continue  # information, never counted by verify either
            entry, _ = triage.decide(entries, repairs, f["code"], r["slug"], r["version"],
                                     page_of(f["path"] or "", res["target"] or ""))
            s = side(entry, (f["severity"] or "").lower())
            n = int(f["count"] or 1)
            hit[s] += n
            if s.startswith("content"):
                label = entry.ticket if entry is not None and entry.ticket else (
                    f"ours: {f['code']}" if entry is not None else f"not triaged: {f['code']}")
                why[key][f"{label} ({s.split('-')[1]})"] += n
        for s, n in hit.items():
            row[s] += n
        if hit["content-major"]:
            row["versions with major content"] += 1
    out = []
    for (bu, fam), c in sorted(repos.items()):
        prefix = "en-us-tib-" if bu == "tibco" else "en-us-ibi-"
        if c["content-major"]:
            status = "Not ready: content"
        elif c["not checked"] == c["versions"]:
            status = "Not checked"
        elif c["content-minor"]:
            status = "Ready (minor content notes)"
        else:
            status = "Ready"
        out.append({"bu": bu, "repo": f"{prefix}{fam.replace('_', '-')}-userdocs", "status": status,
                    "versions": c["versions"], "not_checked": c["not checked"],
                    "versions_with_major_content": c["versions with major content"],
                    "content_major": c["content-major"], "content_minor": c["content-minor"], "aem_side": c["aem"],
                    "reasons": "; ".join(f"{k}: {n}" for k, n in why[(bu, fam)].most_common(6))})
    order = ["Ready", "Ready (minor content notes)", "Not ready: content", "Not checked"]
    out.sort(key=lambda r: (order.index(r["status"]), r["bu"], r["repo"]))
    stamp = date.today().isoformat()
    path = ROOT / f"reports/production-readiness-{stamp}.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(f"{r['status']:28} {r['repo']:45} v={r['versions']:>3} major={r['content_major']:>5} "
              f"minor={r['content_minor']:>5} aem={r['aem_side']:>5} nc={r['not_checked']:>3} | {r['reasons'][:150]}")
    print("->", path)


if __name__ == "__main__":
    main()
