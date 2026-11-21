"""Does every link in a published version folder point at something?

`design.md` §8.4, measured. The checker is a pure function over one folder: it
takes a `VersionFolder` and a context and hands back findings, and it holds no
`CatalogManager`, no `StateStore` and no `FindingsRun` -- the driver records what
it returns. That is what makes it testable against a fixture directory in three
lines, and it is the separation `sync/` already keeps between `router.py` and
`distributor.py`.

Four rules decide what is a defect, and the sample tree of 2026-09-16 decided
three of them:

- **A reference whose raw first segment names a published tree is a host-less
  URL, and it resolves against the target root.** This is the highest-value rule
  in the phase. With `publish_base_url` empty -- the shipped state -- a rewritten
  API link is a tree-rooted path with no host (`architecture.md` §6.4.2), which
  `links.classify()` rightly calls RELATIVE. Resolve it against the citing page's
  own directory and you get `html/apiguide/en-us-…-resources/…`, which exists
  nowhere: **121 of the sample's 123 broken links were exactly that mistake.**
  The test has to run on the *raw* path, before `resolve()`, because afterwards
  the tree name is buried behind the page's directory and the rule cannot fire.
  Resolving rather than merely skipping is the bonus -- it catches help pointing
  into an API tree nobody synced, which nothing else in the tool would notice.
- **Resolution is case-sensitive, on every platform.** The target is published to
  Linux. A link differing from its file only in case resolves on the developer's
  Windows machine and 404s in production, which is precisely the defect class a
  linter is for. Where a case-insensitive match exists the message names the file
  that is actually there, so the fix is one rename rather than a search. Nothing
  asks the filesystem whether a path exists, because on Windows it folds case:
  a file inside the version folder is looked up in `FolderIndex`, and one
  elsewhere in the target (a tree-rooted link, a doc-class redirect) in
  `TargetPaths`, both built from directory listings (Phase 34, R11-04). Anchors
  are compared exactly too (R11-08): every heading slug is lower case and a
  browser matches a fragment case-sensitively, so `#Install` names nothing.
- **A missing file is an error; a missing anchor is a warning.** 1,626 of the
  sample's 14,055 fragments did not resolve -- 11.6% -- and an 11.6% rate cannot
  gate. They were still worth raising: spot-checks said these were anchors the
  conversion genuinely dropped rather than slug-algorithm disagreement, which
  made `ANCHOR_MISSING` the first measurement of a defect nobody had counted.
  The rate is 0.09% now (65 of about 68,900 page fragments in p35); what is
  left is fragments with no heading behind them, which convert reports as
  `FRAGMENT_UNPLACEABLE` and which only the source can fix, so it stays a
  warning (Phase 34, R11-03).
- **Absolute URLs are skipped and counted; only `--check-external` puts them on
  the wire.** 1,676 in the sample, and after §10.7 every link into an API
  reference on a configured host is one of these. An exit code that depends on the
  network is an exit code nobody trusts, so `LINK_EXTERNAL_DEAD` is a warning.

`api-references/` is not walked here at all -- see `driver.py`. It is copied
Javadoc, not this tool's output.
"""

import os
import posixpath
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from dataclasses import replace as dataclass_replace
from pathlib import Path, PurePosixPath

from docushift.reporting.findings import Finding
from docushift.sync.apirefs import API_REFERENCES
from docushift.transforms import links as refs
from docushift.utils.longpath import (
    PUBLISHED_PATH_LIMIT,
    long_path,
    published_length,
    walk_files,
)
from docushift.utils.naming import is_unfiled
from docushift.validation import committed as committed_paths
from docushift.validation import references
from docushift.validation.tree import VersionFolder

# Only a Markdown target can have its anchors computed. A fragment onto a `.html`
# in a copied API tree is not this tool's output and is not read.
_ANCHORED = (".md",)

# An `<a id>` or `<a name>` whose value runs onto the next line (DOCOPS-343).
# EMS's Flare caption bookmarks named after a whole table did, and AEM drops the
# rest of the page after one. `anchor_marker` writes none now; this is the check.
_SPLIT_ID = re.compile(r'<a\b[^>]*?\b(?:id|name)\s*=\s*"[^"\n]*\n', re.IGNORECASE)


