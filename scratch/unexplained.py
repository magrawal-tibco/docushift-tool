"""Unexplained (error/warning) verify findings for one version: code counts and examples.
    python scratch/unexplained.py <slug> <version>     (LOCALE=ja-jp: that language's cache/state-<locale>.db)"""
import collections, glob, sys
sys.stdout.reconfigure(encoding="utf-8")
from docushift.state import StateStore
from docushift.verify import issues, triage
_loc = __import__("os").environ.get("LOCALE")
db = __import__("pathlib").Path(f"cache/state-{_loc}.db" if _loc else "cache/state.db")
st = StateStore(db)
entries = triage.load(__import__("pathlib").Path("config/verify-triage.yaml"))
rs = {k: r["state"] for k, r in st.repair_rows().items()}
slug, ver = sys.argv[1], sys.argv[2]
row = st.verify_latest()[(slug, ver)]
c = collections.Counter(); ex = {}
for f, d in issues.judged(st.verify_findings(slug, ver, row["run_id"]), entries, rs, row.get("target", "")):
    if f["severity"] == "note" or d is not None:
        continue
    c[(f["severity"], f["code"])] += 1
    ex.setdefault((f["severity"], f["code"]), []).append(f["path"] + " :: " + (f.get("message") or "")[:150])
for k, n in c.most_common():
    print(n, *k)
    for e in ex[k][:int(__import__("os").environ.get("N", "3"))]:
        print("     ", e)
