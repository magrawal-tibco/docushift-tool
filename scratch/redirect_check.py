"""Phase 88: old addresses and help buttons tried on staging, by scenario (DOCOPS-322, DOCOPS-273).

Four steps, each reading the previous step's file under reports/redirects/:

  build    samples-<date>.csv   what to try: the UAT sheet's redirect tab, scenarios S1-S15,
                                negatives N1-N7, help buttons (CSH); --full adds the
                                per-version sample (landing, 3 topics, 1 asset per version)
  server   server-<date>.csv    each address without its #part, redirects followed hop by hop
  browser  browser-<date>.csv   addresses with a #part (topic links, help buttons) in a
                                headless Chrome (Edge if Chrome is blocked), after the page script
  report   redirect-check-<date>.csv/.html, summary-<date>.md, uat-rows-<date>.csv

Read-only against staging: 1 request a second, a refusal (429/503) waits it out.

  .venv/Scripts/python.exe scratch/redirect_check.py build [--full]
  .venv/Scripts/python.exe scratch/redirect_check.py server
  .venv/Scripts/python.exe scratch/redirect_check.py browser
  .venv/Scripts/python.exe scratch/redirect_check.py report
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import html
import random
import re
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from docushift import origins  # noqa: E402

OUT = ROOT / "reports/redirects"
REPOS = [Path("C:/github/tibco-docs-aem"), Path("C:/github/ibi-docs-aem")]
HOSTS = {"tibco": "https://stg-docs.tibco.com", "ibi": "https://stg-docs.ibi.com"}
OLD_HOST = "https://docs.tibco.com"
UAT_XLSX = ROOT / "cache/TIbco_IBI_Spotfire UAT Sheet.xlsx"
GO_CSV = ROOT / "reports/redirects/go-urls-2026-10-26.csv"
SEED = 20261120
MAX_HOPS = 8
RATE = 1.0  # seconds between requests
ASSET = re.compile(r"\.(pdf|txt|zip|xlsx?|docx?)$", re.I)
LANDING = re.compile(r"/doc/(?:[^/]+/)?html/(?:[a-z]{2}-[a-z]{2}/)?(default\.htm|index\.html?)$", re.I)
# older BW plug-ins and BusinessConnect: /pub/<p>/<v>/doc/<sub>/html/... (<sub> is usually <p>)
SUBFOLDER = re.compile(r"^https://docs\.tibco\.com/(?:pub|emp)/[^/]+/[^/]+/doc/([^/]+)/html/", re.I)

FIELDS = ["id", "scenario", "case", "bu", "slug", "folder", "version", "engine", "old_url",
          "try_url", "expect_kind", "expected", "map_target", "version_home", "product_page", "note"]


def today() -> str:
    return dt.date.today().isoformat()


def _run(samples: Path) -> str:
    """The run name from the samples file (`samples-<run>.csv`), so server/browser/report agree."""
    return samples.stem.split("samples-", 1)[1] if "samples-" in samples.stem else today()


# -- what is published -----------------------------------------------------------------


class Version:
    def __init__(self, bu, repo, locale, folder, doc_class, seg, path):
        self.bu, self.repo, self.locale, self.folder, self.doc_class, self.seg, self.path = (
            bu, repo, locale, folder, doc_class, seg, path)
        self.slug = folder
        self.version = ""
        self.engine = ""
        self.on_staging = False
        self.rows: dict[str, str] = {}
        self.csh: dict[str, str] = {}

    @property
    def host(self) -> str:
        return HOSTS[self.bu]

    def served(self, rooted: str) -> str:
        """A repo-rooted `301.yml`/`csh.yml` value as the staging URL it is served at."""
        if rooted.startswith("/content/"):
            return self.host + rooted
        path, _, frag = rooted.partition("#")
        parts = path.lstrip("/").split("/", 1)
        loc = parts[0].split("-")
        path = f"/{loc[1]}/{loc[0]}/{parts[1]}" if len(loc) == 2 and len(parts) == 2 else path
        if path.lower().endswith(".md"):
            path = path[:-3] + ".html"
        return self.host + path + (f"#{frag}" if frag else "")

    def home(self) -> str:
        loc = self.locale.split("-")
        return f"{self.host}/{loc[1]}/{loc[0]}/{self.folder}/{self.doc_class}/{self.seg}.html"

    def homes(self) -> str:
        """The version's home page, as either form staging uses: `<seg>.html`, or the first menu page."""
        first = ""
        toc = self.path / "toc.yml"
        if toc.exists():
            m = re.search(r'^\s*-?\s*url:\s*"?([^"\n#]+)', toc.read_text(encoding="utf-8", errors="replace"), re.M)
            if m:
                loc = self.locale.split("-")
                first = f"{self.host}/{loc[1]}/{loc[0]}/{self.folder}/{self.doc_class}/{self.seg}/{m.group(1).strip()}"
                first = first[:-3] + ".html" if first.endswith(".md") else first
        return " | ".join(x for x in (self.home(), first) if x)

    def product(self) -> str:
        loc = self.locale.split("-")
        return f"{self.host}/{loc[1]}/{loc[0]}/{self.folder}.html"

    def csh_url(self, ident: str, content: bool) -> str:
        loc = self.locale.split("-")
        pre = f"/content/{self.bu}" if content else f"/{self.bu}"
        return f"{self.host}{pre}/{loc[1]}/{loc[0]}/{self.folder}/{self.doc_class}/{self.seg}/csh#cshid={ident}"

    def old_base(self) -> str:
        """`https://docs.tibco.com/pub/<p>/<v>/` read off the map's own rows."""
        for old in self.rows:
            m = re.match(r"(https://docs\.tibco\.com/(?:pub|emp)/[^/]+/[^/]+/)", old)
            if m:
                return m.group(1)
        return ""

    def landing_key(self) -> str:
        keys = [k for k in self.rows if LANDING.search(k.split("?")[0])]
        if keys:
            return min(keys, key=len)
        base = self.old_base()
        if not base:
            return ""
        sub = self.subfolder()
        html = f"doc/{sub}/html/" if sub else "doc/html/"
        name = landing_files().get((self.slug, self.version))  # what the downloaded bundle ships
        return base + html + (name or ("Default.htm" if self.engine == "flare" or sub else "index.html"))

    def subfolder(self) -> str:
        """The `<sub>` of `doc/<sub>/html/` when the map's rows use that form, else ''."""
        subs = collections.Counter(m.group(1) for k in self.rows if (m := SUBFOLDER.match(k))
                                   and m.group(1).lower() not in ("html", "pdf", "api"))
        return subs.most_common(1)[0][0] if subs else ""