def anchor_miss(fragment: str, anchors: set[str]) -> str | None:
    """`None` when `fragment` names an anchor; otherwise what to add to the message.

    Exact, never folded (R11-08). A fragment that matches only once lower-cased
    is still a miss -- the browser will not find it -- but the message names the
    anchor that is there, the way a case-only file miss names the file.
    """
    if fragment in anchors:
        return None
    if fragment.lower() in anchors:
        return f"; it differs only in case from #{fragment.lower()}"
    return ""


class TargetPaths:
    """Paths anywhere under the target root, resolved by exact-case listing.

    Phase 34 (R11-04). A tree-rooted link and a doc-class redirect name a file
    outside the version folder, so `FolderIndex` cannot answer for them, and the
    `exists()` that did folds case on Windows: `Index.html` satisfied a link to
    `index.html` that 404s on the host. This walks the path one component at a
    time through cached directory listings instead, so the answer is the same on
    every platform, and a case-only near miss can name the file that is there.
    Listings go through `long_path`, because a Javadoc page under a long target
    root is past 260 characters (R11-09).
    """

    def __init__(self, target: Path) -> None:
        self.target = target
        # Directory (exact case, relative to the target) -> its entries, and the
        # same entries keyed lower-case. `None` for a directory that is not there.
        self._listings: dict[str, tuple[set[str], dict[str, str]] | None] = {}
        self._anchors: dict[str, set[str]] = {}

    def _listing(self, directory: str) -> tuple[set[str], dict[str, str]] | None:
        if directory not in self._listings:
            try:
                names = os.listdir(long_path(self.target / directory))
            except OSError:
                self._listings[directory] = None
            else:
                folded: dict[str, str] = {}
                for name in sorted(names):
                    folded.setdefault(name.lower(), name)
                self._listings[directory] = (set(names), folded)
        return self._listings[directory]

    def actual(self, relative: str) -> str | None:
        """The path as it is spelled on disk, or `None` when nothing is there.

        Equal to `relative`, normalized, when it resolves exactly; differing only
        in case when that is the only way it resolves.
        """
        normal = posixpath.normpath(relative)
        if normal.startswith("..") or normal in (".", ""):
            return None
        current = ""
        for part in normal.split("/"):
            listing = self._listing(current or ".")
            if listing is None:
                return None
            names, folded = listing
            found = part if part in names else folded.get(part.lower())
            if found is None:
                return None
            current = f"{current}/{found}" if current else found
        return current

    def anchors(self, relative: str) -> set[str]:
        cached = self._anchors.get(relative)
        if cached is None:
            try:
                text = long_path(self.target / relative).read_text(
                    encoding="utf-8", errors="replace")
            except OSError:  # pragma: no cover - resolved a moment ago
                text = ""
            cached = references.anchors(text)
            self._anchors[relative] = cached
        return cached


@dataclass
class LinkContext:
    """Everything the checker needs that is not the folder itself."""

    target: Path
    # Top-level directory names in `--target-dir`. A raw reference starting with
    # one of these is a host-less published URL (§6.4.2).
    trees: set[str] = field(default_factory=set)
    # Absolute URLs seen this run, deduplicated. Populated whether or not
    # `--check-external` is set, because the count is worth reporting either way
    # and the set is what the flag would work through.
    external: set[str] = field(default_factory=set)
    # Case-exact lookups outside the version folder, shared by the whole run so
    # each directory is listed once (R11-04).
    paths: TargetPaths | None = None
    # Phase 83: each repo's index, listed once per run; `None` for a tree not in git.
    committed: dict[str, "committed_paths.Committed | None"] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.paths is None:
            self.paths = TargetPaths(self.target)


@dataclass
class LinkReport:
    """One folder's findings, plus the counts a run report prints."""

    findings: list[Finding] = field(default_factory=list)
    files: int = 0
    references: int = 0
    html: int = 0
    absolute: int = 0
    tree_rooted: int = 0
    fragments: int = 0
    anchors_matched: int = 0

    def extend(self, other: "LinkReport") -> None:
        self.findings.extend(other.findings)
        for name in ("files", "references", "html", "absolute", "tree_rooted",
                     "fragments", "anchors_matched"):
            setattr(self, name, getattr(self, name) + getattr(other, name))


