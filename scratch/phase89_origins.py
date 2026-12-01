"""Phase 89 step 1: rebuild a version's `301.yml` rows without re-running reframe.

Uses the same `origins.build` reframe calls, fed from what reframe already wrote:
the page moves from the version's `redirects.yml`, the output map from `state.db`
(opened read-only) and the cached docsite page list. Writes only under the output
folder given; prints the row counts and findings. Nothing in the workspace,
`state.db` or a repo is changed.

    python scratch/phase89_origins.py C:/tmp/r89/maps ibi-webfocus-dsml-services:9.3.8 ...
"""
import csv
import sqlite3
import sys
from pathlib import Path

import yaml

from docushift import origins
from docushift.config import ConfigManager

out_root = Path(sys.argv[1])
config = ConfigManager(root_dir=Path.cwd())
db = sqlite3.connect(f"file:{config.primary_state_db_path.as_posix()}?mode=ro", uri=True)
catalog = {(r["slug"], r["version"]): r
           for r in csv.DictReader(open("config/versions.csv", encoding="utf-8-sig"))}

for item in sys.argv[2:]:
    slug, number = item.split(":")
    row = catalog[(slug, number)]
    trees = list(Path("reframed").glob(f"*/{slug}/{number}"))
    moved = {}
    if trees and (trees[0] / "redirects.yml").is_file():
        doc = yaml.safe_load((trees[0] / "redirects.yml").read_text(encoding="utf-8"))
        moved = {r["from"]: r["to"] for r in doc.get("redirects", [])}
    output_map = {s: o for s, o in db.execute(
        "SELECT source, output FROM output_map WHERE slug = ? AND version = ?", (slug, number))}
    pages, missing = origins.listing(config.cache_dir, slug, number)
    pages = origins.for_locale(pages, config.locale, config.is_primary_locale())
    built = origins.build(config.load_origin_urls(), slug, row["zip_url"], output_map, moved,
                          pages, missing, version=number)
    rows = built.rows or []
    print(f"{slug} {number}: tree {trees[0] if trees else '-'}, moves {len(moved)}, "
          f"output map {len(output_map)}, sitemap pages {len(pages)}, rows {len(rows)}")
    for code, message, count in built.findings:
        print(f"   {code} ({count}): {message[:300]}")
    if built.rows is not None:
        target = out_root / f"{slug}-{number}" / origins.ORIGINS
        target.parent.mkdir(parents=True, exist_ok=True)
        origins.write(target, built.rows)