_LANDING_FILES: dict[tuple[str, str], str] | None = None


def landing_files() -> dict[tuple[str, str], str]:
    """(catalog slug, version) -> Default.htm / index.htm / index.html, from the newest landing-files-*.csv
    (the landing file found at the top of each downloaded bundle)."""
    global _LANDING_FILES
    if _LANDING_FILES is None:
        _LANDING_FILES = {}
        found = sorted(OUT.glob("landing-files-*.csv"))
        if found:
            for r in csv.DictReader(found[-1].open(encoding="utf-8-sig")):
                if r["landing_file"]:
                    _LANDING_FILES[(r["slug"], r["version"])] = r["landing_file"]
    return _LANDING_FILES


def _flat_yaml(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r'\s*"((?:[^"\\]|\\.)*)"\s*:\s*"((?:[^"\\]|\\.)*)"\s*$', line)
        if m:
            out[m.group(1).replace('\\"', '"')] = m.group(2).replace('\\"', '"')
    return out


def publish_names() -> dict[str, str]:
    """folder -> catalog slug, for the products published under a shorter folder (Phase 80)."""
    out = {}
    for line in (ROOT / "config/publish-names.yaml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m:
            out[m.group(2)] = m.group(1)
    return out


def published_versions() -> list[Version]:
    names = publish_names()
    catalog = {}
    for row in csv.DictReader((ROOT / "config/versions.csv").open(encoding="utf-8-sig")):
        catalog[(row["slug"], row["version"].replace(".", "-"))] = row
    found = []
    for base in REPOS:
        bu = "ibi" if "ibi" in base.name else "tibco"
        for f in base.glob("*/*/*/*/*/301.yml"):
            seg_dir = f.parent
            doc_class, folder, locale, repo = (seg_dir.parent.name, seg_dir.parent.parent.name,
                                               seg_dir.parent.parent.parent.name, seg_dir.parents[3].name)
            if "spotfire" in repo or not re.fullmatch(r"[a-z]{2}-[a-z]{2}", locale):
                continue  # Spotfire is not on staging
            v = Version(bu, repo, locale, folder, doc_class, seg_dir.name, seg_dir)
            v.slug = names.get(folder, folder)
            row = catalog.get((v.slug, v.seg))
            if row:
                v.version, v.engine = row["version"], row["engine"]
                v.on_staging = row["_verify_status"] in {"clean", "issues", "logged", "explained", "stale", "lost"}
            v.rows = _flat_yaml(f)
            if (seg_dir / "csh.yml").exists():
                v.csh = _flat_yaml(seg_dir / "csh.yml")
            found.append(v)
    return found


# -- the UAT sheet's redirect tab ---------------------------------------------------------


def uat_rows() -> list[list[str]]:
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(UAT_XLSX)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", ns):
        if "redirect" not in s.get("name").lower():
            continue
        target = rels[s.get("{%s}id" % ns["r"])].lstrip("/")
        target = target if target.startswith("xl/") else "xl/" + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter("{%s}row" % ns["m"]):
            cells = {}
            for c in row.findall("m:c", ns):
                v, inline = c.find("m:v", ns), c.find("m:is", ns)
                x = v.text if v is not None else (
                    "".join(i.text or "" for i in inline.iter("{%s}t" % ns["m"])) if inline is not None else "")
                if c.get("t") == "s":
                    x = shared[int(x)]
                cells[re.sub(r"\d", "", c.get("r"))] = x or ""
            rows.append([cells.get(col, "") for col in "ABCDE"])
        return rows[1:]
    return []


# -- build -------------------------------------------------------------------------------


class Builder:
    def __init__(self, versions: list[Version]):
        self.versions = versions
        self.rng = random.Random(SEED)
        self.samples: list[dict] = []
        self.by_old: dict[str, tuple[Version, str]] = {}
        self.by_base: dict[str, Version] = {}
        self.products_on_staging: dict[str, Version] = {}
        for v in versions:
            for old, new in v.rows.items():
                self.by_old.setdefault(_norm_old(old), (v, new))
            if v.old_base():
                self.by_base.setdefault(v.old_base().lower(), v)
            if v.on_staging:
                self.products_on_staging.setdefault(v.folder, v)
        self.served = [v for v in versions if v.on_staging]

    def add(self, scenario, case, old_url, v: Version | None, expect_kind, expected="", note="", try_url=""):
        map_target = ""
        if v is not None and old_url:
            hit = self.by_old.get(_norm_old(old_url.split("#")[0]))
            if hit and hit[0] is v:
                map_target = v.served(hit[1])
        if not try_url:
            host = v.host if v is not None else HOSTS["tibco"]
            try_url = re.sub(r"^https?://docs\.tibco\.com", host, old_url)
        self.samples.append({
            "id": f"{len(self.samples) + 1:05d}", "scenario": scenario, "case": case,
            "bu": v.bu if v else "", "slug": v.slug if v else "", "folder": v.folder if v else "",
            "version": v.version if v else "", "engine": v.engine if v else "", "old_url": old_url,
            "try_url": try_url, "expect_kind": expect_kind, "expected": expected,
            "map_target": map_target, "version_home": v.homes() if v else "",
            "product_page": v.product() if v else "", "note": note})

    def pick(self, items, n):
        items = list(items)
        return self.rng.sample(items, min(n, len(items)))

    def mapped(self, old: str, v: Version, scenario: str, case: str, note: str = ""):
        hit = self.by_old.get(_norm_old(old.split("#")[0]))
        if hit:
            self.add(scenario, case, old, v, "url", hit[0].served(hit[1]), note)
        else:
            self.add(scenario, case, old, v, "version_home", v.home(), note or "no map row")

    def resolve(self, old: str) -> tuple[Version | None, str, str]:
        """What an old address should do: (version, expect_kind, expected)."""
        bare, _, frag = old.partition("#")
        topic = frag.split("?")[0]
        if re.search(r"\.html?$", topic, re.I) and "=" not in topic:
            hit = self.by_old.get(_norm_old(bare.rsplit("/", 1)[0] + "/" + unquote(topic)))
            if hit:
                return hit[0], "url", hit[0].served(hit[1])
        hit = self.by_old.get(_norm_old(bare))
        if hit:
            return hit[0], "url", hit[0].served(hit[1])
        m = re.match(r"https?://docs\.tibco\.com/(?:pub|emp|dyno)/([^/]+)/([^/]+)/", bare, re.I)
        if m:
            base = f"{OLD_HOST}/pub/{m.group(1)}/{m.group(2)}/".lower()
            v = self.by_base.get(base) or self.by_base.get(base.replace("/pub/", "/emp/"))
            if v:
                return v, "version_home", v.home()
            prod = next((x for x in self.versions if x.old_base().lower().startswith(
                f"{OLD_HOST}/pub/{m.group(1)}/".lower())), None)
            if prod:
                return prod, "product_page", prod.product()
        return None, "any_page", ""

    def sheet(self):
        for i, (a, b, c, d, e) in enumerate(uat_rows(), start=2):
            if not a.startswith("http"):
                continue
            v, kind, expected = self.resolve(a)
            if "/products/" in a:
                kind, expected = "product_page", ""
            if b.startswith("http") and kind == "any_page":
                kind, expected = "url", b.replace("://docs.tibco.com", "://stg-docs.tibco.com")
            browser = "#" in a
            try_url = re.sub(r"^https?://docs\.tibco\.com", (v.host if v else HOSTS["tibco"]), a)
            self.add("SHEET", f"sheet row {i}" + (" (browser)" if browser else ""), a, v, kind, expected,
                     f"sheet: {d or 'untested'}; {b[:160]}", try_url=try_url)

    def scenarios(self):
        served = self.served
        topics = [(v, k) for v in served for k in v.rows if not ASSET.search(k.split("?")[0])
                  and not LANDING.search(k) and "/doc/html/" in k and "#" not in k]
        assets = [(v, k) for v in served for k in v.rows if ASSET.search(k.split("?")[0])]
        # S1 landing pages
        for v in self.pick([v for v in served if v.landing_key()], 5):
            self.mapped(v.landing_key(), v, "S1", "version landing page")
        # S2 plain topic paths
        for v, k in self.pick(topics, 5):
            self.mapped(k, v, "S2", "topic, plain path")
        # S3 topic inside a # link (Flare): Default.htm#<topic>?TocPath=...
        flare = [(v, k) for v, k in topics if v.engine == "flare" and v.landing_key().lower().endswith("default.htm")]
        for v, k in self.pick(flare, 5):
            land = v.landing_key()
            rel = k[len(land.rsplit("/", 1)[0]) + 1:]
            old = f"{land}#{rel}?TocPath=_____1"
            hit = self.by_old.get(_norm_old(k))
            self.add("S3", "topic in a # link (browser)", old, v, "url", v.served(hit[1]) if hit else v.home())
        # S4 each help format
        for engine in ("flare", "webworks", "dita", "docbook", "auto"):
            pool = [(v, k) for v, k in topics if v.engine == engine]
            for v, k in self.pick(pool, 3):
                self.mapped(k, v, "S4", f"help format: {engine}")
        # S5 assets, plain and with ?id=
        for v, k in self.pick(assets, 4):
            self.mapped(k, v, "S5", "PDF or text file")
            if k.lower().endswith(".pdf"):
                self.add("S5", "PDF with ?id=", k + "?id=4", v, "url", v.served(v.rows[k]))
        # S6 /emp/ and /dyno/ instead of /pub/
        for v, k in self.pick([(v, k) for v, k in topics + assets if "/pub/" in k], 4):
            for pre in ("emp", "dyno"):
                self.add("S6", f"/{pre}/ instead of /pub/", k.replace("/pub/", f"/{pre}/", 1), v,
                         "url", v.served(v.rows[k]))
        # S7 products whose folder was shortened (Phase 80)
        short = [(v, k) for v, k in topics if v.folder != v.slug]
        for v, k in self.pick(short, 4):
            self.mapped(k, v, "S7", "product folder shortened to 50 characters")
        # S8 old product name with _ where the new one has -
        under = [(v, k) for v, k in topics if "_" in k.split("/")[4]]
        for v, k in self.pick(under, 4):
            self.mapped(k, v, "S8", "old product name with _")
        # S9 a live page with no map row, in a served version
        for v in self.pick([v for v in served if v.version and v.locale == "en-us"], 40):
            pages = origins.page_list(ROOT / "cache", v.slug, v.version)
            missing = [p for p in pages if _norm_old(p) not in self.by_old and not ASSET.search(p)]
            if missing:
                self.add("S9", "old page with no map row", self.rng.choice(missing), v, "version_home", v.home())
            if len([s for s in self.samples if s["scenario"] == "S9"]) >= 4:
                break
        # S10 API reference
        for v in self.pick([v for v in served if v.old_base()], 3):
            self.add("S10", "API reference (doc/api)", v.old_base() + "doc/api/index.html", v, "any_page", "",
                     "site-wide rule; the API reference may not exist for this version")
        # S11 old product pages
        for v in self.pick(list(self.products_on_staging.values()), 4):
            old_name = v.old_base().split("/")[4] if v.old_base() else v.slug
            self.add("S11", "old product page", f"{OLD_HOST}/products/{v.slug}", v, "product_page", v.product())
            if old_name != v.slug:
                self.add("S11", "old product page, old short name", f"{OLD_HOST}/products/{old_name}", v,
                         "product_page", v.product())
        # S12 ibi, Japanese
        for v, k in self.pick([(v, k) for v, k in topics if v.bu == "ibi"], 4):
            self.mapped(k, v, "S12", "ibi help on stg-docs.ibi.com")
        for v, k in self.pick([(v, k) for v, k in topics if v.locale != "en-us"], 3):
            self.mapped(k, v, "S12", f"translated help ({v.locale})")
        # S13 versions not on the new site -> product page
        self._not_on_site()
        # S14 address variants
        for v, k in self.pick(topics, 3):
            target = v.served(v.rows[k])
            self.add("S14", "upper case", k.replace("/doc/html/", "/DOC/HTML/"), v, "url", target)
            self.add("S14", "trailing /", k + "/", v, "url", target)
            self.add("S14", "extra ? parameters", k + "?utm_source=x&b=1", v, "url", target)
        # S15 Go URLs, /pub/ target
        self._go()
        # S16/S17 the doc/<sub>/html/ form (added 24 Nov; after S15 so earlier picks stay the same)
        sub = [v for v in served if v.subfolder()]
        for v in self.pick(sub, 8):
            self.mapped(v.landing_key(), v, "S16", f"landing page, doc/{v.subfolder()}/html/")
        sub_topics = [(v, k) for v in sub for k in v.rows if SUBFOLDER.match(k) and not ASSET.search(k.split("?")[0])
                      and not LANDING.search(k.split("?")[0]) and "#" not in k]
        for v, k in self.pick(sub_topics, 5):
            self.mapped(k, v, "S17", "topic, doc/<sub>/html/")

    def _not_on_site(self):
        rows = list(csv.DictReader((ROOT / "config/versions.csv").open(encoding="utf-8-sig")))
        names = {s: f for f, s in publish_names().items()}
        picked = 0
        pool = [r for r in rows if r["_sync_status"] != "synced" and r["zip_url"].startswith(f"{OLD_HOST}/pub/")
                and names.get(r["slug"], r["slug"]) in self.products_on_staging]
        for r in self.pick(pool, 6):
            v = self.products_on_staging[names.get(r["slug"], r["slug"])]
            m = re.match(r"(https://docs\.tibco\.com/pub/[^/]+/[^/]+/)", r["zip_url"])
            if not m:
                continue
            why = r["migrate_decision"] or "not published"
            self.add("S13", f"version not on the new site ({why})", m.group(1) + "doc/html/Default.htm", v,
                     "product_page", v.product(), f"catalog: {r['slug']} {r['version']}")
            picked += 1
        # a version that never existed (N2) is built in negatives

    def _go(self):
        if not GO_CSV.exists():
            return
        rows = [r for r in csv.DictReader(GO_CSV.open(encoding="utf-8")) if r["target_area"] == "pub"]
        by_go = collections.defaultdict(list)
        for r in rows:
            by_go[r["go_url"]].append(r["target_url"])
        usable = []
        for go, targets in by_go.items():
            target = sorted(targets, key=lambda t: ("/pub/" not in t, t))[0]
            v, kind, expected = self.resolve(target)
            if v is not None and v.on_staging:
                usable.append((go, v, kind, expected, target))
        latest = [u for u in usable if "/latest/" in u[0]]
        for go, v, kind, expected, target in self.pick([u for u in usable if u not in latest], 6) + self.pick(latest, 2):
            note = f"old target {target}"
            if "/latest/" in go:
                kind, expected, note = "newest_version", "", note + "; should be the newest version"
            self.add("S15", "Go URL", go, v, kind, expected, note)
        self.go_for = {}
        for go, v, *_ in usable:
            self.go_for.setdefault(id(v), go)

    def negatives(self):
        v = self.pick(self.served, 1)[0]
        base, host = v.old_base(), v.host
        product = base.split("/")[4] if base else v.slug
        self.add("N1", "product that never existed", f"{OLD_HOST}/pub/no-such-product-x/1.0.0/doc/html/Default.htm",
                 None, "not_found")
        self.add("N1", "product that never existed, /products/", f"{OLD_HOST}/products/no-such-product-x", None,
                 "not_found")
        for w in self.pick(self.served, 2):
            p = w.old_base().split("/")[4] if w.old_base() else w.slug
            self.add("N2", "version that never existed", f"{OLD_HOST}/pub/{p}/9.9.9/doc/html/Default.htm", w,
                     "product_page", w.product())
        for w in self.pick([w for w in self.served if w.old_base()], 2):
            self.add("N3", "page that never existed", w.old_base() + "doc/html/no-such-page-x.htm", w,
                     "version_home", w.home())
        # N4: a real page under a sibling version's folder
        sib = collections.defaultdict(list)
        for w in self.served:
            if w.old_base():
                sib[w.folder].append(w)
        pairs = [(a, b) for ws in sib.values() for a in ws for b in ws if a is not b]
        for a, b in self.pick(pairs, 2):
            k = next((k for k in a.rows if "/doc/html/" in k and not LANDING.search(k)), "")
            if k:
                wrong = k.replace(a.old_base(), b.old_base(), 1)
                if _norm_old(wrong) not in self.by_old:
                    self.add("N4", "real page under another version's folder", wrong, b, "version_home", b.home(),
                             f"page of {a.version}")
        # N5: ibi address on the TIBCO site and the reverse
        for w in self.pick([w for w in self.served if w.bu == "ibi" and w.landing_key()], 1):
            k = w.landing_key()
            self.add("N5", "ibi address on the TIBCO site", k, w, "right_site", w.served(w.rows[k]) if k in w.rows else "",
                     try_url=k.replace(OLD_HOST, HOSTS["tibco"]))
        for w in self.pick([w for w in self.served if w.bu == "tibco" and w.landing_key()], 1):
            k = w.landing_key()
            self.add("N5", "TIBCO address on the ibi site", k, w, "right_site", w.served(w.rows[k]) if k in w.rows else "",
                     try_url=k.replace(OLD_HOST, HOSTS["ibi"]))
        # N6: leaving the site
        land = v.landing_key() or base + "doc/html/Default.htm"
        for case, url in (("?url= to another site", land + "?url=https://example.com"),
                          ("?redirect= to another site", land + "?redirect=https://example.com/x"),
                          ("// at the start of the path", f"{host}//example.com/"),
                          ("encoded // at the start", f"{host}/%2F%2Fexample.com"),
                          ("encoded // in /pub/", f"{host}/pub/%2F%2Fexample.com")):
            self.add("N6", case, url, v, "stay_on_site",
                     try_url=re.sub(r"^https?://docs\.tibco\.com", host, url))
        # N7: malformed addresses
        for case, url in (("../ in the path", f"{base}doc/html/../../../../etc/passwd"),
                          ("encoded %2e%2e", f"{base}doc/html/%2e%2e/%2e%2e/%2e%2e/etc/passwd"),
                          ("double //", f"{base}doc//html//Default.htm"),
                          ("very long address", f"{base}doc/html/" + "a" * 3000 + ".htm"),
                          ("odd characters", f"{base}doc/html/<script>x</script>.htm"),
                          ("empty product", f"{OLD_HOST}/pub//1.0.0/doc/html/Default.htm")):
            self.add("N7", case, url, v, "safe_fail", "", f"product {product}",
                     try_url=re.sub(r"^https?://docs\.tibco\.com", host, url))

    def csh(self, per_version: int = 3, versions: int = 12):
        go_for = getattr(self, "go_for", {})
        with_csh = [v for v in self.served if v.csh]
        for v in self.pick(with_csh, versions):
            idents = self.pick(sorted(v.csh), per_version)
            for ident in idents:
                target = v.served(v.csh[ident])
                self.add("CSH", "new form /content/<bu>/...", "", v, "url", target, f"cshid {ident}",
                         try_url=v.csh_url(ident, True))
                self.add("CSH", "new form /<bu>/...", "", v, "url", target, f"cshid {ident}",
                         try_url=v.csh_url(ident, False))
                if v.locale == "en-us" and v.engine == "flare" and v.landing_key().lower().endswith("default.htm"):
                    old = f"{v.landing_key()}#cshid={ident}"
                    self.add("CSH", "old address Default.htm#cshid=", old, v, "url", target, f"cshid {ident}")
                    # Default_CSH.htm#<id> is not used by our products (24 Nov): not tested
                go = go_for.get(id(v)) if v.locale == "en-us" else None
                if go:
                    self.add("CSH", "Go URL #cshid=", f"{go}#cshid={ident}", v, "url", target, f"cshid {ident}")
            self.add("CSH-N", "unknown identifier", "", v, "version_home", v.home(), "cshid no-such-id-x",
                     try_url=v.csh_url("no-such-id-x", False))
            self.add("CSH-N", "empty cshid", "", v, "version_home", v.home(), "cshid empty",
                     try_url=v.csh_url("", False))

    def full(self):
        for v in self.served:
            if v.landing_key():
                self.mapped(v.landing_key(), v, "FULL", "landing page")
            pages = [k for k in v.rows if not ASSET.search(k.split("?")[0]) and not LANDING.search(k) and "#" not in k]
            for k in self.pick(pages, 3):
                self.mapped(k, v, "FULL", "topic")
            files = [k for k in v.rows if ASSET.search(k.split("?")[0])]
            for k in self.pick(files, 1):
                self.mapped(k, v, "FULL", "PDF or text file")


def _norm_old(url: str) -> str:
    u = unquote(url.split("?")[0]).rstrip("/").lower()
    return re.sub(r"^https?://docs\.tibco\.com/(emp|dyno)/", "https://docs.tibco.com/pub/", u)


def build(full: bool) -> Path:
    versions = published_versions()
    b = Builder(versions)
    print(f"published versions: {len(versions)}, on staging: {len(b.served)}, map rows: {len(b.by_old)}")
    b.sheet()
    b.scenarios()
    b.negatives()
    b.csh()
    if full:
        b.full()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"samples-{today()}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(b.samples)
    counts = collections.Counter(s["scenario"] for s in b.samples)
    print(f"wrote {path}  {len(b.samples)} addresses  " + ", ".join(f"{k} {n}" for k, n in sorted(counts.items())))
    return path


# -- server step ---------------------------------------------------------------------------


def server(samples: Path) -> Path:
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = "docushift-redirect-check (Phase 88; TechDocs)"
    rows = list(csv.DictReader(samples.open(encoding="utf-8")))
    out = OUT / f"server-{_run(samples)}.csv"
    last = 0.0
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["id", "hops", "final_url", "final_status", "marker", "error"])
        w.writeheader()
        for n, r in enumerate(rows, 1):
            url = r["try_url"].split("#")[0]
            hops, marker, status, error = [], [], 0, ""
            for _ in range(MAX_HOPS + 1):
                for attempt in range(6):
                    time.sleep(max(0.0, RATE - (time.monotonic() - last)))
                    last = time.monotonic()
                    try:
                        resp = s.get(url, allow_redirects=False, timeout=30)
                    except requests.RequestException as e:
                        resp, error = None, type(e).__name__
                        break
                    if resp.status_code in (429, 503):
                        wait = int(resp.headers.get("Retry-After", "0") or 0) or 30 * 2 ** attempt
                        print(f"  refused ({resp.status_code}); waiting {min(wait, 300)} s", flush=True)
                        time.sleep(min(wait, 300))
                        continue
                    break
                if resp is None:
                    break
                status = resp.status_code
                for h, val in resp.headers.items():
                    if re.search(r"redirect|rewrite|mapping|x-.*rule", h, re.I):
                        marker.append(f"{h}: {val}")
                if status in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                    nxt = requests.compat.urljoin(url, resp.headers["Location"])
                    hops.append(f"{status} {nxt}")
                    url = nxt
                    if not url.startswith(tuple(HOSTS.values())):
                        break  # left staging: record, do not follow
                    continue
                break
            else:
                error = "loop"
            w.writerow({"id": r["id"], "hops": " > ".join(hops), "final_url": url, "final_status": status,
                        "marker": "; ".join(marker), "error": error})
            if n % 25 == 0 or n == len(rows):
                print(f"  {n}/{len(rows)}", flush=True)
    print(f"wrote {out}")
    return out


