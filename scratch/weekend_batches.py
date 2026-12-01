"""Write a weekend check batch: one `verify` line (English, `--refresh-rebuilt`; Phase 95) per version of the given families
that is in the repo's `origin/content-fix` (what `wip` holds once the weekend merges are in).

    python scratch/weekend_batches.py <out-file> --bu tibco --family ems --family ftl ... [--title "..."]

Versions come from reports/verify/INDEX.csv (catalog spelling), kept when their folder is in
content-fix, the same match as scratch/import_readiness.py. Newest version first per product, so
a stopped batch has covered what readers see first.
"""
import argparse
import collections
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_readiness import REPOS, git, publish_names  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from docushift.utils.csvio import natural_version_key  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--bu", required=True)
    ap.add_argument("--family", action="append", required=True)
    ap.add_argument("--title", default="")
    # Phase 95 (user, 26 Nov): English only for now, and a version fetched again only when
    # staging rebuilt it. --all-locales / --full-refresh write the old line.
    ap.add_argument("--all-locales", action="store_true", help="check every language (default en-us only)")
    ap.add_argument("--full-refresh", action="store_true", help="--refresh instead of --refresh-rebuilt")
    args = ap.parse_args()
    head = "verify" if args.all_locales else "--locale en-us verify"
    fetch = "--refresh" if args.full_refresh else "--refresh-rebuilt"
    names = publish_names()
    rows = [r for r in csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig"))
            if r["bu"] == args.bu]
    prefix = "en-us-tib-" if args.bu == "tibco" else "en-us-ibi-"
    target = "../tibco-docs-aem/" if args.bu == "tibco" else "../ibi-docs-aem/"
    lines, counts = [], collections.Counter()
    for fam in args.family:
        repo = REPOS[args.bu] / f"{prefix}{fam.replace('_', '-')}-userdocs"
        out = git(repo, "ls-tree", "-r", "-d", "--name-only", "origin/content-fix", "en-us").splitlines()
        have = {tuple(p.split("/")[1:4:2]) for p in out if p.count("/") == 3}
        by_product = collections.defaultdict(list)
        for r in rows:
            if r["family"] != fam:
                continue
            seg = r["version"].replace(".", "-").lower()
            if any((s, seg) in have for s in (r["slug"], names.get(r["slug"], ""))):
                by_product[r["slug"]].append(r["version"])
        for slug in sorted(by_product):
            for v in sorted(set(by_product[slug]), key=natural_version_key, reverse=True):
                lines.append(f"{head} --target-dir {target} --product {slug} --version {v} {fetch}")
                counts[fam] += 1
    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {args.title or 'Weekend check'}: {len(lines)} versions "
                f"({', '.join(f'{k} {n}' for k, n in counts.items())}). Written by scratch/weekend_batches.py.\n")
        f.write("\n".join(lines) + "\n")
    print(f"{args.out}: {len(lines)} versions; {dict(counts)}")


if __name__ == "__main__":
    main()
