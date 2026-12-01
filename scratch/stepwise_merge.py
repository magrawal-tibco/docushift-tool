"""Move an oversized `content-fix` to `wip` in FOCUS-sized steps (Phase 92).

Digital Platform's staging queue takes a change set of up to about 15 MB per push.
This splits what `content-fix` would bring to `wip` into steps by product and
version, each a commit on `origin/wip` built with git's index alone (no checkout:
letter case and deletions stay exact), pushed as `stepwise/<repo>-<n>` and merged to
`wip` by PR. The target is the merge of `origin/wip` and `origin/content-fix`, so
Digital Platform's own `wip` commits are kept. After the last step, the ordinary PR
`content-fix` -> `wip` must show 0 changed files.

    python scratch/stepwise_merge.py <repo> --plan            # steps only (read-only)
    python scratch/stepwise_merge.py <repo> --build-next      # commit + push the next step's branch
    python scratch/stepwise_merge.py <repo> --check           # what is left between wip and the target
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = (".md", ".yml", ".yaml")


def git(repo: str, *args: str, env: dict | None = None, input: bytes | None = None) -> str:
    done = subprocess.run(["git", "-C", repo, *args], capture_output=True, env=env, input=input)
    if done.returncode:
        raise SystemExit(f"git {' '.join(args)} failed: {done.stderr.decode('utf-8', 'replace')}")
    return done.stdout.decode("utf-8", "replace")


def publish_names() -> dict[str, str]:
    names = {}
    for line in open(ROOT / "config/publish-names.yaml", encoding="utf-8"):
        m = re.match(r"\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m:
            names[m.group(1)] = m.group(2)
    return names


def base_file(repo: str) -> Path:
    return ROOT / "cache/weekend" / f"stepwise-{Path(repo).name}.json"


def base_of(repo: str) -> str:
    """`wip` as it was before the first step (22 Nov): steps are plain commits on wip, so after
    one a merge of the *current* wip with content-fix sees both sides change renamed files and
    conflicts (BW plug-ins, Phase 80 renames). The target is always computed from this base."""
    f = base_file(repo)
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["base"]
    return git(repo, "rev-parse", "origin/wip").strip()


def remember_base(repo: str) -> None:
    f = base_file(repo)
    if not f.exists():
        f.write_text(json.dumps({"base": git(repo, "rev-parse", "origin/wip").strip()}), encoding="utf-8")


def target_tree(repo: str) -> str:
    """The tree `wip` should end with: the pre-step wip and content-fix merged (stops on a conflict)."""
    out = subprocess.run(["git", "-C", repo, "merge-tree", "--write-tree", base_of(repo), "origin/content-fix"],
                         capture_output=True)
    if out.returncode:
        raise SystemExit("merge of the pre-step wip and origin/content-fix conflicts; stop and report")
    return out.stdout.decode().split()[0]


def build_final(repo: str, name: str) -> None:
    """After the last step: a merge commit of wip and content-fix whose tree is wip's own, so the
    PR brings content-fix's history and changes no file (GitHub's own merge would conflict)."""
    tree = target_tree(repo)
    wip_tree = git(repo, "rev-parse", "origin/wip^{tree}").strip()
    if tree != wip_tree:
        raise SystemExit("wip does not hold the whole target yet; run the remaining steps first")
    message = ("Merge content-fix into wip (steps complete)\n\nPhase 92: every step is on wip; this merge "
               "records content-fix's history and changes no file.\n\nCo-Authored-By: Claude Opus 5.5 "
               "<noreply@anthropic.com>")
    commit = git(repo, "commit-tree", wip_tree, "-p", "origin/wip", "-p", "origin/content-fix", "-m",
                 message).strip()
    git(repo, "push", "-q", "origin", f"{commit}:refs/heads/{name}")
    print(f"pushed {name} = {commit[:8]}: merge of wip and content-fix, no file changes")


def tree_entries(repo: str, tree: str) -> dict[str, tuple[str, str, int]]:
    """path -> (mode, blob, size)."""
    entries = {}
    for e in git(repo, "ls-tree", "-r", "-l", "-z", tree).split("\0"):
        if e and "\t" in e:
            meta, path = e.split("\t", 1)
            mode, _kind, blob, size = meta.split()
            entries[path] = (mode, blob, int(size) if size != "-" else 0)
    return entries


def units(repo: str) -> tuple[str, OrderedDict]:
    """(target tree, {(product, version): [paths]}) for every path wip lacks; version "" = product level."""
    tree = target_tree(repo)
    changed = [p for p in git(repo, "diff", "--name-only", "--no-renames", "-z", "origin/wip", tree).split("\0") if p]
    names = publish_names()
    folded = {old: new for old, new in names.items()}
    grouped: dict[tuple[str, str], list[str]] = {}
    for path in changed:
        parts = path.split("/")
        product = folded.get(parts[1], parts[1]) if len(parts) > 1 else ""
        version = parts[3] if len(parts) >= 5 else ""
        grouped.setdefault((product, version), []).append(path)
    return tree, OrderedDict(sorted(grouped.items()))


def plan(repo: str, max_mb: float) -> tuple[str, list[list[tuple[str, str]]], dict]:
    tree, groups = units(repo)
    sizes = tree_entries(repo, tree)
    text = {k: sum(sizes.get(p, ("", "", 0))[2] for p in v if p.endswith(TEXT)) for k, v in groups.items()}
    # Product-level paths ride with the product's last version unit.
    by_product: dict[str, list[tuple[str, str]]] = {}
    for key in groups:
        by_product.setdefault(key[0], []).append(key)
    ordered: list[list[tuple[str, str]]] = []
    for product, keys in by_product.items():
        versions = [k for k in keys if k[1]]
        level = [k for k in keys if not k[1]]
        blocks = [[k] for k in versions] or [[]]
        blocks[-1].extend(level)
        ordered.extend(blocks)
    steps: list[list[tuple[str, str]]] = []
    size = 0.0
    limit = max_mb * 1048576
    for block in ordered:
        mb = sum(text[k] for k in block)
        if steps and size + mb <= limit:
            steps[-1].extend(block)
            size += mb
        else:
            steps.append(list(block))
            size = mb
    return tree, steps, {"groups": groups, "text": text}


def describe(step, info) -> tuple[str, int, float, int]:
    versions = sorted({f"{p} {v}" for p, v in step if v})
    files = sum(len(info["groups"][k]) for k in step)
    mb = sum(info["text"][k] for k in step) / 1048576
    return ", ".join(versions[:6]) + (f" (+{len(versions) - 6})" if len(versions) > 6 else ""), files, mb, len(versions)


def build_next(repo: str, max_mb: float, name: str) -> None:
    """Commit the first step on origin/wip with a private index and push it as a branch."""
    tree, steps, info = plan(repo, max_mb)
    if not steps:
        print("nothing left: wip already has everything content-fix brings")
        return
    remember_base(repo)
    step = steps[0]
    paths = [p for k in step for p in info["groups"][k]]
    target = tree_entries(repo, tree)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp) / "index"))
        git(repo, "read-tree", "origin/wip", env=env)
        lines = []
        for p in paths:
            if p in target:
                mode, blob, _ = target[p]
                lines.append(f"{mode} {blob}\t{p}")
            else:
                lines.append(f"0 {'0' * 40}\t{p}")
        git(repo, "update-index", "-z", "--index-info", env=env,
            input=("\0".join(lines) + "\0").encode("utf-8"))
        new_tree = git(repo, "write-tree", env=env).strip()
    label, files, mb, nver = describe(step, info)
    left = len(steps) - 1
    message = (f"Step from content-fix: {label}\n\n"
               f"Phase 92: content-fix reaches wip in FOCUS-sized steps ({files} files, {mb:.1f} MB text, "
               f"{nver} versions; {left} step(s) left).\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    commit = git(repo, "commit-tree", new_tree, "-p", "origin/wip", "-m", message).strip()
    git(repo, "push", "-q", "origin", f"{commit}:refs/heads/{name}")
    print(f"pushed {name} = {commit[:8]}: {files} files, {mb:.1f} MB text, {nver} versions; {left} step(s) left")
    print(f"versions: {label}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--max-mb", type=float, default=12.0)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--build-next", metavar="BRANCH")
    ap.add_argument("--final", metavar="BRANCH", help="after the last step: the no-change merge commit")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    git(args.repo, "fetch", "-q", "origin")
    if args.final:
        build_final(args.repo, args.final)
        return
    if args.build_next:
        build_next(args.repo, args.max_mb, args.build_next)
        return
    tree, steps, info = plan(args.repo, args.max_mb)
    if args.check:
        print(f"{sum(len(v) for v in info['groups'].values())} path(s) still differ between origin/wip and the target")
        return
    total_v = 0
    for i, step in enumerate(steps, 1):
        label, files, mb, nver = describe(step, info)
        total_v += nver
        print(f"step {i:2}: {files:6} files {mb:6.1f} MB text {nver:3} versions  {label}")
    print(f"{len(steps)} step(s), {total_v} version builds")


if __name__ == "__main__":
    main()