# -- browser step --------------------------------------------------------------------------


def browser(samples: Path) -> Path:
    from playwright.sync_api import sync_playwright
    # Every address: staging answers 200 at the old address and redirects in the page's
    # script (server step, 20 Nov: 296 of 310 with no server redirect), so only a browser sees it.
    rows = list(csv.DictReader(samples.open(encoding="utf-8")))
    out = OUT / f"browser-{_run(samples)}.csv"
    with sync_playwright() as p, out.open("w", newline="", encoding="utf-8") as f:
        chrome = None
        for channel in ("chrome", "msedge"):
            try:
                chrome = p.chromium.launch(channel=channel, headless=True)
                print(f"browser: {channel}")
                break
            except Exception as e:  # noqa: BLE001 - try the next browser
                print(f"  {channel} unavailable: {str(e).splitlines()[0]}")
        if chrome is None:
            sys.exit("no browser could be started")
        # A fresh browser session per address: in one tab, 11 of 89 addresses that ended on the
        # redirect service carried an earlier address (20 Nov), so state leaks between visits.
        chain: list[str] = []
        w = csv.DictWriter(f, ["id", "final_url", "final_status", "anchor_found", "hops", "error"])
        w.writeheader()
        for n, r in enumerate(rows, 1):
            status, final, anchor, error = 0, "", "", ""
            chain.clear()
            ctx = chrome.new_context()
            page = ctx.new_page()
            page.on("framenavigated", lambda fr, pg=page: chain.append(fr.url) if fr == pg.main_frame else None)
            try:
                resp = page.goto(r["try_url"], wait_until="load", timeout=45000)
                status = resp.status if resp else 0
                try:
                    page.wait_for_load_state("networkidle", timeout=10000)
                except Exception:  # noqa: BLE001 - a busy page still has a URL
                    pass
                page.wait_for_timeout(2500)
                final = page.url
                frag = urlsplit(final).fragment
                if frag and "=" not in frag:
                    anchor = "yes" if page.evaluate(
                        "f => !!(document.getElementById(f) || document.getElementsByName(f).length)", unquote(frag)) else "no"
            except Exception as e:  # noqa: BLE001
                error, final = str(e).splitlines()[0][:200], page.url
            ctx.close()
            hops = []
            for u in chain:
                if u != r["try_url"] and (not hops or hops[-1] != u) and u != "about:blank":
                    hops.append(u)
            if hops and hops[-1] == final and len(hops) == 1 and _same(final, r["try_url"]):
                hops = []
            w.writerow({"id": r["id"], "final_url": final, "final_status": status, "anchor_found": anchor,
                        "hops": " > ".join(hops[:MAX_HOPS + 1]), "error": error})
            time.sleep(RATE)
            if n % 25 == 0 or n == len(rows):
                print(f"  {n}/{len(rows)}", flush=True)
        _same_tab(chrome, rows)
        chrome.close()
    print(f"wrote {out}")
    return out


