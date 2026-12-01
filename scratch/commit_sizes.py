"""Text size (md/yml) each commit on content-fix adds to wip, in order (read-only).
    python scratch/commit_sizes.py <repo>
"""
import subprocess, sys
repo = sys.argv[1]
g = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True).stdout.decode("utf-8", "replace")
commits = g("rev-list", "--reverse", "--first-parent", "origin/wip..origin/content-fix").split()
for c in commits:
    names = [x for x in g("diff-tree", "-r", "--no-commit-id", "--name-only", "--no-renames", "-z", f"{c}^", c).split("\0") if x]
    sizes = {}
    for e in g("ls-tree", "-r", "-l", "-z", c).split("\0"):
        if e and "\t" in e:
            meta, path = e.split("\t", 1)
            f = meta.split()
            sizes[path] = int(f[3]) if f[3] != "-" else 0
    text = sum(sizes.get(n, 0) for n in names if n.endswith((".md", ".yml", ".yaml")))
    allb = sum(sizes.get(n, 0) for n in names)
    subj = g("log", "-1", "--format=%s", c).strip()
    print(f"{c[:8]} {len(names):6} files {text/1048576:6.1f} MB text {allb/1048576:7.1f} MB all  {subj[:70]}")
