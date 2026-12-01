"""Weekend runner (reports/weekend-schedule-2026-11-21.md, "Autonomy design").

Two kinds of lane, each one process the user starts with `nohup`:

  merges        one merge to `wip` at a time from cache/weekend/merge-queue.csv, by PR
                with a standard merge commit (never a push to wip, never a branch delete).
                One every 45 min on schedule (user, 22 Nov), built or not; staging probed every
                15 min and logged; nothing updated 4 h after a merge -> cache/weekend/ALERT.txt.
  checks-tibco  verify batches from cache/weekend/checks-tibco.txt, in order, through
  checks-ibi    scratch/overnight.sh, each once the merges it waits for are live.

    python scratch/weekend_runner.py --lane merges [--dry-run] [--once]
    python scratch/weekend_runner.py --lane checks-tibco [--dry-run]
    python scratch/weekend_runner.py --status

State: cache/weekend/state.json (one writer per lane: each lane writes only its own key).
Log:   cache/weekend/<lane>.log.  Lock: cache/weekend/.lock-<lane> (a directory).

merge-queue.csv columns: id,repo,kind,base,gate,note
  kind  pr        one PR content-fix -> wip
        stepwise  Phase 92 steps (scratch/stepwise_merge.py), then the final PR
  gate  empty, or a file that must contain DONE first (R006: cache/weekend/r006-done.txt)
checks-<site>.txt lines: <batch file> | <queue ids it waits for, space-separated>
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEEKEND = ROOT / "cache/weekend"
STATE = WEEKEND / "state.json"
QUEUE = WEEKEND / "merge-queue.csv"
ALERT = WEEKEND / "ALERT.txt"
TICK = 15 * 60
PROBE_LIMIT = 20 * 60          # a stuck staging request must not hold the merges (22 Nov)
MIN_GAP = timedelta(minutes=45)
DROPPED_AFTER = timedelta(hours=4)
LIVE_WATCH = timedelta(hours=12)       # keep probing a started merge until live, at most this long
LIVE_ENOUGH = timedelta(hours=3)       # checks may start this long after a build started, even if not all live
CO_AUTHOR = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
PR_FOOTER = "🤖 Generated with [Claude Code](https://claude.com/claude-code)"

LANE = "?"
DRY = False


# -- plumbing ----------------------------------------------------------------------

def now() -> datetime:
    return datetime.now().replace(microsecond=0)


def log(msg: str) -> None:
    line = f"{now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    with open(WEEKEND / f"{LANE}.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def alert(msg: str) -> None:
    log("ALERT " + msg)
    with open(ALERT, "a", encoding="utf-8") as f:
        f.write(f"{now():%Y-%m-%d %H:%M:%S} [{LANE}] {msg}\n")


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_lane(key: str, value) -> None:
    """Re-read, set only this lane's key, write atomically: lanes never overwrite each other."""
    if DRY:
        return
    state = load_state()
    state[key] = value
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, STATE)


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None, check: bool = True) -> str:
    done = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    if check and done.returncode:
        raise RuntimeError(f"{' '.join(cmd[:4])}... failed ({done.returncode}): {done.stderr.strip()[:500]}")
    return done.stdout


def git(repo: str, *args: str, check: bool = True) -> str:
    return run(["git", "-C", repo, *args], check=check)


def gh_env(repo: str) -> dict:
    env = dict(os.environ)
    env.pop("GH_TOKEN", None)
    if "tibco-docs-aem" in repo.replace("\\", "/"):
        env["GH_TOKEN"] = run(["gh", "auth", "token", "--user", "magrawal-tibco"]).strip()
    return env


def slug_of(repo: str) -> str:
    url = git(repo, "remote", "get-url", "origin").strip()
    m = re.search(r"github\.com[:/](.+?/.+?)(?:\.git)?$", url)
    if not m:
        raise RuntimeError(f"no GitHub remote for {repo}")
    return m.group(1)


def lock(lane: str) -> Path:
    path = WEEKEND / f".lock-{lane}"
    try:
        path.mkdir()
    except FileExistsError:
        pid = (path / "pid").read_text().strip() if (path / "pid").exists() else "?"
        raise SystemExit(f"lane {lane} already running (pid {pid}); remove {path} if stale")
    (path / "pid").write_text(str(os.getpid()))
    return path