def _same_tab(chrome, rows) -> None:
    """Two old addresses one after the other in one tab, as a reader clicking two old links does."""
    pairs = [r for r in rows if r["scenario"] in ("S2", "S4", "S12") and "/pub/" in r["try_url"]][:6]
    out = OUT / f"same-tab-{today()}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["first_url", "second_url", "second_alone", "second_after_first", "carried_over"])
        for a, b in zip(pairs[0::2], pairs[1::2]):
            ctx = chrome.new_context()
            pg = ctx.new_page()
            pg.goto(b["try_url"], wait_until="load", timeout=45000)
            pg.wait_for_timeout(4000)
            alone = pg.url
            ctx.close()
            ctx = chrome.new_context()
            pg = ctx.new_page()
            pg.goto(a["try_url"], wait_until="load", timeout=45000)
            pg.wait_for_timeout(4000)
            pg.goto(b["try_url"], wait_until="load", timeout=45000)
            pg.wait_for_timeout(4000)
            after = pg.url
            ctx.close()
            w.writerow([a["try_url"], b["try_url"], alone, after, "yes" if alone != after else "no"])
            time.sleep(RATE)
    print(f"wrote {out}")


# -- report --------------------------------------------------------------------------------


def _long_names() -> dict[str, str]:
    """long folder -> short folder, every Phase 80 entry (also the ones still marked pending):
    staging serves a product under its long folder until the rename reaches wip."""
    out = {}
    for line in (ROOT / "config/publish-names.yaml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#?\s*([a-z0-9-]+):\s*([a-z0-9-]+)\s*(#.*)?$", line)
        if m and m.group(1) != m.group(2):
            out[m.group(1)] = m.group(2)
    return out