class FolderIndex:
    """One version folder's files, read once.

    Three indexes over one walk, because the checker asks three questions of
    every reference and re-walking for each would turn an 84-second run into a
    three-hour one. The anchor cache is the same bargain one level down: a page
    cited by two hundred siblings is parsed once.

    `walk_files`, not `rglob`: since Phase 29 the merged folders mirror the TOC,
    and `rglob` reaches each directory through the unprefixed spelling, so on
    Windows it **omits an over-limit file silently**. The index then does not
    hold a page that is really there and every reference to it is reported
    broken -- 263 `LINK_BROKEN` on the first run after the folders deepened.
    """

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.present: set[str] = set()
        self._folded: dict[str, str] = {}
        self._anchors: dict[str, set[str]] = {}
        self._headings: dict[str, dict[str, tuple[int, str]]] = {}
        for relative_path, _path in walk_files(folder):
            relative = relative_path.as_posix()
            self.present.add(relative)
            # First writer wins. Two files differing only in case cannot both
            # exist on Windows, and on Linux either one proves the reference
            # is resolvable in *some* casing, which is all this index claims.
            self._folded.setdefault(relative.lower(), relative)

    def actual_case(self, relative: str) -> str | None:
        """The file that is there, when only its casing differs. `None` otherwise."""
        return self._folded.get(relative.lower())

    def missing(self, relative: str) -> str | None:
        """`None` when `relative` is in the folder; otherwise why not, for the message.

        The one resolve-in-this-folder answer the `toc.yml`, redirect and
        `csh.yml` checks share (Phase 34, R11-14): four copies had drifted, one
        losing the case-only hint the others give.
        """
        if relative in self.present:
            return None
        actual = self.actual_case(relative)
        return f"differs only in case from {actual}" if actual else "is not in this version folder"

    def anchors(self, relative: str) -> set[str]:
        cached = self._anchors.get(relative)
        if cached is None:
            cached = set(self.headings(relative))
            self._anchors[relative] = cached
        return cached

    def headings(self, relative: str) -> dict[str, tuple[int, str]]:
        """`references.headings` for one file, parsed once (R11-02)."""
        cached = self._headings.get(relative)
        if cached is None:
            try:
                text = long_path(self.folder / relative).read_text(
                    encoding="utf-8", errors="replace")
            except OSError:  # pragma: no cover - the file was just listed
                text = ""
            cached = references.headings(text)
            self._headings[relative] = cached
        return cached


def check(
    folder: VersionFolder,
    context: LinkContext,
    index: FolderIndex | None = None,
) -> LinkReport:
    """Every Markdown file in one version folder, checked against what is there."""
    index = index if index is not None else FolderIndex(folder.path)
    report = LinkReport()
    for relative, path in sorted(walk_files(folder.path)):
        if path.suffix.lower() != ".md":
            continue
        # The relative half comes from the walk rather than from
        # `path.relative_to(folder.path)`: `walk_files` returns the absolute
        # path *prefixed*, which is the only spelling an over-limit file can be
        # opened by, and which `relative_to` an unprefixed root cannot subtract.
        report.extend(_check_file(folder, context, index, relative, path))
    return report


