"""`docushift verify`: one published version folder at a time, A then B then C.

Reads the catalog for the version's workspace, `state.db` for what each source
became (`output_map`) and what the conversion dropped on purpose, the merge's
`redirects.yml` where `sync` publishes the merge, and the published folder itself. Writes
nothing but findings and the report rows the CLI turns into a CSV.

**Known drops are classified per topic only where the data proves it** (Phase 55,
as built). The conversion's drop findings are per-version counts with no path, so
they cannot excuse one topic. A page under `unfiled/` is a TOC orphan; a TOC row
that repeats its parent's page, or opens no page, adds nothing; anything else
missing is `VERIFY_TOPIC_MISSING`, with the version's recorded drop counts in the
message for the reviewer to reconcile.
"""

from __future__ import annotations

import datetime
import filecmp
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

import yaml
from bs4 import BeautifulSoup

from docushift import origins
from docushift.engines import flare_toc
from docushift.engines.dita import CHROME_SELECTORS as DITA_CHROME
from docushift.engines.dita import CONTENT_SELECTOR as DITA_CONTENT
from docushift.engines.dita import is_suitehelp_legal
from docushift.engines.docbook import CONTENT_ID as DOCBOOK_CONTENT_ID
from docushift.engines.docbook import NAVIGATION_CLASSES as DOCBOOK_NAVIGATION
from docushift.engines.flare import CHROME_SELECTORS as FLARE_CHROME
from docushift.engines.flare import CONTENT_SELECTOR as FLARE_CONTENT
from docushift.engines.flare import LANDING_CHROME, PORTAL_BLOCKS
from docushift.engines.roots import by_language, find_output_roots, is_skin_path, owning_root
from docushift.extractor import content_root
from docushift.models import SourceEngine
from docushift.reframe import publishes_merged
from docushift.reframe.toc import schema_for
from docushift.reporting.findings import FindingsRun, Severity
from docushift.state import READ_BACK_CODES
from docushift.sync import distributor, rooted, router
from docushift.sync import documents as document_index
from docushift.transforms import fragments
from docushift.utils.csvio import natural_version_key
from docushift.utils.slug import is_primary_locale, version_segment
from docushift.validation import references
from docushift.validation.tree import VersionFolder, relabel, walk
from docushift.verify import anchors, live, old_toc, published, triage
from docushift.verify import images as pictures
from docushift.verify import redirects as redirect_maps
from docushift.verify import text as texts
from docushift.verify.fetch import Fetcher, fan_out
from docushift.verify.toc import Node, by_page, root, tail_moved

#: The doc-class `verify` reads. The others hold PDFs and generated index pages,
#: read only for a version with no online help (Phase 66).
DOC_CLASS = "online-help"
#: `index.md` links its documents as `- [title](link)`.
_INDEX_LINK = re.compile(r"\]\(([^)\s]+)\)")
DROP_CODES = READ_BACK_CODES
UNFILED = "unfiled/"
PRIMARY_LOCALE = "en-us"
_PORTAL = frozenset(" ".join(texts.words(label)) for label in PORTAL_BLOCKS)
_SELECTORS = {
    SourceEngine.FLARE: FLARE_CONTENT,
    SourceEngine.DITA: DITA_CONTENT,
    SourceEngine.DOCBOOK: f"#{DOCBOOK_CONTENT_ID}",
    # `body > blockquote`, as the engine selects it; the 2004-2006 flavour has none
    # and falls back to `body`, as `_compare` does for any selector (Phase 58, step 8).
    SourceEngine.WEBWORKS: "body > blockquote",
}
#: Chrome *inside* the container, removed exactly as the engine removes it -- a
#: Flare topic's feedback widget is in `#mc-main-content`, and left in it would
#: read as a sentence every converted page lost.
_CHROME: dict[SourceEngine, tuple[str, ...]] = {
    SourceEngine.FLARE: FLARE_CHROME,
    SourceEngine.DITA: DITA_CHROME,
    # The page's own contents list and navigation bars: the menu replaces them.
    SourceEngine.DOCBOOK: tuple(f"div.{name}" for name in sorted(DOCBOOK_NAVIGATION)),
    SourceEngine.WEBWORKS: ("div.WebWorks_Breadcrumbs", "script", "style", "noscript"),
}
#: An engine's own rule for a page its converter moves to the end of `toc.yml`,
#: beside the shared ones `toc._tail_page` applies (DOCOPS-366).
_TAIL_RULES = {SourceEngine.DITA: (is_suitehelp_legal,)}

COLUMNS = [
    "slug", "version", "old_url", "local_source", "new_path", "staging_url", "text_percent",
    "missing_sentences_count", "images_found", "images_expected", "toc_parent_matched",
    "toc_position_matched", "published_status", "skip_reason", "findings", "triage", "missing_sentences",
]