# -- merges ----------------------------------------------------------------------

def queue() -> list[dict]:
    with open(QUEUE, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["id"] and not r["id"].startswith("#")]


def gate_open(row: dict) -> bool:
    gate = row.get("gate", "").strip()
    if not gate:
        return True
    path = ROOT / gate
    return path.is_file() and "DONE" in path.read_text(encoding="utf-8", errors="replace")


def wip_has_everything(repo: str) -> bool:
    """`wip` already holds what content-fix brings: their merge equals wip's tree."""
    git(repo, "fetch", "-q", "origin")
    base = "origin/wip"
    f = WEEKEND / f"stepwise-{Path(repo).name}.json"
    if f.exists():
        base = json.loads(f.read_text(encoding="utf-8"))["base"]
    out = subprocess.run(["git", "-C", repo, "merge-tree", "--write-tree", base, "origin/content-fix"],
                         capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError("merge of origin/wip and origin/content-fix conflicts: stop and report")
    return out.stdout.split()[0] == git(repo, "rev-parse", "origin/wip^{tree}").strip()


def open_and_merge(repo: str, head: str, title: str, body: str) -> str:
    """PR head -> wip, merged with a merge commit; returns the merge commit's sha."""
    env = gh_env(repo)
    slug = slug_of(repo)
    if DRY:
        log(f"DRY would open PR {slug} {head} -> wip: {title}")
        return "DRY"
    url = run(["gh", "pr", "create", "--repo", slug, "--base", "wip", "--head", head,
               "--title", title, "--body", f"{body}\n\n{PR_FOOTER}"], env=env).strip().splitlines()[-1]
    number = url.rstrip("/").rsplit("/", 1)[-1]
    run(["gh", "pr", "merge", number, "--repo", slug, "--merge"], env=env)
    for _ in range(10):
        info = json.loads(run(["gh", "pr", "view", number, "--repo", slug, "--json", "state,mergeCommit"], env=env))
        if info.get("state") == "MERGED" and info.get("mergeCommit"):
            sha = info["mergeCommit"]["oid"]
            git(repo, "fetch", "-q", "origin")
            log(f"merged {url} = {sha[:8]}")
            return sha
        time.sleep(15)
    raise RuntimeError(f"{url} did not report merged")


def probe(repo: str, sha: str, base: str) -> dict:
    """stg_probe_merge.py, one page per version: counts per state."""
    try:
        out = subprocess.run([sys.executable, str(ROOT / "scratch/stg_probe_merge.py"), repo, sha, "--base", base,
                              "--pages", "1"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=PROBE_LIMIT).stdout
    except subprocess.TimeoutExpired:
        log(f"probe of {Path(repo).name} {sha[:8]} took over {PROBE_LIMIT // 60} min; skipped this round")
        return {}
    counts: dict[str, int] = {}
    for line in out.splitlines():
        m = re.match(r"(UPDATED|OLD|MIXED|UNSURE|NOT SERVED)\s", line)
        if m:
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return counts


def next_merge(row: dict, merges: dict) -> tuple[str, str, str, str] | None:
    """(head, title, body, key) of the next merge this row needs, or None when it is done."""
    repo, rid = row["repo"], row["id"]
    same_tree = wip_has_everything(repo)
    merged = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor", "origin/content-fix",
                             "origin/wip"]).returncode == 0
    if merged or (same_tree and row["kind"] != "stepwise"):
        return None
    if same_tree and not any(k.startswith(f"{rid}#") for k in merges):
        return None    # a stepwise repo with nothing to bring and no steps made
    if row["kind"] == "stepwise":
        left = run([sys.executable, str(ROOT / "scratch/stepwise_merge.py"), repo, "--check"], cwd=ROOT)
        n_left = int(left.split()[0])
        steps_done = sum(1 for k in merges if k.startswith(f"{rid}#"))
        if n_left:
            branch = f"stepwise/{Path(repo).name}-{steps_done + 1}"
            if DRY:
                plan = run([sys.executable, str(ROOT / "scratch/stepwise_merge.py"), repo, "--plan"], cwd=ROOT)
                log(f"DRY {rid}: would build {branch}; plan:\n{plan}")
                return branch, f"Step {steps_done + 1}: content-fix to wip", "", f"{rid}#{steps_done + 1}"
            out = run([sys.executable, str(ROOT / "scratch/stepwise_merge.py"), repo, "--build-next", branch],
                      cwd=ROOT)
            log(out.strip())
            label = re.search(r"versions: (.*)", out)
            return (branch, f"Step {steps_done + 1} from content-fix: {label.group(1)[:80] if label else ''}",
                    f"Phase 92: content-fix reaches wip in FOCUS-sized steps.\n\n{out.strip()}",
                    f"{rid}#{steps_done + 1}")
        # Every step merged: a merge commit of wip and content-fix with wip's own tree, by PR
        # (GitHub's own merge of content-fix would conflict where content-fix renamed folders).
        branch = f"stepwise/{Path(repo).name}-final"
        if DRY:
            return branch, "Merge content-fix into wip (steps complete)", "", f"{rid}#final"
        out = run([sys.executable, str(ROOT / "scratch/stepwise_merge.py"), repo, "--final", branch], cwd=ROOT)
        log(out.strip())
        return (branch, f"Merge content-fix into wip: {Path(repo).name} steps complete",
                "Phase 92: every step is on wip; this merge records content-fix's history and changes no file.",
                f"{rid}#final")
    return ("content-fix", f"Merge content-fix into wip ({row.get('note') or Path(repo).name})",
            "Fixes on content-fix, merged by PR (weekend schedule 21-23 Nov).", f"{rid}#final")