def _check_file(
    folder: VersionFolder, context: LinkContext, index: FolderIndex,
    relative_path: PurePosixPath, path: Path,
) -> LinkReport:
    report = LinkReport(files=1)
    relative = relative_path.as_posix()
    base = PurePosixPath(relative).parent
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:  # pragma: no cover
        return report

    def issue(code: str, line: int, message: str) -> None:
        report.findings.append(
            Finding(
                code,
                slug=folder.slug,
                version=folder.segment,
                # From the walk's relative half, not from the prefixed absolute
                # path: the long-path prefix in a report is this tool's plumbing
                # rather than the reader's path.
                path=f"{(folder.relative / relative_path).as_posix()}:{line}",
                message=message,
            )
        )

    for match in _SPLIT_ID.finditer(references.mask_code(text)):
        issue("ANCHOR_ID_SPLIT", text.count("\n", 0, match.start()) + 1,
              "an <a id> whose value spans lines; AEM drops the page after it")

    for reference in references.references(text):
        report.references += 1
        report.html += reference.syntax == "html"
        classified = refs.classify(reference.raw)

        if classified.kind is refs.ReferenceKind.EMPTY:
            continue
        if classified.kind is refs.ReferenceKind.ABSOLUTE:
            report.absolute += 1
            context.external.add(reference.raw.strip())
            continue
        if classified.kind is refs.ReferenceKind.ROOTED:
            served = _served_resources(context, reference.raw.strip())
            if served is not None:
                report.tree_rooted += 1
                _check_tree_rooted(context, served, reference.line, report, issue)
                continue
            # `/foo/bar` cannot be resolved inside an output root and
            # `transforms/links.py` already treats it as external. Counted with
            # the absolute ones so the report's arithmetic closes.
            report.absolute += 1
            continue
        if classified.kind is refs.ReferenceKind.FRAGMENT:
            report.fragments += 1
            miss = anchor_miss(classified.fragment, index.anchors(relative))
            if miss is None:
                report.anchors_matched += 1
                twin = _nearer_twin(index.headings(relative), classified.fragment,
                                    reference.line)
                if twin is not None:
                    issue("ANCHOR_WRONG_HEADING", reference.line, twin)
            else:
                issue(
                    "ANCHOR_MISSING",
                    reference.line,
                    f"#{classified.fragment} is not an anchor in this page{miss}",
                )
            continue

        head = PurePosixPath(classified.path).parts[0] if classified.path else ""
        if head in context.trees:
            report.tree_rooted += 1
            _check_tree_rooted(context, classified, reference.line, report, issue)
            continue

        resolved = refs.resolve(base, classified.path)
        if refs.escapes(resolved):
            issue(
                "LINK_BROKEN",
                reference.line,
                f"{reference.raw} climbs out of the published version folder",
            )
            continue

        target = str(resolved)
        if target not in index.present:
            actual = index.actual_case(target)
            if actual is not None:
                issue(
                    "LINK_BROKEN",
                    reference.line,
                    f"{target} differs only in case from {actual}, which will 404 on Linux",
                )
            else:
                issue("LINK_BROKEN", reference.line, f"{target} is not in this version folder")
            continue

        # Resolves on disk and breaks on AEM, which does not publish `unfiled/`
        # (Phase 43). `unfiled/inbound-links.csv` lists the same links.
        if is_unfiled(target) and not is_unfiled(relative):
            issue("LINK_TO_UNFILED", reference.line,
                  f"{target} is an orphan topic under unfiled/, which AEM does not publish")

        if classified.fragment:
            report.fragments += 1
            if PurePosixPath(target).suffix.lower() not in _ANCHORED:
                continue
            miss = anchor_miss(classified.fragment, index.anchors(target))
            if miss is None:
                report.anchors_matched += 1
            else:
                issue(
                    "ANCHOR_MISSING",
                    reference.line,
                    f"#{classified.fragment} is not an anchor in {target}{miss}",
                )
    return report


def _nearer_twin(
    headings: dict[str, tuple[int, str]], fragment: str, line: int
) -> str | None:
    """Why a same-page `#fragment` lands on an earlier topic's heading, or `None`.

    Phase 34 (R11-02), and R9-01's defect: a merged page renumbers a repeated
    heading (`import`, `import-1`), and a `#import` written in the second topic
    still resolves, to the first. The rule is the reviewer's, which flagged
    exactly R9-01's three EMS links over p35's 13,608 pages: a heading with the
    *same title* as the target, renumbered, sits between the target and the
    link. "Same title" is compared on the slug before renumbering, so a heading
    that is really called "Step 1" is not a twin of "Step". A link above the
    duplicate (12 of the looser rule's 15 hits) is left alone: the first heading
    is the nearest one, and that is where every reader expects to land.

    Same-page only. A cross-page fragment has no position to compare with, and
    the cross-topic case (R9-02) needs the source anchor map, which the
    published tree does not carry.
    """
    target_line, title = headings[fragment]
    twins = sorted(
        (twin_line, anchor) for anchor, (twin_line, base) in headings.items()
        if base == title and anchor != fragment and target_line < twin_line < line
    )
    if not twins:
        return None
    twin_line, anchor = twins[-1]
    return (f"#{fragment} lands on the heading at line {target_line}, an earlier topic's; "
            f"the same heading nearer this link is #{anchor} (line {twin_line})")