@dataclass
class VersionResult:
    folder: VersionFolder
    version: str = ""
    skipped: str = ""
    rows: list[dict[str, str]] = field(default_factory=list)
    #: Unexplained errors and warnings; `explained` counts the triaged ones of both.
    errors: int = 0
    warnings: int = 0
    explained: int = 0
    #: Of `explained`, those triaged `logged`: in Jira, not fixed yet (Phase 77).
    logged: int = 0
    codes: Counter = field(default_factory=Counter)
    scope: str = "local"
    commit: str = ""
    #: page -> [(code, triage label)], for the report's per-page columns.
    on_page: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    #: Link targets checked on staging, and each served page's URL, for the anchor list.
    anchor_targets: list = field(default_factory=list)
    staging_urls: dict[str, str] = field(default_factory=dict)
    #: Phase 95: how staging was read this time (fetched again, cache, changed pages).
    fetch_note: str = ""

    @property
    def outcome(self) -> str:
        return triage.outcome(self.errors, self.warnings, self.logged, self.explained)


class Verifier:
    def __init__(self, cfg, catalog, state, target: Path, findings: FindingsRun,
                 fetcher: Fetcher | None = None, base_url: str = "", live_sample: int = 0,
                 triaged: list[triage.Entry] | None = None, base_urls: dict[str, str] | None = None,
                 repair_states: dict[tuple[str, str, str], str] | None = None,
                 redirect_sample: int = 0, seed: int = 0, refresh_rebuilt: bool = False,
                 changed_only: bool = False) -> None:
        self.cfg, self.catalog, self.state = cfg, catalog, state
        #: Phase 95: fetch a version again only when staging rebuilt it since the cache
        #: had it; and then, with `changed_only`, only the pages changed since its last check.
        self.refresh_rebuilt, self.changed_only = refresh_rebuilt, changed_only
        self.target, self.findings = target, findings
        self.fetcher, self.base_url, self.live_sample = fetcher, base_url, live_sample
        self.triaged = triaged or []
        #: Staging host per business unit (Phase 58); `base_url` overrides all of them.
        self.base_urls = base_urls or {}
        #: `(slug, version, repair) -> state` (Phase 59), for triage entries naming a repair.
        self.repair_states = repair_states or {}
        #: Phase 60: `301.yml` rows followed per version, and the seed that picks them.
        self.redirect_sample, self.seed = redirect_sample, seed

    def selection(self, product: str | None, version: str | None, *, bu: str | None = None,
                  family: str | None = None, latest_only: bool = False,
                  statuses: dict[tuple[str, str], str] | None = None, wanted: tuple[str, ...] = (),
                  limit: int = 0, locale: str | None = None) -> list[VersionFolder]:
        """The published version folders a wave covers (Phase 58).

        Read from the target, then narrowed through the catalog: `bu`, `family`,
        the newest published version of each product only, and `wanted`
        `_verify_status` values (`not-verified`, `stale`...), from `statuses`.
        `limit` caps the wave. A folder the catalog does not know is kept, so
        `version` can say why it is skipped. `locale` keeps one language's folders
        (Phase 64): an English-only change need not re-read the `loc-` trees.

        A version with no online-help folder but documents (a PDF-only version,
        Phase 66) is selected once, by its first document folder; `version` reads
        all of them.
        """
        # Phase 80: a product is found under its published folder and looked up by
        # its catalog slug; `folder.folder_name` is what an address names.
        folder_name = self.cfg.publish_name(product) if product else None
        folders = _version_folders(relabel(walk(self.target, folder_name, version), self.cfg.catalog_slug))
        if locale:
            folders = [f for f in folders if f.locale.lower() == locale.lower()]
        picked: list[VersionFolder] = []
        for folder in folders:
            prod = self.catalog.products.get(folder.slug)
            if prod is not None and ((bu and prod.bu != bu) or (family and prod.family != family)):
                continue
            if wanted and statuses is not None:
                number = _number(prod, folder.segment)
                if (statuses.get((folder.slug, number or ""), "not-verified") or "not-verified") not in wanted:
                    continue
            picked.append(folder)
        if latest_only:
            newest: dict[str, VersionFolder] = {}
            for folder in picked:
                prod = self.catalog.products.get(folder.slug)
                held = newest.get(folder.slug)
                if held is None or natural_version_key(_number(prod, folder.segment) or folder.segment) > \
                        natural_version_key(_number(prod, held.segment) or held.segment):
                    newest[folder.slug] = folder
            picked = [f for f in picked if newest.get(f.slug) is f]
        return picked[:limit] if limit > 0 else picked

    # -- one version ------------------------------------------------------------

    def version(self, folder: VersionFolder) -> VersionResult:
        if folder.doc_class != DOC_CLASS:
            return self.documents(folder)
        result = VersionResult(folder)
        product = self.catalog.products.get(folder.slug)
        number = _number(product, folder.segment)
        if product is None or number is None:
            result.skipped = "not in the catalog"
            return result
        result.version = number
        ver = product.versions[number]
        # Phase 66: `extract_path`, not `extracted_dir`, so a `--locale ja-jp` run falls
        # back to the English package its translated help ships inside.
        extracted = self.cfg.extract_path(product.bu, product.family, folder.slug, number)
        outmap = self.state.get_output_map(folder.slug, number) if self.state else {}
        if not outmap or not extracted.is_dir():
            result.skipped = "no converted output recorded" if not outmap else "extracted package not on disk"
            return result

        # DOCOPS-366: the merge's addresses only where `sync` publishes the merge. A
        # merged tree left on disk for a product that publishes `output/` is not live.
        redirects = (_redirects(self.cfg.reframed_path(product.bu, product.family, folder.slug, number))
                     if publishes_merged(self.cfg.load_reframe(), product, ver.engine,
                                         is_primary_locale(folder.locale, PRIMARY_LOCALE)) else {})
        found = sorted(p.parent.parent for p in extracted.rglob("Data/HelpSystem.xml"))
        engine = ver.engine if ver.engine in _SELECTORS else (SourceEngine.FLARE if found else ver.engine)
        # Phase 64. A package can ship one Flare root per language
        # (`html/{de-de,en-us,ja-jp}`); this folder is one of them, so only its
        # own language's roots, and the unlabelled ones, are its old TOC.
        roots = by_language(found, folder.locale, is_primary_locale(folder.locale, PRIMARY_LOCALE))[0]
        selector = _SELECTORS.get(engine, "body")
        chrome = _CHROME.get(engine, ())
        landings = _landings(roots, extracted)
        # Phase 58, step 8: a skin picture is the engine's chrome, judged as the engine
        # judges it -- by its path from its own output root.
        # Resolved, because `images` resolves each picture's path before asking.
        skin_roots = [root.resolve() for root in
                      (roots if engine is SourceEngine.FLARE else find_output_roots(extracted, engine))]

        def skin(path: Path) -> bool:
            owner = owning_root(path, skin_roots)
            return owner is not None and is_skin_path(path.relative_to(owner).parts, engine)
        drops = self.state.latest_counts(folder.slug, number, DROP_CODES) if self.state else {}
        old_urls = {to: url for url, to in live.origins(folder.path / "301.yml", _rooted_prefix(folder))}

        tops: dict[str, str] = {}

        def key_of(source: str) -> str:
            out = outmap[source]
            key = redirects.get(out, out)
            # Phase 60. A topic that opens its page is mapped to the page's own top
            # heading (`introduction.md#introduction`), and `toc.yml` lists the page
            # bare -- so every unmerged reframed page read as missing from the TOC.
            page, _, fragment = key.partition("#")
            if fragment and fragment == _top_anchor(folder.path / PurePosixPath(page), tops):
                return page
            return key

        # A1-A3: every converted topic against the page it became.
        rows: dict[str, dict[str, str]] = {}
        unfiled = 0
        for source in sorted(outmap):
            key = key_of(source)
            page = key.partition("#")[0]
            old_url = next((old_urls[k] for k in (key, page, redirects.get(outmap[source], ""), outmap[source])
                            if k in old_urls), "")
            row = _row(folder, number, source, key, old_url)
            rows[source] = row
            if page.startswith(UNFILED):
                unfiled += 1
                row["skip_reason"] = "TOC_ORPHAN: kept under unfiled/, in no menu"
                continue
            md_path = folder.path / PurePosixPath(page)
            if not md_path.is_file():
                self._record(result, "VERIFY_TOPIC_MISSING", folder, page,
                             f"{source} -> {key}: no published page{_counts(drops)}")
                row["published_status"] = "missing locally"
                continue
            self._compare(result, folder, extracted / PurePosixPath(source), md_path, page, selector,
                          chrome, landing=source in landings, row=row, skin=skin)
        if unfiled:
            self._record(result, "VERIFY_TOPIC_UNFILED", folder, "", f"{unfiled} topic(s) under unfiled/",
                         count=unfiled)

        # A1 for topics only the old TOC names, and A5 -- every engine with a reader
        # (Phase 58, step 8).
        markers: dict[str, dict[str, str]] = {}

        def bookmark(key: str, anchor: str) -> str:
            return _bookmark(folder.path, key, anchor, markers, tops)

        old = None
        if engine is SourceEngine.FLARE and roots:
            old = old_toc.flare(roots, extracted, outmap, key_of, bookmark)
        elif engine in old_toc.READERS:
            own = by_language(find_output_roots(extracted, engine), folder.locale,
                              is_primary_locale(folder.locale, PRIMARY_LOCALE))[0]
            old = old_toc.READERS[engine](own, extracted, outmap, key_of, bookmark)
        if old is None:
            self._record(result, "VERIFY_TOC_UNCHECKED", folder, "",
                         f"engine {engine}: no old-TOC reader in verify yet")
        else:
            for part in old.unchecked:
                self._record(result, "VERIFY_TOC_UNCHECKED", folder, "", part)
            for source, title in old.unconverted:
                self._record(result, "VERIFY_TOPIC_MISSING", folder, source,
                             f"old TOC entry {title!r} ({source}) was not converted{_counts(drops)}")
            new_tree = _toc_tree(folder.path / "toc.yml")
            if new_tree is not None and old.tree.children:
                skip = {k for k in (key_of(s) for s in outmap) if k.startswith(UNFILED)}
                lost, listed = _unfiled_pages(old.tree)
                if lost * 2 > listed:
                    self._record(result, "VERIFY_TOC_LOST", folder, "",
                                 f"{lost} of the {listed} pages the old TOC lists are under unfiled/, "
                                 f"in no menu: the version's menu was lost{_counts(drops)}")
                compared = by_page(tail_moved(old.tree, new_tree, _TAIL_RULES.get(engine, ())), new_tree, skip)
                codes = {"missing": "VERIFY_TOC_ENTRY_MISSING", "moved": "VERIFY_TOC_MOVED",
                         "order": "VERIFY_TOC_ORDER", "title": "VERIFY_TOC_TITLE_CHANGED"}
                for issue in compared.issues:
                    self._record(result, codes[issue.kind], folder, issue.key, issue.detail)
                _mark_toc(rows.values(), compared)

        # Phase 60: both 301 maps, every run; a sample of their rows followed.
        host = self.base_url or self.base_urls.get(product.bu, "")
        changed = self._choose_refresh(result, folder, number, host)
        self._redirect_maps(result, folder, number, outmap, key_of, extracted, selector, chrome, host)

        # B: staging, against the product's own business unit's site.
        if self.fetcher is not None and host:
            self._published(result, folder, rows, host, changed)
            result.scope += "+staging"

        # C: a sample of the live site.
        if self.fetcher is not None and self.live_sample > 0:
            self._live(result, folder, extracted, outmap, key_of, selector, chrome)
            result.scope += "+live"

        for row in rows.values():
            hits = result.on_page.get(row["new_path"].partition("#")[0], [])
            row["findings"] = " ".join(sorted({code for code, _ in hits}))
            row["triage"] = " ".join(sorted({label for _, label in hits if label}))
        result.rows = list(rows.values())
        # Phase 66: the documents beside the help, which `sync` publishes for the
        # primary language only.
        if is_primary_locale(folder.locale, PRIMARY_LOCALE):
            result.rows += self._documents(result, folder, product, number)
        result.commit = _commit(folder.path)
        return result

    def documents(self, folder: VersionFolder) -> VersionResult:
        """A PDF-only version (Phase 66): only its documents to check."""
        result = VersionResult(folder)
        product = self.catalog.products.get(folder.slug)
        number = _number(product, folder.segment)
        if product is None or number is None:
            result.skipped = "not in the catalog"
            return result
        result.version = number
        if not self.cfg.extract_path(product.bu, product.family, folder.slug, number).is_dir():
            result.skipped = "extracted package not on disk"
            return result
        result.rows = self._documents(result, folder, product, number)
        result.commit = _commit(folder.path)
        return result

    def _documents(self, result: VersionResult, folder: VersionFolder, product, number: str) -> list[dict[str, str]]:
        """The package's documents, published as shipped (Phase 66); one row per file.

        The expected set is what `sync` would place, from its own router and
        de-duplication, so the two cannot disagree on a name. Each document must be
        in its doc-class folder with the package's bytes and linked from `index.md`;
        nothing else may be there but the files `sync` renders. `folder` is any of
        the version's published folders: the doc-class folders are its siblings.
        """
        tree = self.cfg.extract_path(product.bu, product.family, folder.slug, number)
        metadata = self.state.get_version_metadata(folder.slug, number) if self.state else {}
        content = content_root.of(tree, metadata.get(content_root.METADATA_KEY))
        grouped = document_index.group(router.route_version(content, product.versions[number].engine))

        rows: list[dict[str, str]] = []
        for doc_class in router.DOCUMENT_DOC_CLASSES:
            place = VersionFolder(folder.path.parent.parent / doc_class / folder.segment, folder.tree,
                                  folder.locale, folder.slug, doc_class, folder.segment, folder.name)
            expected = grouped.get(doc_class, [])
            if not expected and not place.path.is_dir():
                continue
            listed = _index_links(place.path / "index.md")
            names = {item.path.name for item in expected}
            here: list[dict[str, str]] = []
            for item in expected:
                name = item.path.name
                row = _row(place, number, item.path.relative_to(tree).as_posix(), f"{doc_class}/{name}", "")
                published = place.path / name
                if not published.is_file():
                    self._record(result, "VERIFY_DOCUMENT_MISSING", place, name,
                                 f"{name}: shipped in the package, not in the published folder")
                    row["published_status"] = "missing locally"
                elif not filecmp.cmp(item.path, published, shallow=False):
                    self._record(result, "VERIFY_DOCUMENT_CHANGED", place, name,
                                 f"{name}: published bytes differ from the package's")
                    row["published_status"] = "changed"
                else:
                    row["published_status"] = "ok"
                    if name not in listed:
                        self._record(result, "VERIFY_DOCUMENT_UNLISTED", place, name,
                                     f"{name}: not linked from index.md")
                here.append(row)
            extra = sorted(p.name for p in place.path.iterdir()
                           if p.is_file() and p.name not in names and p.name not in distributor.RENDERED) \
                if place.path.is_dir() else []
            for name in extra:
                self._record(result, "VERIFY_DOCUMENT_EXTRA", place, name,
                             f"{name}: in the published folder, but sync would not place it here")
                here.append(_row(place, number, "", f"{doc_class}/{name}", "") | {"published_status": "extra"})
            # `on_page` is keyed by filename, and one name can be in two doc-classes
            # (a release note moved between them), so each class takes its own now.
            for row in here:
                hits = result.on_page.pop(row["new_path"].partition("/")[2], [])
                row["findings"] = " ".join(sorted({code for code, _ in hits}))
                row["triage"] = " ".join(sorted({label for _, label in hits if label}))
            rows += here
        return rows

    def _compare(self, result, folder, source: Path, md_path: Path, page: str, selector: str,
                 chrome: tuple[str, ...], landing: bool, row: dict[str, str], skin=None) -> None:
        try:
            html = source.read_text(encoding="utf-8", errors="replace")
            markdown = md_path.read_text(encoding="utf-8")
        except OSError as exc:
            self._record(result, "VERIFY_TOPIC_MISSING", folder, page, f"could not read: {exc}")
            return
        soup = BeautifulSoup(html, "html.parser")
        container = soup.select_one(selector) or soup.body or soup
        for css in (*chrome, *(LANDING_CHROME if landing else ())):
            for tag in container.select(css):
                tag.decompose()
        found = pictures.html_images(container, source, skin)
        old = texts.Text(texts.html_blocks(container))
        if landing:
            old = texts.cut_at(old, _PORTAL)
        cover = texts.coverage(old, texts.markdown_text(markdown))
        row["text_percent"] = f"{cover.percent}"
        row["missing_sentences_count"] = str(len(cover.missing))
        row["missing_sentences"] = " | ".join(cover.missing)
        if cover.missing:
            self._record(result, "VERIFY_TEXT_DROPPED", folder, page,
                         f"{len(cover.missing)} sentence(s) missing, e.g. {_quote(cover.missing)}")

        new = pictures.markdown_images(markdown, md_path)
        gone = pictures.missing(found, new)
        row["images_expected"] = str(len(found.pictures))
        row["images_found"] = str(len(found.pictures) - len(gone))
        for picture in gone:
            self._record(result, "VERIFY_IMAGE_MISSING", folder, page, f"{picture.src} not on the page")
        for picture in pictures.broken(new):
            self._record(result, "VERIFY_IMAGE_MISSING", folder, page, f"{picture.src} not in the tree")

    def _choose_refresh(self, result: VersionResult, folder: VersionFolder, number: str,
                        host: str) -> set[str] | None:
        """Phase 95: set the fetcher's rule for this version; the changed files, or None.

        Without `refresh_rebuilt` the run's own `--refresh` stands. With it, the landing
        page is fetched fresh and its "Last published" day compared with the day the
        cache last stored it: rebuilt on or after that day (or no date, or nothing
        cached) means fetch again, otherwise the cache. With `changed_only` too, a
        rebuilt version fetches again only the files changed since its last check.
        """
        if self.fetcher is None or not self.refresh_rebuilt:
            return None  # the run's own `--refresh` stands
        self.fetcher.refresh = False  # the run's rule with --refresh-rebuilt, until decided
        toc = _toc_tree(folder.path / "toc.yml")
        if toc is None or not host:
            return None
        rebuilt, why = True, "not served"
        for url in published.entry_urls(host, folder.locale, folder.folder_name, folder.doc_class,
                                        folder.segment, toc):
            before = self.fetcher.cached_at(url)
            got = self.fetcher.get(url, fresh=True)
            if not (got.ok and published.is_page(got.text, url)):
                continue
            day = published.last_published(got.text)
            if before is None:
                why = "nothing cached"
            elif day is None:
                why = "no Last published date"
            else:
                cached = datetime.date.fromtimestamp(before)
                rebuilt = day >= cached
                why = f"published {day}, cached {cached}"
                # "Last published" is per page: a fix to one page can leave the landing
                # page's day alone. A commit to the folder since the cache (less the days a
                # staging build can lag) means fetch again too.
                committed = _last_commit_time(folder.path)
                if not rebuilt and committed is not None and committed >= before - BUILD_LAG_SECONDS:
                    rebuilt = True
                    why = f"committed {datetime.date.fromtimestamp(committed)}, cached {cached}"
            break
        self.fetcher.refresh = rebuilt
        if not rebuilt:
            result.fetch_note = f"from cache ({why})"
            return None
        if self.changed_only:
            changed = self._changed_since_check(folder, number)
            if changed is not None:
                result.fetch_note = f"{len(changed)} changed file(s) fetched again ({why})"
                return changed
        result.fetch_note = f"fetched again ({why})"
        return None

    def _changed_since_check(self, folder: VersionFolder, number: str) -> set[str] | None:
        """Folder-relative files changed in git since this version's last check, or None
        when there is no recorded commit to compare with."""
        last = (self.state.verify_latest().get((folder.slug, number)) or {}) if self.state else {}
        commit = str(last.get("commit_id") or "")
        same = last.get("target") and Path(str(last["target"])).resolve() == folder.path.resolve()
        if not commit or not same:
            return None
        try:
            done = subprocess.run(["git", "-C", str(folder.path), "diff", "--name-only", "--relative",
                                   f"{commit}..HEAD", "--", "."], capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
        if done.returncode != 0:
            return None
        return {line.strip() for line in done.stdout.splitlines() if line.strip()}

    def _published(self, result: VersionResult, folder: VersionFolder, rows, host: str,
                   changed: set[str] | None = None) -> None:
        toc = _toc_tree(folder.path / "toc.yml")
        if toc is None:
            return
        urls = published.entry_urls(host, folder.locale, folder.folder_name, folder.doc_class,
                                    folder.segment, toc)
        checked = published.check(self.fetcher, urls, toc, folder.path, changed=changed)
        if not checked.reachable:
            if checked.refused:  # Phase 85: staging turned us away; nothing was compared
                self._record(result, "VERIFY_PUBLISHED_PAGE_REFUSED", folder, "",
                             f"menu page refused at {' or '.join(urls)}: version not compared")
                for row in rows.values():
                    row["published_status"] = row["published_status"] or "not checked (refused)"
                return
            self._record(result, "VERIFY_PUBLISHED_PAGE_MISSING", folder, "",
                         f"no menu served at {' or '.join(urls)}")
            for row in rows.values():
                row["published_status"] = row["published_status"] or "version not served"
            return
        codes = {"missing": "VERIFY_PUBLISHED_TOC_ENTRY_MISSING", "moved": "VERIFY_PUBLISHED_TOC_MOVED",
                 "order": "VERIFY_PUBLISHED_TOC_ORDER", "title": "VERIFY_PUBLISHED_TOC_TITLE_CHANGED"}
        for issue in checked.menu.issues if checked.menu else []:
            self._record(result, codes[issue.kind], folder, issue.key, issue.detail)
        for page, check in checked.pages.items():
            if check.status == "missing":
                self._record(result, "VERIFY_PUBLISHED_PAGE_MISSING", folder, page, f"{check.url} is not served")
            elif check.status == "refused":
                self._record(result, "VERIFY_PUBLISHED_PAGE_REFUSED", folder, page,
                             f"{check.url} refused by staging: not checked")
            for detail in check.refused_images:
                self._record(result, "VERIFY_PUBLISHED_PAGE_REFUSED", folder, page,
                             f"picture refused by staging, not checked: {detail}")
            if check.missing:
                self._record(result, "VERIFY_PUBLISHED_TEXT_DIFF", folder, page,
                             f"{len(check.missing)} sentence(s) not served, e.g. {_quote(check.missing)}")
            if check.callouts:
                self._record(result, "VERIFY_PUBLISHED_CALLOUT_UNRENDERED", folder, page,
                             f"{check.callouts} note(s) shown with no label", count=check.callouts)
            for detail in check.broken_images:
                self._record(result, "VERIFY_PUBLISHED_IMAGE_BROKEN", folder, page, detail)
            for rel in check.alt_dropped:
                self._record(result, "VERIFY_PUBLISHED_ALT_DROPPED", folder, page, f"{rel}: alt text not served")
        self._anchors(result, folder, toc, checked)
        for row in rows.values():
            check = checked.pages.get(row["new_path"].partition("#")[0])
            if check is not None:
                row["staging_url"] = check.url
                row["published_status"] = check.status if check.status != "ok" else (
                    "ok" if not check.missing else f"text {check.text_percent}%")

    def _anchors(self, result: VersionResult, folder: VersionFolder, toc, checked) -> None:
        """Every link target into a served page, against the page's heading ids."""
        served = {page for page, check in checked.pages.items() if check.status == "ok"}
        redirects = live.origins(folder.path / "301.yml", _rooted_prefix(folder))
        targets = anchors.gather(toc, redirects, folder.path, served)
        for target in targets.values():
            anchors.classify(target, checked.pages[target.page])
            if target.outcome == "differs":
                self._record(result, "VERIFY_PUBLISHED_ANCHOR_DIFFERS", folder, target.key,
                             f"served as #{target.served_id} ({anchors.sources(target)})")
            elif target.outcome == "missing":
                self._record(result, "VERIFY_PUBLISHED_ANCHOR_MISSING", folder, target.key,
                             f"no heading on the served page ({anchors.sources(target)})")
        result.anchor_targets = list(targets.values())
        result.staging_urls = {page: check.url for page, check in checked.pages.items() if check.url}

    def _redirect_maps(self, result, folder, number: str, outmap, key_of, extracted: Path, selector: str,
                       chrome: tuple[str, ...], host: str) -> None:
        pages = origins.page_list(self.cfg.cache_dir, folder.slug, number)
        pages = origins.for_locale(pages, folder.locale, is_primary_locale(folder.locale, PRIMARY_LOCALE))
        ctx = redirect_maps.Context(
            folder=folder.path, locale=folder.locale, slug=folder.folder_name, doc_class=folder.doc_class,
            segment=folder.segment, base=self.cfg.publish_base_url(), pages=pages,
            sources={source: key_of(source) for source in outmap}, extracted=extracted,
            selector=selector, chrome=chrome)
        checked = redirect_maps.check(ctx, self.redirect_sample, self.seed, self.fetcher, host)
        for issue in checked.issues:
            self._record(result, issue.code, folder, issue.path, issue.message, count=issue.count)

    def _live(self, result, folder, extracted: Path, outmap, key_of, selector: str,
              chrome: tuple[str, ...]) -> None:
        # The topic the live URL names, by its exact `page.md#anchor` first (Phase 58,
        # step 8): a merged page holds many topics, and taking any of them compared
        # the live page with a different topic and read every sentence as drift. A
        # bare page falls back to the topic that opens it, whose key is the page.
        by_key: dict[str, str] = {}
        for source in outmap:
            by_key.setdefault(key_of(source), source)
        uncheckable = 0

        def one(pair: tuple[str, str]) -> live.LiveCheck:
            url, to = pair
            source = by_key.get(to) or by_key.get(to.partition("#")[0])
            local = None
            if source is not None:
                try:
                    local = texts.html_text((extracted / PurePosixPath(source)).read_text(
                        encoding="utf-8", errors="replace"), selector, chrome)
                except OSError:
                    local = None
            return live.check(self.fetcher, url, local, selector, chrome)

        picked = live.sample(live.origins(folder.path / "301.yml", _rooted_prefix(folder)), self.live_sample)
        # On the fetcher's threads; recorded in sample order, as one thread would.
        for (url, to), checked in zip(picked, fan_out(self.fetcher, one, picked), strict=True):
            if checked.status == "uncheckable":
                uncheckable += 1
            elif checked.status == "drift":
                self._record(result, "VERIFY_LIVE_DRIFT", folder, to,
                             f"{url}: {len(checked.missing)} sentence(s) not in the downloaded copy, "
                             f"e.g. {_quote(checked.missing)}")
        if uncheckable:
            self._record(result, "VERIFY_LIVE_UNCHECKABLE", folder, "",
                         f"{uncheckable} sampled page(s) answered with sign-in or an error", count=uncheckable)

    def _record(self, result: VersionResult, code: str, folder: VersionFolder, path: str,
                message: str, count: int = 1) -> None:
        version = result.version or folder.segment
        decided, note = triage.decide(self.triaged, self.repair_states, code, folder.slug, version, path)
        if note:
            message = f"{message} {note}"
        finding = self.findings.record(code, folder.slug, version,
                                       (folder.relative / path).as_posix() if path else folder.relative.as_posix(),
                                       message, count)
        result.codes[code] += count
        result.on_page.setdefault(path.partition("#")[0], []).append((code, decided.label if decided else ""))
        if finding.severity is Severity.NOTE:
            return
        if decided is not None:
            result.explained += 1
            result.logged += decided.decision == "logged"
        elif finding.severity is Severity.ERROR:
            result.errors += 1
        else:
            result.warnings += 1


# -- helpers ----------------------------------------------------------------------


def _version_folders(products) -> list[VersionFolder]:
    """Each product's online-help version folders, and one per PDF-only version (Phase 66).

    A version is PDF-only here when it has a document folder and no online-help
    folder for the same segment. Only the primary locale: `sync` publishes no
    documents to a `loc-` tree.
    """
    picked: list[VersionFolder] = []
    for entry in products:
        helps = {v.segment for v in entry.versions if v.doc_class == DOC_CLASS}
        picked += [v for v in entry.versions if v.doc_class == DOC_CLASS]
        if not is_primary_locale(entry.locale, PRIMARY_LOCALE):
            continue
        seen: set[str] = set()
        for v in entry.versions:
            if v.doc_class in router.DOCUMENT_DOC_CLASSES and v.segment not in helps | seen:
                seen.add(v.segment)
                picked.append(v)
    return picked


def _index_links(index: Path) -> set[str]:
    """The filenames `index.md` links, unquoted; empty when there is no index."""
    try:
        text = index.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {unquote(link) for link in _INDEX_LINK.findall(text)}


def _number(product, segment: str) -> str | None:
    """The catalog's version for a published segment (`9-3-8` -> `9.3.8`), or None."""
    return next((v for v in (product.versions if product else {}) if version_segment(v) == segment), None)


#: Phase 95: how long after a commit staging may still be building it.
BUILD_LAG_SECONDS = 2 * 24 * 3600


def _last_commit_time(path: Path) -> float | None:
    """When the folder last changed in git, on the checked-out branch or `origin/wip`
    (what staging builds), whichever is later; None outside git."""
    times = []
    for ref in ("HEAD", "origin/wip"):
        try:
            done = subprocess.run(["git", "-C", str(path), "log", "-1", "--format=%ct", ref, "--", "."],
                                  capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0 and done.stdout.strip().isdigit():
            times.append(float(done.stdout.strip()))
    return max(times) if times else None


def _commit(path: Path) -> str:
    """The last commit touching the published folder, or "" outside git (Phase 58)."""
    try:
        done = subprocess.run(["git", "-C", str(path), "log", "-1", "--format=%h", "--", "."],
                              capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return done.stdout.strip() if done.returncode == 0 else ""


def _row(folder: VersionFolder, number: str, source: str, key: str, old_url: str) -> dict[str, str]:
    row = dict.fromkeys(COLUMNS, "")
    row.update(slug=folder.slug, version=number, old_url=old_url, local_source=source, new_path=key)
    return row


def _top_anchor(md_path: Path, cache: dict[str, str]) -> str:
    """The anchor AEM gives the first heading of a published page, or ""."""
    key = md_path.as_posix()
    if key not in cache:
        try:
            text = md_path.read_text(encoding="utf-8")
        except OSError:
            text = ""
        cache[key] = next(iter(references.headings(text)), "")
    return cache[key]


def _redirects(reframed: Path) -> dict[str, str]:
    """`output path -> page.md#anchor` from a merge's `redirects.yml`; empty if unmerged."""
    rows = live.origins(reframed / "redirects.yml")
    return {src: dst for src, dst in rows}


def _landings(roots: list[Path], extracted: Path) -> set[str]:
    """Each Flare root's `DefaultUrl` page, as an `output_map` source path."""
    found: set[str] = set()
    for root_dir in roots:
        manifest = flare_toc.read_manifest(root_dir)
        if manifest is not None and manifest.default_url:
            found.add((root_dir.relative_to(extracted) / manifest.default_url).as_posix())
    return found


def _bookmark(folder: Path, key: str, anchor: str, cache: dict[str, dict[str, str]],
              tops: dict[str, str]) -> str:
    """An old bookmark entry as `toc.yml` writes it: the page's heading anchor.

    The converter points a TOC bookmark at the heading after its marker
    (`_retarget_fragments`), and the published page keeps the marker, so the same
    `marker_targets` read places it here. A key that already carries an anchor (a
    merged topic's section) is its own target; an anchor with no marker is kept
    as written, as the converter keeps it. A bookmark that lands on the page's own
    top heading is the page, listed bare in `toc.yml` -- the rule `key_of` applies
    to a merged topic's anchor (DOCOPS-366: Patterns 6.2.0, 12 missing, 38 moved).
    """
    if not anchor or "#" in key:
        return key
    if key not in cache:
        try:
            text = (folder / PurePosixPath(key)).read_text(encoding="utf-8")
        except OSError:
            text = ""
        cache[key] = fragments.marker_targets(text)
    placed = cache[key].get(unquote(anchor).lower()) or anchor
    if placed == _top_anchor(folder / PurePosixPath(key), tops):
        return key
    return f"{key}#{placed}"


def _toc_tree(path: Path) -> Node | None:
    """A published `toc.yml` as a tree keyed by `page.md` or `page.md#anchor`."""
    try:
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return None
    schema = schema_for(document)
    if schema is None:
        return None

    def convert(entries) -> list[Node]:
        return [Node(e.title, (f"{e.path.as_posix()}#{e.fragment}" if e.fragment else e.path.as_posix())
                     if e.path is not None else None, convert(e.children)) for e in entries]

    return root(convert(schema.parse(document)))


def _unfiled_pages(tree: Node) -> tuple[int, int]:
    """How many of the pages an old TOC lists sit under `unfiled/`, and of how many.

    An `unfiled/` page is a TOC orphan, so an old TOC entry opening one is skipped
    as a known drop (`NAV_NODE_DROPPED`, counted by the conversion). That holds for
    a few. When more than half the pages the old menu lists are there, the menu
    itself was lost, and the skip would leave only a note (DOCOPS-366: OData
    S/4HANA 6.4.0, SAP BTP 6.0.0, `toc.yml` down to Home and What's New).
    """
    pages = {key.partition("#")[0] for key in (node.key for node, _ in tree.walk()) if key}
    return sum(page.startswith(UNFILED) for page in pages), len(pages)


def _mark_toc(rows, compared) -> None:
    moved = {i.key for i in compared.of("moved")} | {i.key for i in compared.of("missing")}
    for row in rows:
        if row["skip_reason"]:
            continue
        row["toc_parent_matched"] = "no" if row["new_path"] in moved else "yes"
        row["toc_position_matched"] = row["toc_parent_matched"]


def _counts(drops: dict[str, int]) -> str:
    return "" if not drops else "; the conversion recorded " + ", ".join(f"{c} {n}" for c, n in drops.items())


def _quote(sentences: list[str]) -> str:
    shown = " | ".join(f'"{s[:140]}"' for s in sentences[:3])
    return shown + (f" and {len(sentences) - 3} more" if len(sentences) > 3 else "")


def _rooted_prefix(folder) -> str:
    """The version folder from the repo root -- how a published `301.yml` names pages (Phase 68)."""
    return rooted.folder_prefix(folder.locale, folder.folder_name, folder.doc_class, folder.segment)