def lane_merges(once: bool) -> None:
    state = load_state().get("merges", {})
    merges: dict = state.get("merges", {})
    log(f"merges lane start ({len(merges)} merge(s) recorded){' DRY RUN' if DRY else ''}")
    while True:
        if state.get("stopped"):
            log(f"lane stopped earlier: {state['stopped']}; remove it from state.json to resume")
            return
        # 1. Watch every merge not yet live.
        waiting = None
        for key, m in merges.items():
            if m.get("live") or m["sha"] in ("DRY", "nochange"):
                continue
            at = datetime.fromisoformat(m["at"])
            if m.get("started") and now() - at > LIVE_WATCH:
                continue
            # once a build has started, re-probe at most hourly (big repos take minutes per probe)
            if m.get("started") and m.get("probed") and now() - datetime.fromisoformat(m["probed"]) < timedelta(hours=1):
                continue
            counts = probe(m["repo"], m["sha"], m["base"])
            m["probe"], m["probed"] = counts, now().isoformat()
            total = sum(counts.values())
            if not m.get("started") and (counts.get("UPDATED") or counts.get("MIXED")):
                m["started"] = now().isoformat()
                log(f"{key}: build started {counts}")
            if total and counts.get("UPDATED") == total:
                m["live"] = now().isoformat()
                log(f"{key}: live ({total} versions)")
            # On schedule (user, 22 Nov): the next merge goes MIN_GAP after this one, built or not.
            # A merge with nothing updated after DROPPED_AFTER is alerted once, and the lane goes on.
            if not m.get("started") and now() - at >= DROPPED_AFTER and not m.get("alerted"):
                m["alerted"] = now().isoformat()
                alert(f"{key}: nothing updated {DROPPED_AFTER} after the merge {counts} -- ask Digital Platform to re-trigger")
            if now() - at < MIN_GAP:
                waiting = key
        state["merges"] = merges
        save_lane("merges", state)
        # 2. Next merge when nothing is waiting.
        if waiting is None:
            did = False
            for row in queue():
                if any(k.startswith(f"{row['id']}#") and merges[k].get("final") for k in merges) or \
                        row["id"] in state.get("done", []):
                    continue
                if not gate_open(row):
                    log(f"{row['id']}: gate {row['gate']} not DONE; held")
                    continue
                try:
                    nxt = next_merge(row, merges)
                except RuntimeError as e:
                    state["stopped"] = f"{row['id']}: {e}"
                    alert(state["stopped"])
                    save_lane("merges", state)
                    return
                if nxt is None:
                    state.setdefault("done", []).append(row["id"])
                    log(f"{row['id']}: wip already has everything; done")
                    save_lane("merges", state)
                    continue
                head, title, body, key = nxt
                try:
                    sha = open_and_merge(row["repo"], head, title, body)
                except RuntimeError as e:
                    state["stopped"] = f"{key}: {e}"
                    alert(state["stopped"])
                    save_lane("merges", state)
                    return
                merges[key] = {"repo": row["repo"], "base": row["base"], "sha": sha, "at": now().isoformat(),
                               "final": key.endswith("#final")}
                if key.endswith("#final"):
                    # The final PR of a stepwise repo touches nothing; a plain PR builds.
                    if row["kind"] == "stepwise":
                        merges[key]["sha"] = "nochange" if not DRY else "DRY"
                    state.setdefault("done", []).append(row["id"])
                state["merges"] = merges
                save_lane("merges", state)
                did = True
                break
            if not did:
                log("queue finished (or held by gates)")
                if all(r["id"] in state.get("done", []) for r in queue()):
                    return
        if once or DRY:
            return
        time.sleep(TICK)