_SERVED = re.compile(r"/(?P<country>[a-z]{2})/(?P<language>[a-z]{2})/(?P<slug>[^/?#]+)/resources/(?P<rest>.*)")


def _served_resources(context: LinkContext, raw: str) -> "refs.Reference | None":
    """A site-rooted link into a `-resources` tree, as that tree's path (Phase 93).

    `/us/en/<product>/resources/<rest>` is served from `<x>-resources/en-us/<product>/<rest>`
    (`apirefs.published_url`). The tree is the `-resources` tree in this target that
    holds `en-us/<product>`; with none, the first one is named, so the link is reported
    as broken rather than skipped. `None` for any other rooted link (counted as before).
    """
    match = _SERVED.match(raw)
    if match is None:
        return None
    relative = refs.classify(raw[1:])
    if relative.kind is not refs.ReferenceKind.RELATIVE:
        return None
    rest = relative.path.split("/", 4)[4] if relative.path.count("/") >= 4 else ""
    inner = f"{match['language']}-{match['country']}/{match['slug']}"
    trees = sorted(tree for tree in context.trees if tree.endswith("-resources"))
    assert context.paths is not None
    tree = next((t for t in trees if context.paths.actual(f"{t}/{inner}") is not None),
                trees[0] if trees else "-resources")
    return dataclass_replace(relative, path=f"{tree}/{inner}/{rest}")


def _check_tree_rooted(
    context: LinkContext, classified: refs.Reference, line: int, report: LinkReport,
    issue: Callable[[str, int, str], None],
) -> None:
    """A host-less published URL, resolved against the target root, case-exactly.

    Its fragment is checked too when it names a page (R11-04): 300 of p35's 820
    tree-rooted links carry one, and none used to be looked at.
    """
    assert context.paths is not None
    actual = context.paths.actual(classified.path)
    if actual is None:
        issue("LINK_BROKEN", line,
              f"{classified.path} names a published tree this target does not hold")
        return
    if actual != posixpath.normpath(classified.path):
        issue("LINK_BROKEN", line,
              f"{classified.path} differs only in case from {actual}, which will 404 on Linux")
        return
    if not classified.fragment:
        return
    report.fragments += 1
    if PurePosixPath(actual).suffix.lower() not in _ANCHORED:
        return
    miss = anchor_miss(classified.fragment, context.paths.anchors(actual))
    if miss is None:
        report.anchors_matched += 1
    else:
        issue("ANCHOR_MISSING", line,
              f"#{classified.fragment} is not an anchor in {actual}{miss}")


# -- the committed tree (Phase 83) ------------------------------------------------


def _held(context: LinkContext, tree: str) -> "committed_paths.Committed | None":
    if tree not in context.committed:
        repo = context.target / tree
        context.committed[tree] = (committed_paths.Committed(committed_paths.listing(repo))
                                   if (repo / ".git").exists() else None)
    return context.committed[tree]