LONG_NAMES = _long_names()


def _path(url: str) -> str:
    p = unquote(urlsplit(url).path).lower().rstrip("/")
    p = re.sub(r"^/content/(tibco|ibi|spotfire)(?=/)", "", p)
    p = re.sub(r"^(/(?:content/dam/(?:tibco|ibi)/)?[a-z]{2}/[a-z]{2}/)([^/]+)",
               lambda m: m.group(1) + LONG_NAMES.get(m.group(2), m.group(2)), p)
    return p[:-5] if p.endswith(".html") else p


def _long_folder(url: str) -> bool:
    m = re.match(r"^/(?:content/)?(?:dam/)?(?:tibco/|ibi/)?[a-z]{2}/[a-z]{2}/([^/]+)", unquote(urlsplit(url).path).lower())
    return bool(m) and m.group(1) in LONG_NAMES


def _same(a: str, b: str) -> bool:
    return bool(a and b) and urlsplit(a).netloc.lower() == urlsplit(b).netloc.lower() and _path(a) == _path(b)


def _page_key(url: str) -> tuple[str, str, str]:
    """(host, version folder, page name): AEM serves a page under its menu path, so the folders
    between the version and the page can differ from the repo path (TRA 5.12.4, 20 Nov)."""
    p = _path(url)
    m = re.match(r"(/[a-z]{2}/[a-z]{2}/[^/]+/[^/]+/[^/]+)(?:/(.*))?$", p)
    if not m:
        return urlsplit(url).netloc.lower(), p, ""
    name = re.sub(r"[._ ]+", "-", (m.group(2) or "").rsplit("/", 1)[-1])
    return urlsplit(url).netloc.lower(), m.group(1), name