# -- checks ----------------------------------------------------------------------

def live_enough(ids: list[str]) -> bool:
    merges = load_state().get("merges", {})
    done, recs = merges.get("done", []), merges.get("merges", {})
    for rid in ids:
        if rid not in done:
            return False
        for key, m in recs.items():
            if not key.startswith(f"{rid}#") or m["sha"] in ("nochange", "DRY"):
                continue
            # Checks start once the merge is live, or LIVE_ENOUGH after the merge itself (user, 22 Nov:
            # on schedule, not waiting for staging).
            if not m.get("live") and now() - datetime.fromisoformat(m["at"]) < LIVE_ENOUGH:
                return False
    return True


def lane_checks(site: str) -> None:
    plan = WEEKEND / f"checks-{site}.txt"
    lines = [l.split("|") for l in plan.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    log(f"checks-{site} lane start: {len(lines)} batch(es){' DRY RUN' if DRY else ''}")
    for parts in lines:
        batch = parts[0].strip()
        needs = parts[1].split() if len(parts) > 1 else []
        summary = ROOT / (batch.rsplit(".", 1)[0] + ".summary")
        if summary.exists() and "DONE" in summary.read_text(encoding="utf-8", errors="replace"):
            log(f"{batch}: already DONE")
            continue
        while not live_enough(needs):
            if DRY:
                log(f"DRY {batch}: would wait for {needs}")
                break
            if load_state().get("merges", {}).get("stopped"):
                log(f"{batch}: merges lane stopped; waiting for it to resume")
            time.sleep(TICK)
        if DRY:
            log(f"DRY would run: bash scratch/overnight.sh {batch}")
            continue
        save_lane(f"checks-{site}", {"running": batch, "since": now().isoformat()})
        log(f"{batch}: start")
        bash = shutil.which("bash") or "bash"
        subprocess.run([bash, "scratch/overnight.sh", batch], cwd=ROOT)
        log(f"{batch}: finished")
        save_lane(f"checks-{site}", {"last": batch, "at": now().isoformat()})
    log(f"checks-{site} lane finished")


def status() -> None:
    state = load_state()
    print(json.dumps(state, indent=1, default=str)[:6000])
    if ALERT.exists():
        print("\nALERTS:\n" + ALERT.read_text(encoding="utf-8"))


def main() -> None:
    global LANE, DRY
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lane", choices=["merges", "checks-tibco", "checks-ibi"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--once", action="store_true", help="merges: one tick, then exit")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    WEEKEND.mkdir(parents=True, exist_ok=True)
    if args.status or not args.lane:
        status()
        return
    LANE, DRY = args.lane, args.dry_run
    held = None if DRY else lock(LANE)
    try:
        if LANE == "merges":
            lane_merges(args.once)
        else:
            lane_checks(LANE.split("-", 1)[1])
    except Exception as e:  # noqa: BLE001 -- anything unexpected stops the lane loudly
        alert(f"crashed: {e!r}")
        raise
    finally:
        if held:
            shutil.rmtree(held, ignore_errors=True)


if __name__ == "__main__":
    main()