def check_committed(folder: VersionFolder, context: LinkContext, index: FolderIndex) -> list[Finding]:
    """`LINK_CASE_UNCOMMITTED`: a target on disk in its exact case, in git only in another.

    Phase 83 (DOCOPS-374). `check` resolves against the disk's exact listing, which
    is right on disk and wrong in git: with `core.ignorecase=true` the index keeps
    `Resources/` while the disk and the link say `resources/`, and AEM serves the
    index's. Asked of `git ls-files`, so only when the tree is a git work tree.
    A folder whose every file is in the index in its disk case cannot hold such a
    link to itself, so it is skipped without reading a page; the rest read every
    page body link, `toc.yml` row and `301.yml` target, as R004's census does.
    """
    held = _held(context, folder.tree)
    if held is None:
        return []
    assert context.paths is not None
    base = PurePosixPath(*folder.relative.parts[1:]).as_posix()
    if not any(held.respelled(f"{base}/{relative}") for relative in index.present):
        return []
    findings: list[Finding] = []
    for relative in sorted(index.present):
        file = f"{base}/{relative}"
        if committed_paths.kind_of(file) is None:
            continue
        try:
            text = long_path(folder.path / relative).read_text(encoding="utf-8", errors="replace")
        except OSError:  # pragma: no cover - the file was just listed
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for target in committed_paths.targets(file, number, line):
                real = held.case_only(target.resolved)
                if real is None:
                    continue
                on_disk = f"{folder.tree}/{target.resolved}"
                if context.paths.actual(on_disk) != on_disk:
                    continue  # LINK_BROKEN's, when it is not on disk in this case either
                findings.append(Finding(
                    "LINK_CASE_UNCOMMITTED", slug=folder.slug, version=folder.segment,
                    path=f"{folder.tree}/{file}:{number}",
                    message=f"{target.resolved} is on disk in this case but committed as {real}; "
                            f"AEM serves the committed one, so this 404s (repair apply R004)",
                ))
    return findings


# -- path length ---------------------------------------------------------------


def check_lengths(folder: VersionFolder, index: FolderIndex) -> list[Finding]:
    """Every file whose absolute path is past the 260 characters Win32 can open.

    Phase 34 (R11-06). `sync` refuses to publish such a tree (Phase 15d,
    `PUBLISHED_PATH_TOO_LONG`), but a tree synced before that guard, or by
    another tool, validated clean -- and the defect is the reader's, not the
    host's: the documentation team opens the tree on Windows. Measured the way
    `sync` measures it, `utils/longpath.published_length` under the target
    actually being validated, so a clean `sync` and a clean `validate` agree.
    Run over `api-references/` too, which is otherwise only metadata-checked; there
    a long path is published on purpose (Phase 67), so it is one `API_PATH_LONG`
    note per folder rather than an error per file.
    """
    findings: list[Finding] = []
    if folder.doc_class == API_REFERENCES:
        lengths = {relative: published_length(folder.path, relative) for relative in index.present}
        long = sorted((length, relative) for relative, length in lengths.items()
                      if length > PUBLISHED_PATH_LIMIT)
        if long:
            most, longest = long[-1]
            findings.append(Finding(
                "API_PATH_LONG", slug=folder.slug, version=folder.segment,
                path=f"{folder.relative.as_posix()}/{longest}",
                message=f"{len(long)} file(s) past {PUBLISHED_PATH_LIMIT} characters, "
                        f"published as shipped; the longest is {most}",
            ))
        return findings
    for relative in sorted(index.present):
        length = published_length(folder.path, relative)
        if length > PUBLISHED_PATH_LIMIT:
            findings.append(Finding(
                "PATH_TOO_LONG", slug=folder.slug, version=folder.segment,
                path=f"{folder.relative.as_posix()}/{relative}",
                message=f"is {length} characters as published here; Windows opens "
                        f"at most {PUBLISHED_PATH_LIMIT}",
            ))
    return findings


# -- the external pass ---------------------------------------------------------

# `(url) -> reachable`. Injected rather than imported so a test can assert the
# default path makes no call at all by handing in one that raises.
Fetcher = Callable[[str], bool]


def check_external(urls: set[str], fetch: Fetcher) -> list[Finding]:
    """`--check-external`: one request per distinct URL, for the whole run.

    Deduplicated across every folder rather than per folder, because a boilerplate
    support link appears in all 10,190 pages of the sample and checking it ten
    thousand times is a denial-of-service attack on a colleague's web server.
    """
    findings: list[Finding] = []
    for url in sorted(urls):
        if not url.lower().startswith(("http://", "https://")):
            # `mailto:`, `data:`, `javascript:` and the rest have nothing to
            # request. Skipped silently: they are not defects and never were.
            continue
        if not fetch(url):
            findings.append(
                Finding("LINK_EXTERNAL_DEAD", path=url, message="did not respond to HEAD or GET")
            )
    return findings