def _same_page(a: str, b: str) -> bool:
    if not (a and b):
        return False
    ka, kb = _page_key(a), _page_key(b)
    return ka == kb and (ka[2] != "" or _path(a) == _path(b))


def _is_home(url: str, r: dict) -> bool:
    return any(_same(url, h) for h in r["version_home"].split(" | ") if h)


def _is_product(url: str, r: dict) -> bool:
    return bool(r["folder"]) and bool(re.fullmatch(rf"/[a-z]{{2}}/[a-z]{{2}}/{re.escape(r['folder'])}(/index)?", _path(url)))


def classify(r: dict, got: dict) -> tuple[str, str, str]:
    """(result, how redirected, note)."""
    final, status = got.get("final_url", ""), int(got.get("final_status") or 0)
    hops = [h for h in got.get("hops", "").split(" > ") if h]
    host = urlsplit(final).netloc.lower()
    notes = []
    if got.get("error") == "loop":
        return "loop", "none", f"more than {MAX_HOPS} redirects"
    if got.get("error") and not final:
        return "error", "none", got["error"]
    staging = {urlsplit(h).netloc for h in HOSTS.values()}
    if host == "chromewebdata" or final.startswith("chrome-error:") or final == "about:blank"             or any(h.startswith("chrome-error:") for h in hops):
        return ("pass" if r["expect_kind"] in ("stay_on_site", "safe_fail", "not_found") else "not found"),             "none", "the browser refused the address (error page)"
    on_site = host in staging
    if not on_site or status >= 500:
        if r["expect_kind"] in ("stay_on_site", "safe_fail") or not on_site or status >= 500:
            return "unsafe", "none", f"left the docs site for {host}" if not on_site else f"server error {status}"
    # staging from 24 Nov: no match stays on the old address with ?resolutionError=<what>&resolutionReason=<why>
    q = parse_qs(urlsplit(final).query)
    res_error = "/".join(x for x in (q.get("resolutionError", [""])[0], q.get("resolutionReason", [""])[0]) if x)
    not_found = status in (404, 410) or "/404" in _path(final) or "/bin/tibco-legacy-url" in final or bool(res_error)
    service = "/bin/tibco-legacy-url" in final
    if _same_page(final, r["map_target"]):
        how = "301.yml"
    elif r["scenario"].startswith("CSH") and _same_page(final, r["expected"]):
        how = "CSH map"
    elif _is_home(final, r):
        how = "version fallback"
    elif _is_product(final, r):
        how = "product fallback"
    elif res_error:
        how = "site-wide rule (no match)"
    elif not hops:
        how = "none"
    else:
        how = "site-wide rule"
    if "/go/" in r["old_url"] and hops:
        how = f"Go rule, then {how}" if how not in ("site-wide rule", "none") else "Go rule"
    elif re.search(r"/(dyno|emp)/", r["old_url"]) and hops and how == "301.yml":
        how = "site-wide rule, then 301.yml"
    if service:
        notes.append("stopped on the redirect service page")
    if res_error:
        notes.append(f"staging could not resolve it: {res_error}")
    if _long_folder(final):
        notes.append("served under the product's old long folder name (rename not on staging yet)")
    if got.get("marker"):
        notes.append(f"site says: {got['marker']}")
    if r["map_target"] and how == "version fallback" and not _is_home(r["map_target"], r):
        notes.append("has a map row but fell back to the version's home page")
    kind = r["expect_kind"]
    stayed = not hops and _path(final) == _path(r["try_url"].split("#")[0]) and "/pub/" in r["try_url"] + r["old_url"] and not res_error
    if stayed and kind in ("url", "version_home", "product_page", "newest_version"):
        return "not redirected", how, "; ".join(notes)
    if kind == "url":
        ok = _same_page(final, r["expected"]) and not not_found
        if ok and "#" in r["expected"] and got.get("anchor_found") == "no":
            notes.append("heading anchor not on the page")
        result = "pass" if ok else ("not found" if not_found else ("not redirected" if not hops and _same(final, r["try_url"]) else "wrong page"))
    elif kind == "version_home":
        result = "pass" if _is_home(final, r) else ("not found" if not_found else "wrong page")
    elif kind == "product_page":
        result = "pass" if _is_product(final, r) else ("not found" if not_found else "wrong page")
    elif kind == "not_found":
        result = "pass" if status == 404 else ("wrong page" if status == 200 else f"status {status}")
    elif kind == "safe_fail":
        result = "pass" if status in (400, 404, 414) or (status == 200 and hops) else f"status {status}"
    elif kind == "stay_on_site":
        result = "pass"
    elif kind == "right_site":
        result = "pass" if (_same_page(final, r["expected"]) or _is_home(final, r) or not_found) else "wrong page"
    elif kind == "newest_version":
        result = "pass" if status == 200 and r["folder"] in _path(final) else ("not found" if not_found else "wrong page")
    else:  # any_page
        result = "pass" if status == 200 and not not_found else "not found"
    return result, how, "; ".join(notes)


