"""Fast fix-test: is each fix we made visible on staging? (weekend schedule, "two kinds of testing")

Only the pages a fix commit changed, each fetched once from staging, checked for the fix:

  r005   MadCap tags: the article is not empty (has text beyond its title) and shows no `madcap:`
  r007   API links: links into `/resources/api-references/`, none to `...-userdocs-resources/`
  r008   heading levels: the article is not empty (AEM served skip-level pages title-only)
  any    the page is served and its "Last published" date is on or after the fix's commit day

    python scratch/fix_probe.py add <repo> <check> <commit> [<commit> ...]   # list the pages
    python scratch/fix_probe.py add-grep <repo> <check> <git-log --grep text>  # commits by message
    python scratch/fix_probe.py run [--limit N] [--check r007]                # fetch, record

Pages: cache/weekend/fix-pages.csv. Results (latest per page): cache/weekend/fix-results.csv.
A page reads PASS, FAIL (served and rebuilt, fix missing), OLD (not rebuilt since the fix) or
NOT SERVED. Read-only on the repos.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "cache/weekend/fix-pages.csv"
RESULTS = ROOT / "cache/weekend/fix-results.csv"
FIELDS = ["repo", "check", "commit", "day", "path", "url"]
DATE = re.compile(r"[Pp]ublished(?:\s|:|<[^>]{0,80}>){0,8}([A-Z][a-z]{2} \d{1,2}, \d{4})")
UA = {"User-Agent": "docs-migration-check/1.0"}


def git(repo: str, *args: str) -> str:
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def url_of(repo: str, path: str) -> str:
    host = "https://stg-docs.ibi.com" if "ibi-docs-aem" in repo.replace("\\", "/") else "https://stg-docs.tibco.com"
    parts = path.split("/")
    # Staging serves page addresses in lower case (verify.published.own_url).
    return f"{host}/us/en/{'/'.join(parts[1:])[:-3].lower()}.html"


def add(repo: str, check: str, commits: list[str]) -> None:
    rows = list(csv.DictReader(open(PAGES, encoding="utf-8"))) if PAGES.exists() else []
    seen = {(r["repo"], r["path"], r["check"]) for r in rows}
    n = 0
    for commit in commits:
        day = git(repo, "log", "-1", "--format=%cs", commit).strip()
        for path in git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--diff-filter=AM",
                        commit).splitlines():
            if not (path.startswith("en-us/") and path.endswith(".md")):
                continue
            if (repo, path, check) in seen:
                continue
            seen.add((repo, path, check))
            rows.append({"repo": repo, "check": check, "commit": commit[:10], "day": day, "path": path,
                         "url": url_of(repo, path)})
            n += 1
    PAGES.parent.mkdir(parents=True, exist_ok=True)
    with open(PAGES, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{n} page(s) added; {len(rows)} listed")


def fetch(url: str) -> tuple[int, str]:
    url = urllib.parse.quote(url, safe=":/#?=&%")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, ""


def article_text(html: str) -> str:
    m = re.search(r"<(article|main)\b[\s\S]*?</\1>", html)
    body = m.group(0) if m else html
    body = re.sub(r"<(script|style|nav|header|footer)\b[\s\S]*?</\1>", " ", body)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", body))).strip()


def judge(row: dict, status: int, html: str) -> tuple[str, str]:
    if status != 200 or not html:
        return "NOT SERVED", f"HTTP {status}"
    m = DATE.search(html)
    published = ""
    if m:
        published = m.group(1)
        if datetime.strptime(published, "%b %d, %Y").date() < date.fromisoformat(row["day"]):
            return "OLD", f"last published {published}"
    check = row["check"]
    if check == "r005":
        text = article_text(html)
        if "madcap:" in html.lower():
            return "FAIL", "madcap: still in the page"
        if len(text) < 300:
            return "FAIL", f"article looks empty ({len(text)} characters)"
    elif check == "r008":
        text = article_text(html)
        if len(text) < 300:
            return "FAIL", f"article looks empty ({len(text)} characters)"
    elif check == "r007":
        if "userdocs-resources/" in html:
            return "FAIL", "a link still names the resources repo"
        if "/resources/api-references/" not in html:
            return "FAIL", "no link into /resources/api-references/"
    return "PASS", f"last published {published or '?'}"


def run(limit: int, only: str) -> None:
    rows = list(csv.DictReader(open(PAGES, encoding="utf-8")))
    done = {}
    if RESULTS.exists():
        done = {(r["url"], r["check"]): r for r in csv.DictReader(open(RESULTS, encoding="utf-8"))}
    todo = [r for r in rows if (not only or r["check"] == only)
            and done.get((r["url"], r["check"]), {}).get("result") != "PASS"]
    for r in todo[:limit] if limit else todo:
        status, html = fetch(r["url"])
        result, note = judge(r, status, html)
        done[(r["url"], r["check"])] = {**r, "result": result, "note": note,
                                        "at": datetime.now().strftime("%Y-%m-%d %H:%M")}
        time.sleep(0.3)
    with open(RESULTS, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS + ["result", "note", "at"])
        w.writeheader()
        w.writerows(done.values())
    tally: dict[tuple[str, str], int] = {}
    for r in done.values():
        tally[(r["check"], r["result"])] = tally.get((r["check"], r["result"]), 0) + 1
    for (check, result), n in sorted(tally.items()):
        print(f"{check:6} {result:11} {n}")
    for r in done.values():
        if r["result"] == "FAIL":
            print(f"FAIL {r['url']}  {r['note']}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "add":
        add(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif cmd == "add-grep":
        repo, check, text = sys.argv[2], sys.argv[3], sys.argv[4]
        commits = git(repo, "log", "--format=%H", f"--grep={text}", "origin/content-fix").split()
        add(repo, check, commits)
    else:
        args = sys.argv[2:]
        limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 0
        only = args[args.index("--check") + 1] if "--check" in args else ""
        run(limit, only)


if __name__ == "__main__":
    main()
