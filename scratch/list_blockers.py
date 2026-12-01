"""List the content findings (DOCOPS-336/370, severity error) holding repos off the production list."""
import csv, sqlite3, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scratch"))
from docushift.verify import triage
from docushift.verify.issues import page_of
import production_readiness as pr
fams = set(sys.argv[1:]) or {"flogo", "foresight", "general"}
entries = triage.load(ROOT / "config/verify-triage.yaml")
db = sqlite3.connect(ROOT / "cache/state.db"); db.row_factory = sqlite3.Row
repairs = {(r["slug"], r["version"], r["repair"]): r["state"] for r in db.execute("SELECT * FROM repair_status")}
latest = {(r["slug"], r["version"]): r for r in db.execute(
    "SELECT v.* FROM verify_result v JOIN (SELECT slug, version, MAX(at) AS at FROM verify_result "
    "GROUP BY slug, version) m ON v.slug=m.slug AND v.version=m.version AND v.at=m.at")}
for r in csv.DictReader(open(ROOT / "reports/verify/INDEX.csv", encoding="utf-8-sig")):
    if r["family"] not in fams: continue
    res = latest.get((r["slug"], r["version"]))
    if not res: continue
    for f in db.execute("SELECT * FROM findings WHERE run_id=? AND slug=? AND version=? AND stage='verify'",
                        (res["run_id"], r["slug"], r["version"])):
        sev = (f["severity"] or "").lower()
        if sev == "note": continue
        page = page_of(f["path"] or "", res["target"] or "")
        e, _ = triage.decide(entries, repairs, f["code"], r["slug"], r["version"], page)
        s = pr.side(e, sev)
        if s.startswith("content"):
            print("\t".join([s, r["family"], r["slug"], r["version"], res["at"][:10], f["code"], e.ticket if e else "-",
                             page, (f["message"] or "")[:220].replace("\n", " ")]))