def report(samples: Path) -> None:
    d = samples.stem.split("samples-")[1]
    rows = list(csv.DictReader(samples.open(encoding="utf-8")))
    srv = {g["id"]: g for g in csv.DictReader((OUT / f"server-{d}.csv").open(encoding="utf-8"))} \
        if (OUT / f"server-{d}.csv").exists() else {}
    brw = {g["id"]: g for g in csv.DictReader((OUT / f"browser-{d}.csv").open(encoding="utf-8"))} \
        if (OUT / f"browser-{d}.csv").exists() else {}
    results = []
    for r in rows:
        in_browser = r["id"] in brw or "#" in r["try_url"]
        got = dict(srv.get(r["id"], {}))
        first_status = got.get("final_status", "")
        b = brw.get(r["id"])
        if b:
            got = {k: v for k, v in b.items() if k != "id"}
            if not got.get("hops") and not _same(b["final_url"], r["try_url"].split("#")[0]):
                got["hops"] = b["final_url"]
        elif "#" in r["try_url"]:
            got = {}
        if not got.get("final_url") and not got.get("error"):
            result, how, note = ("to confirm in a browser" if in_browser else "not run"), "", ""
        else:
            result, how, note = classify(r, got)
        results.append({**r, "step": "browser" if in_browser else "server", "landed": got.get("final_url", ""), "first_status": first_status,
                        "status": got.get("final_status", ""), "hops": got.get("hops", ""),
                        "result": result, "how_redirected": how, "finding": note})
    cols = ["id", "scenario", "case", "bu", "folder", "version", "engine", "old_url", "try_url", "expect_kind",
            "expected", "landed", "first_status", "status", "hops", "step", "result", "how_redirected", "finding", "note"]
    with (OUT / f"redirect-check-{d}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(results)
    _html(results, cols, OUT / f"redirect-check-{d}.html", d)
    _summary(results, OUT / f"summary-{d}.md", d)
    _uat(results, OUT / f"uat-rows-{d}.csv")
    _user(results, OUT / f"redirect-results-{d}.csv")
    c = collections.Counter(x["result"] for x in results)
    print(f"wrote redirect-check-{d}.csv/.html, summary-{d}.md, uat-rows-{d}.csv  " +
          ", ".join(f"{k} {n}" for k, n in c.most_common()))


NAMES = {"SHEET": "UAT sheet samples", "S1": "Version landing pages", "S2": "Topic pages",
         "S3": "Topic links with # (browser)", "S4": "Each help format", "S5": "PDF and text files",
         "S6": "/emp/ and /dyno/ addresses", "S7": "Shortened product folders", "S8": "Old product names with _",
         "S9": "Old pages with no redirect row", "S10": "API reference", "S11": "Old product pages",
         "S12": "ibi and translated help", "S13": "Versions not on the new site", "S14": "Address variations",
         "S15": "Go URLs", "S16": "Landing pages, doc/<sub>/html/", "S17": "Topics, doc/<sub>/html/", "N1": "Product that never existed", "N2": "Version that never existed",
         "N3": "Page that never existed", "N4": "Page under the wrong version", "N5": "Address on the wrong site",
         "N6": "Attempts to leave the site", "N7": "Malformed addresses", "CSH": "Help buttons",
         "CSH-N": "Help buttons, bad identifiers", "FULL": "Every version on staging (sample)"}


USER_COLS = [("Case", "case"), ("BU", "bu"), ("Old URL", "old_url"), ("Try URL", "try_url"),
             ("Expect kind", "expect_kind"), ("Expected", "expected"), ("Landed", "landed"), ("Result", "result"),
             ("How redirected", "how_redirected"), ("Finding", "finding"), ("Note", "note")]


def _user(results, path: Path) -> None:
    """The user-facing sheet: one row per address, the columns agreed on 24 Nov."""
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([h for h, _ in USER_COLS])
        for x in results:
            case = f"{NAMES.get(x['scenario'], x['scenario'])}: {x['case']}"
            w.writerow([case] + [x.get(k, "") for _, k in USER_COLS[1:]])


def _summary(results, path: Path, d: str) -> None:
    by = collections.defaultdict(list)
    for x in results:
        by[x["scenario"]].append(x)
    lines = [f"# Old addresses on staging: {d}", "",
             f"{len(results)} addresses tried. Passed: {sum(x['result'] == 'pass' for x in results)}.", "",
             "| Scenario | Passed | Tried | Not run yet | Failures |", "|---|---|---|---|---|"]
    for key in NAMES:
        xs = by.get(key)
        if not xs:
            continue
        waiting = sum(x["result"] in ("not run", "to confirm in a browser") for x in xs)
        fails = collections.Counter(x["result"] for x in xs if x["result"] not in ("pass", "not run", "to confirm in a browser"))
        lines.append(f"| {NAMES[key]} | {sum(x['result'] == 'pass' for x in xs)} | {len(xs) - waiting} | {waiting} | "
                     + (", ".join(f"{k} {n}" for k, n in fails.most_common()) or "–") + " |")
    lines += ["", "## How addresses were redirected", ""]
    for how, n in collections.Counter(x["how_redirected"] or "not run" for x in results).most_common():
        lines.append(f"- {how}: {n}")
    neg = [x for x in results if x["scenario"].startswith("N")]
    if neg:
        lines += ["", f"## Bad addresses: {sum(x['result'] != 'unsafe' for x in neg)} of {len(neg)} handled safely", ""]
        for x in neg:
            if x["result"] == "unsafe":
                lines.append(f"- **Unsafe**: {x['case']}: `{x['try_url'][:120]}` → {x['finding']}")
    csh = [x for x in results if x["scenario"] == "CSH"]
    if csh:
        lines += ["", "## Help buttons by product", ""]
        per = collections.defaultdict(list)
        for x in csh:
            per[(x["folder"], x["version"])].append(x)
        for (folder, version), xs in sorted(per.items()):
            lines.append(f"- {folder} {version}: {sum(x['result'] == 'pass' for x in xs)} of {len(xs)} passed")
    kinds = collections.defaultdict(list)
    for x in results:
        if x["result"] not in ("pass", "not run", "to confirm in a browser"):
            kinds[(x["scenario"], x["result"], x["how_redirected"])].append(x)
    if kinds:
        lines += ["", "## Failures by kind", ""]
        for (sc, res, how), xs in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
            lines.append(f"- **{NAMES.get(sc, sc)}: {res}** ({how or 'no redirect'}), {len(xs)}:")
            for x in xs[:3]:
                lines.append(f"  - `{x['old_url'] or x['try_url']}` → `{x['landed']}` (expected {x['expected'] or x['expect_kind']})")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _uat(results, path: Path) -> None:
    """Rows for the UAT sheet's tibco-url-redirect tab: the sheet's own, the scenarios, one per failure kind."""
    keep, seen = [], set()
    for x in results:
        failing = x["result"] not in ("pass", "not run", "to confirm in a browser")
        kind = (x["scenario"], x["result"], x["how_redirected"])
        if x["scenario"] == "FULL" and (not failing or kind in seen):
            continue
        if failing and x["scenario"] not in ("SHEET",) and kind in seen:
            continue
        seen.add(kind)
        keep.append(x)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Old URL", "New Expected URL/Comments", "New Actual Redirected URL", "Test Pass/fail", "Comments"])
        for x in keep:
            expected = x["expected"] or {"product_page": "the product page", "version_home": "the version's home page",
                                         "not_found": "not found (404)", "stay_on_site": "stays on the docs site",
                                         "safe_fail": "not found, no server error", "any_page": "a page on the site",
                                         "newest_version": "the newest version"}.get(x["expect_kind"], "")
            verdict = {"pass": "Pass", "to confirm in a browser": "To confirm in a browser", "not run": ""}.get(
                x["result"], "Fail")
            comment = "; ".join(p for p in (f"{NAMES.get(x['scenario'], x['scenario'])}: {x['case']}",
                                            f"redirected by: {x['how_redirected']}" if x["how_redirected"] else "",
                                            x["result"] if verdict == "Fail" else "", x["finding"]) if p)
            w.writerow([x["old_url"] or x["try_url"], expected, x["landed"], verdict, comment])


def _html(results, cols, path: Path, d: str) -> None:
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "\n".join("<tr class='r-%s'>%s</tr>" % (re.sub(r"\W", "-", x["result"]), "".join(
        f"<td>{html.escape(str(x.get(c, '')))}</td>" for c in cols)) for x in results)
    path.write_text(f"""<!doctype html><meta charset="utf-8"><title>Old addresses on staging {d}</title>
<style>body{{font:13px system-ui;margin:16px}}table{{border-collapse:collapse}}td,th{{border:1px solid #ccc;padding:3px 6px;
vertical-align:top;max-width:420px;word-break:break-all}}th{{background:#f3f3f3;position:sticky;top:0}}
.r-pass td:nth-child({cols.index('result') + 1}){{color:#17663a}}tr:not(.r-pass) td:nth-child({cols.index('result') + 1}){{color:#b42318;font-weight:600}}</style>
<h1>Old addresses on staging, {d}</h1><p>Filter: <input id=q size=40 oninput="f()"> ({len(results)} rows)</p>
<table><thead><tr>{head}</tr></thead><tbody id=b>{body}</tbody></table>
<script>function f(){{const q=document.getElementById('q').value.toLowerCase();for(const r of document.getElementById('b').rows)
r.style.display=r.textContent.toLowerCase().includes(q)?'':'none'}}</script>""", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["build", "server", "browser", "report"])
    ap.add_argument("--full", action="store_true", help="build: add the per-version sample")
    ap.add_argument("--samples", type=Path, help="samples CSV (default: today's)")
    a = ap.parse_args()
    if a.step == "build":
        build(a.full)
        return
    samples = a.samples or OUT / f"samples-{today()}.csv"
    {"server": server, "browser": browser, "report": report}[a.step](samples)


if __name__ == "__main__":
    main()
