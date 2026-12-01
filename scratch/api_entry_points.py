"""API reference entry points for migrated versions: old docs.tibco.com address -> new site address.

For Digital Platform's generic API-reference redirect (DOCOPS-388). Read-only: reads
versions.csv, state.db, the extracted trees and the published -resources repos, then
probes the old site (1 request a second) to confirm which old address is live.

  .venv/Scripts/python.exe scratch/api_entry_points.py [--no-probe]
Writes reports/api-reference-entry-points-<date>.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

from docushift.apiref import recorded_roots
from docushift.config import ConfigManager
from docushift.extractor import content_root
from docushift.origins import folder_path
from docushift.sync import apirefs
from docushift.utils.slug import version_segment

ROOT = Path(__file__).resolve().parents[1]
AEM = Path("C:/github/tibco-docs-aem")
NEW_BASE = "https://docs.tibco.com"
MIGRATED = {"synced", "out-of-date", "sync-failed"}
ENTRY_NAMES = ("index.html", "index.htm", "overview-summary.html", "annotated.html",
               "main.html", "default.htm", "default.html")


def entry_file(folder: Path) -> str:
    if not folder.is_dir():
        return ""
    names = {p.name.lower(): p.name for p in folder.iterdir() if p.is_file()}
    for name in ENTRY_NAMES:
        if name in names:
            return names[name]
    htmls = sorted(n for k, n in names.items() if k.endswith((".html", ".htm")))
    if len(htmls) == 1:
        return htmls[0]
    # godoc: the product package's page, e.g. pkg/tibco.com/tibdg/index.html
    pkgs = sorted((folder / "pkg" / "tibco.com").glob("*/index.html"))
    return pkgs[0].relative_to(folder).as_posix() if len(pkgs) == 1 else ""


def probe(url: str) -> int:
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "docs-migration-check"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            final = resp.geturl()
            return resp.status if final.rstrip("/") == url.rstrip("/") or "/pub/" in final else 302
    except urllib.error.HTTPError as exc:
        return exc.code
    except Exception:
        return 0
    finally:
        time.sleep(1)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-probe", action="store_true")
    args = parser.parse_args()

    cfg = ConfigManager(root_dir=ROOT)
    state = cfg.state_store()
    rows = list(csv.DictReader(open(cfg.versions_path, encoding="utf-8-sig")))
    out = []
    for r in rows:
        if r["_sync_status"] not in MIGRATED or r["_has_api_ref"] != "true":
            continue
        slug, version, bu, family = r["slug"], r["version"], r["_bu"], r["_family"]
        meta = state.get_version_metadata(slug, version)
        tree = cfg.extract_path(bu, family, slug, version)
        content = content_root.of(tree, meta.get(content_root.METADATA_KEY))
        roots = recorded_roots(meta, "api_roots", tree)
        folder = folder_path(r["zip_url"])
        publish = cfg.publish_name(slug)
        segment = version_segment(version)
        res_tree = cfg.resources_tree_name(bu, family)
        for api in apirefs.select(content, roots):
            published = AEM / res_tree / "en-us" / publish / apirefs.API_REFERENCES / segment / api.name
            entry = entry_file(published) or entry_file(api.source)
            rel = api.relative.as_posix()
            try:
                rel_tree = PurePosixPath(api.source.relative_to(tree).as_posix()).as_posix()
            except ValueError:
                rel_tree = rel
            new_folder = apirefs.published_url(NEW_BASE, res_tree, "en-us", publish, segment, api.name)
            base = f"https://docs.tibco.com/pub/{folder}/"
            candidates = list(dict.fromkeys([
                f"{base}doc/{rel}/", f"{base}{rel}/", f"{base}doc/{rel_tree}/", f"{base}{rel_tree}/",
            ]))
            old_folder, status = candidates[0], ""
            if not args.no_probe and entry:
                for cand in candidates:
                    code = probe(cand + entry)
                    if code == 200:
                        old_folder, status = cand, "live"
                        break
                else:
                    status = "not found on old site"
            out.append({
                "status": r["_sync_status"],
                "product": slug,
                "published_as": publish,
                "version": version,
                "api_name": api.name,
                "old_folder": old_folder,
                "old_entry_point": old_folder + entry if entry else "",
                "new_folder": new_folder + "/",
                "new_entry_point": f"{new_folder}/{entry}" if entry else "",
                "entry_file": entry,
                "published_in_repo": "yes" if published.is_dir() else "no",
                "old_check": status,
            })
            print(f"{slug} {version} {api.name}: {status or '-'}", file=sys.stderr)

    path = ROOT / "reports" / f"api-reference-entry-points-{dt.date.today():%Y-%m-%d}.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(out[0]))
        writer.writeheader()
        writer.writerows(out)
    print(f"{len(out)} rows -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
