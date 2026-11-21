"""Unit tests for Stage 8 -- the linter over a published tree (`validate`).

Every test here is a fixture directory, because that is the shape the checkers
were written for: `links.check`, `artifacts.check` and `csh.check` take a folder
and return findings, and hold no catalog, no store and no findings run. Nothing
below constructs a `CatalogManager`, which is §7.1's boundary asserted by
construction rather than by a comment.

The cases that look arbitrary are the measured ones. A reference on a four-space
indented line is checked and one inside a fence is not (953 references and 0
references, respectively, in the sample tree of 2026-09-16); a link whose first
raw segment names a published tree resolves against the target root (121 of that
tree's 123 "broken" links); a missing anchor is a warning and a missing file is an
error (1,626 against 11.6%). Each of those numbers is in `planning.md` Phase 7b
and in the module docstring of the thing it decided.
"""

from pathlib import Path

import pytest
from click.testing import CliRunner

from docushift.cli import main
from docushift.reporting.findings import REGISTRY, Severity
from docushift.validation import Validator, walk
from docushift.validation import csh as csh_mod
from docushift.validation import references as refs
from docushift.validation.links import FolderIndex, LinkContext, check, check_external
from docushift.validation.tree import VersionFolder

TREE = "en-us-tib-general-userdocs"
RESOURCES = "en-us-tib-general-userdocs-resources"
SLUG = "widget"

METADATA = 'csg-version: "1.0.0"\n'
PRODUCT_METADATA = 'csg-product: "widget"\n'


# -- fixtures -------------------------------------------------------------------


def publish(
    target: Path,
    files: dict[str, str] | None = None,
    *,
    tree: str = TREE,
    slug: str = SLUG,
    doc_class: str = "online-help",
    segment: str = "1-0-0",
    metadata: str | None = METADATA,
    product_metadata: str | None = PRODUCT_METADATA,
) -> Path:
    """One published version folder on disk, laid out the way `sync` lays it out."""
    product = target / tree / "en-us" / slug
    folder = product / doc_class / segment if segment else product / doc_class
    folder.mkdir(parents=True, exist_ok=True)
    if metadata is not None:
        (folder / "metadata.yml").write_text(metadata, encoding="utf-8")
    if product_metadata is not None and not tree.endswith("-resources"):
        (product / "metadata.yml").write_text(product_metadata, encoding="utf-8")
    for name, body in (files or {}).items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    return folder


def only(target: Path) -> VersionFolder:
    """The one version folder in a single-product fixture tree."""
    found = [folder for entry in walk(target) for folder in entry.versions]
    assert len(found) == 1, found
    return found[0]


def links_of(target: Path, folder: VersionFolder | None = None):
    folder = folder if folder is not None else only(target)
    context = LinkContext(target=target, trees={p.name for p in target.iterdir()})
    return check(folder, context), context


def codes(findings) -> list[str]:
    return [finding.code for finding in findings]


# -- the reader: references.py ---------------------------------------------------


def test_a_reference_on_an_indented_line_is_checked_and_one_in_a_fence_is_not() -> None:
    """The extractor's deliberate non-conformance, both halves, one fixture.

    Four-space indentation in converted help is list continuation, not a code
    block: honouring CommonMark here would silently stop checking 953 real
    references in the sample. A fence is masked, and that direction found 0
    references in 79,497 lines -- kept as insurance against an engine that starts
    emitting sample HTML.
    """
    text = (
        "- item\n"
        "\n"
        "    ![shot](media/indented.png)\n"
        "\n"
        "```html\n"
        '<a href="media/fenced.png">no</a>\n'
        "```\n"
        "\n"
        "Inline `[not](media/span.png)` too.\n"
    )

    found = {reference.raw for reference in refs.references(text)}

    assert found == {"media/indented.png"}


def test_a_linked_image_yields_the_image_and_the_link_around_it() -> None:
    """Phase 44: the inline pattern alone never saw the outer destination."""
    text = "[![shot](media/a_thumb.png)](media/a.png)\n"

    assert sorted(r.raw for r in refs.references(text)) == ["media/a.png", "media/a_thumb.png"]


def test_frontmatter_is_masked_so_a_yaml_value_is_not_read_as_a_link() -> None:
    text = '---\ntitle: "[a](b.md)"\n---\n\n[real](c.md)\n'

    assert [r.raw for r in refs.references(text)] == ["c.md"]


def test_html_attributes_spanning_newlines_are_still_found() -> None:
    """`<img>` attributes wrap in converted help; a line-oriented match undercounts."""
    text = '<img\n  alt="a very long description"\n  src="media/wrapped.png" />\n'

    found = refs.references(text)

    assert [(r.raw, r.syntax) for r in found] == [("media/wrapped.png", "html")]


def test_line_numbers_survive_masking() -> None:
    """Masking writes spaces, not deletions, so a finding names the real line."""
    text = "```\nfence\n```\n\n[a](b.md)\n"

    assert [r.line for r in refs.references(text)] == [5]


def test_anchors_come_from_headings_and_an_html_attribute_is_not_one() -> None:
    """Phase 29. The platform slugs heading text and ignores `id=`/`name=`.

    This used to add the 11,887 `id=`/`name=` attributes in the sample as
    resolvable anchors, which made the linter agree with the *emitter* rather
    than with the renderer -- and is exactly how anchors slugged from source
    filenames passed a check for six phases while 62% of them named something
    that was never going to exist.

    Dropping them means `#legacytarget` is now correctly reported as missing.
    It genuinely does not resolve, and no content change can make it.
    """
    text = '# My Heading\n\n<a name="legacyTarget"></a>\n\n## My Heading\n'

    assert refs.anchors(text) == {"my-heading", "my-heading-1"}


def test_bracket_text_inside_an_html_block_is_not_a_link() -> None:
    """The one `LINK_BROKEN` on the `ems` tree was a printf format string.

    `<p>Pulsar: [%s](%s:%d): %s</p>` is in the source HTML character for
    character, inside a table too irregular for GFM. CommonMark does not parse
    inline Markdown inside an HTML block, so nothing there points anywhere --
    and the `<a href>` beside it still does.
    """
    text = (
        "[real](real.md)\n\n"
        "<table><tr><td>\n"
        "<p>Pulsar: [%s](%s:%d): %s</p>\n"
        '<a href="kept.md">kept</a>\n'
        "</td></tr></table>\n"
    )

    found = refs.references(text)

    assert [(r.raw, r.syntax) for r in found] == [("real.md", "markdown"), ("kept.md", "html")]


def test_an_inline_tag_opening_a_line_starts_no_html_block() -> None:
    """`a`, `b`, `span` are not in CommonMark's type-6 list, and that is the point.

    Masking on any tag would stop checking the links in every paragraph that
    happens to begin with emphasis -- and every anchor target Stage 5 now emits
    ahead of the prose it labels.
    """
    text = '<a id="ID-7B"></a>See [the guide](guide.md).\n'

    assert [r.raw for r in refs.references(text)] == ["guide.md"]
    # The marker itself is no longer an anchor (Phase 29); what this test is about
    # is that the line it opens was still read for links.
    assert refs.anchors(text) == set()


# -- the walk: tree.py -----------------------------------------------------------


def test_a_part_folder_is_residue_and_is_never_walked(tmp_path: Path) -> None:
    """A failed sync's staging sibling must not become findings a re-run cures."""
    target = tmp_path / "target"
    publish(target)
    residue = target / TREE / "en-us" / SLUG / "online-help" / "1-1-0.part"
    residue.mkdir(parents=True)
    (residue / "broken.md").write_text("[gone](nowhere.md)\n", encoding="utf-8")

    entry = walk(target)[0]

    assert [f.segment for f in entry.versions] == ["1-0-0"]
    assert entry.residue == [residue]


def test_archives_is_one_unit_with_no_version_segment(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, tree=RESOURCES, doc_class="archives", segment="")

    folder = only(target)

    assert (folder.doc_class, folder.segment) == ("archives", "")
    assert folder.relative.as_posix() == f"{RESOURCES}/en-us/{SLUG}/archives"


def test_a_doc_class_directory_nobody_recognizes_is_skipped(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target)
    (target / TREE / "en-us" / SLUG / "scratch" / "1-0-0").mkdir(parents=True)

    assert [f.doc_class for f in walk(target)[0].versions] == ["online-help"]


@pytest.mark.parametrize("selector", ["1.0.0", "1-0-0"])
def test_the_version_selector_accepts_the_dotted_and_the_dashed_form(
    tmp_path: Path, selector: str
) -> None:
    """The dashed form is on disk and the dotted form is in somebody's hand."""
    target = tmp_path / "target"
    publish(target)
    publish(target, segment="2-0-0")

    found = [f.segment for entry in walk(target, version=selector) for f in entry.versions]

    assert found == ["1-0-0"]


# -- links.py --------------------------------------------------------------------


def test_a_reference_to_a_file_that_is_not_there_is_an_error(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"a.md": "# A\n\n![shot](media/missing.png)\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert REGISTRY["LINK_BROKEN"].severity is Severity.ERROR
    assert "media/missing.png is not in this version folder" in report.findings[0].message
    assert report.findings[0].path.endswith("a.md:3")


def test_a_reference_differing_only_in_case_is_broken_and_the_message_names_the_file(
    tmp_path: Path,
) -> None:
    """On Windows this resolves; on the Linux the tree is published to it 404s.

    The defect class the linter exists for, and the one that caught Stage 6
    writing a generated container page over `install/Installation.md`.
    """
    target = tmp_path / "target"
    publish(target, {"a.md": "[b](Topic.md)\n", "topic.md": "# Topic\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert "differs only in case from topic.md" in report.findings[0].message


def test_a_reference_climbing_out_of_the_version_folder_is_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"a.md": "[up](../../../etc/passwd)\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert "climbs out" in report.findings[0].message


def test_a_link_into_unfiled_is_a_note_and_unfiled_pages_linking_out_are_not(
    tmp_path: Path,
) -> None:
    """Phase 43: the link resolves on disk and breaks on AEM, so it is recorded."""
    target = tmp_path / "target"
    publish(target, {
        "guide/a.md": "[hidden](../unfiled/guide/hidden.md)\n",
        "unfiled/guide/hidden.md": "# Hidden\n\n[back](../../guide/a.md)\n",
    })

    report, _ = links_of(target)

    assert codes(report.findings) == ["LINK_TO_UNFILED"]
    assert report.findings[0].path.endswith("guide/a.md:1")
    assert REGISTRY["LINK_TO_UNFILED"].severity is Severity.NOTE


def test_a_host_less_tree_rooted_link_resolves_against_the_target_root(tmp_path: Path) -> None:
    """The highest-value rule in the phase: 121 of the sample's 123 without it.

    With `publish_base_url` empty -- the shipped state -- a rewritten API link is
    a tree-rooted path with no host, which `classify()` rightly calls relative.
    Resolved against the citing page's directory it lands nowhere; resolved
    against the target root it lands on the API tree, and proves it was synced.
    """
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "index.html").write_text("<html></html>", encoding="utf-8")
    reference = f"{RESOURCES}/en-us/{SLUG}/api-references/1-0-0/index.html"
    publish(target, {"html/guide.md": f"[api]({reference})\n"})

    report, _ = links_of(target, only_docs(target))

    assert report.findings == []
    assert report.tree_rooted == 1


def test_the_same_link_is_broken_once_the_api_tree_is_moved_aside(tmp_path: Path) -> None:
    """The other direction. A skip and a resolve are indistinguishable when
    everything is present, so the rule is only proven by taking the target away."""
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "index.html").write_text("<html></html>", encoding="utf-8")
    reference = f"{RESOURCES}/en-us/{SLUG}/api-references/1-0-0/index.html"
    publish(target, {"html/guide.md": f"[api]({reference})\n"})
    (api / "index.html").unlink()

    report, _ = links_of(target, only_docs(target))

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert "names a published tree this target does not hold" in report.findings[0].message
    assert report.tree_rooted == 1


def test_a_served_resources_link_resolves_to_the_resources_tree(tmp_path: Path) -> None:
    """Phase 93: /us/en/<product>/resources/... is the resources tree's en-us/<product>/..."""
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "index.html").write_text("<html></html>", encoding="utf-8")
    publish(target, {"html/guide.md":
                     f"[api](/us/en/{SLUG}/resources/api-references/1-0-0/index.html)\n"})

    report, _ = links_of(target, only_docs(target))

    assert report.findings == []
    assert report.tree_rooted == 1


def test_a_served_resources_link_to_a_missing_page_is_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "index.html").write_text("<html></html>", encoding="utf-8")
    publish(target, {"html/guide.md":
                     f"[api](/us/en/{SLUG}/resources/api-references/1-0-0/gone.html)\n"})

    report, _ = links_of(target, only_docs(target))

    assert codes(report.findings) == ["LINK_BROKEN"]


def only_docs(target: Path) -> VersionFolder:
    """The `online-help` folder of a fixture that also publishes an API tree."""
    found = [
        folder
        for entry in walk(target)
        for folder in entry.versions
        if folder.doc_class == "online-help"
    ]
    assert len(found) == 1, found
    return found[0]


def test_a_missing_anchor_is_a_warning_and_the_page_it_is_on_is_not(tmp_path: Path) -> None:
    """11.6% of the sample's fragments do not resolve. An 11.6% rate cannot gate."""
    target = tmp_path / "target"
    publish(target, {"a.md": "[x](b.md#nope)\n[y](b.md#yes)\n", "b.md": "# Yes\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_MISSING"]
    assert REGISTRY["ANCHOR_MISSING"].severity is Severity.WARNING
    assert (report.fragments, report.anchors_matched) == (2, 1)


def test_a_same_page_fragment_is_checked_against_the_page_it_is_on(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"a.md": "# Top\n\n[here](#top)\n[there](#gone)\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_MISSING"]
    assert (report.fragments, report.anchors_matched) == (2, 1)


def test_percent_encoded_and_backslash_references_decode_before_they_resolve(
    tmp_path: Path,
) -> None:
    """§5.5.6 measured the cost of skipping this: 1,872 WebWorks references
    reported missing that are not. One resolution, two callers."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "a.md": "[a](sub/One%20Two.md)\n[b](sub\\One%20Two.md)\n",
            "sub/One Two.md": "# One Two\n",
        },
    )

    report, _ = links_of(target)

    assert report.findings == []
    assert report.references == 2


def test_absolute_urls_are_counted_collected_and_never_requested(tmp_path: Path) -> None:
    """No network without the flag, asserted as a property rather than promised."""
    target = tmp_path / "target"
    publish(target, {"a.md": "[s](https://example.com/a)\n[t](mailto:x@example.com)\n"})

    report, context = links_of(target)

    assert report.findings == []
    assert report.absolute == 2
    assert context.external == {"https://example.com/a", "mailto:x@example.com"}


def test_the_external_pass_requests_each_url_once_and_skips_non_http_schemes() -> None:
    calls: list[str] = []

    def fetch(url: str) -> bool:
        calls.append(url)
        return url.endswith("/ok")

    findings = check_external({"https://a/ok", "https://a/dead", "mailto:x@y"}, fetch)

    assert calls == ["https://a/dead", "https://a/ok"]
    assert codes(findings) == ["LINK_EXTERNAL_DEAD"]
    assert REGISTRY["LINK_EXTERNAL_DEAD"].severity is Severity.WARNING


# -- artifacts.py ----------------------------------------------------------------


def test_a_version_folder_with_no_metadata_is_an_error(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, metadata=None)

    findings = artifacts_of(target)

    assert codes(findings) == ["METADATA_INVALID"]
    assert REGISTRY["METADATA_INVALID"].severity is Severity.ERROR


@pytest.mark.parametrize(
    ("body", "detail"),
    [
        ("other: 1\n", "has no csg-version"),
        ('csg-version: ""\n', "csg-version is empty"),
        ("- a list\n", "is not a YAML mapping"),
    ],
)
def test_metadata_field_checks(tmp_path: Path, body: str, detail: str) -> None:
    target = tmp_path / "target"
    publish(target, metadata=body)

    findings = artifacts_of(target)

    assert codes(findings) == ["METADATA_INVALID"]
    assert detail in findings[0].message


def test_an_archives_folder_is_asked_for_the_product_key_not_the_version_key(
    tmp_path: Path,
) -> None:
    """The folder is the product's whole history, not one version of it."""
    target = tmp_path / "target"
    publish(target, tree=RESOURCES, doc_class="archives", segment="", metadata=PRODUCT_METADATA)

    assert artifacts_of(target) == []


def test_an_unparseable_artifact_is_reported_once_and_no_field_check_runs(
    tmp_path: Path,
) -> None:
    """The action is different, and continuing would make every further finding
    about the folder unsound."""
    target = tmp_path / "target"
    publish(target, metadata="csg-version: [unclosed\n")

    findings = artifacts_of(target)

    assert codes(findings) == ["ARTIFACT_UNPARSED"]
    assert REGISTRY["ARTIFACT_UNPARSED"].severity is Severity.ERROR


def test_an_unparseable_toc_is_reported_and_its_paths_are_not_checked(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"toc.yml": "items:\n  - title: [unclosed\n"})

    assert codes(artifacts_of(target)) == ["ARTIFACT_UNPARSED"]


def test_a_toc_path_that_resolves_to_nothing_is_a_link_broken(tmp_path: Path) -> None:
    """A `toc.yml` path is a link. Giving the TOC its own code would mean a
    `report --code LINK_BROKEN` that misses half the broken links."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": 'items:\n  - title: "A"\n    path: "html/a.md"\n'
                       '    children:\n      - title: "B"\n        path: "html/b.md#nope"\n',
            "html/b.md": "# B\n",
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["LINK_BROKEN", "ANCHOR_MISSING"]
    assert "html/a.md is not in this version folder" in findings[0].message


def test_a_toc_url_is_checked_in_the_dialect_every_toc_is_written_in(tmp_path: Path) -> None:
    """Phase 36. Reading only the old keys would find no links in a new-dialect
    file and pass it clean -- the failure this check exists to prevent."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": 'docs_list_title: "Online Help"\ndocs:\n  - title: "A"\n'
                       '    url: "html/a.md"\n    subfolderlist:\n      - title: "B"\n'
                       '        url: "html/b.md#nope"\n',
            "html/b.md": "# B\n",
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["LINK_BROKEN", "ANCHOR_MISSING"]
    assert "html/a.md is not in this version folder" in findings[0].message


def test_a_toc_path_differing_only_in_case_is_the_defect_that_lost_three_topics(
    tmp_path: Path,
) -> None:
    """`tibco-patterns` 6.2.0 shipped exactly this, and the cause was worse than a
    404: `navigation._free` tested case-sensitively, so the generated container
    page was written *into* the converted `install/Installation.md`."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": 'items:\n  - title: "Installation"\n'
                       '    path: "html/install/installation.md"\n',
            "html/install/Installation.md": "# Installation\n",
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "differs only in case from html/install/Installation.md" in findings[0].message


def test_archives_toc_rows_pointing_at_absolute_urls_are_left_alone(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {"toc.yml": 'items:\n  - version: "1.0.0"\n    path: "https://example.com/a.zip"\n'},
        tree=RESOURCES,
        doc_class="archives",
        segment="",
        metadata=PRODUCT_METADATA,
    )

    assert artifacts_of(target) == []


def artifacts_of(target: Path):
    from docushift.validation import artifacts

    folder = only(target)
    return artifacts.check(folder, FolderIndex(folder.path))


# -- redirects.yml, R5 at the gate (Phase 20d) ------------------------------------
#
# Reframe audits its own redirect map before it swaps a tree in, against a set it
# built in memory. These check the file that shipped against the folder that
# shipped, which is the only version of the question a published URL cares about.


def redirects(*entries: str) -> str:
    return "redirects:\n" + "".join(entries)


def entry(source: str, to: str) -> str:
    return f"- from: {source}\n  to: {to}\n  status: 301\n"


def test_a_folder_with_no_redirect_map_is_not_a_folder_with_a_bad_one(tmp_path: Path) -> None:
    """Only a merged tree has one, and every artifact here is checked if present."""
    target = tmp_path / "target"
    publish(target, {"html/a.md": "# A\n"})

    assert artifacts_of(target) == []


def test_a_redirect_to_a_page_that_was_not_published_is_a_link_broken(tmp_path: Path) -> None:
    """R5's "zero dangling", enforced by the gate rather than only by the merge.

    `LINK_BROKEN` and not a code of its own, for the reason `toc.yml` gives: a
    dangling redirect is a broken link that happens to live in a different file.
    """
    target = tmp_path / "target"
    publish(target, {"redirects.yml": redirects(entry("html/old.md", "html/gone.md#old"))})

    findings = artifacts_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "html/gone.md#old is not in this version folder" in findings[0].message


def test_a_redirect_landing_on_a_page_but_not_on_a_section_is_an_anchor_missing(
    tmp_path: Path,
) -> None:
    """The exact failure R5's anchors exist to prevent -- a reader following a
    pre-merge URL onto the top of a twelve-section page."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "redirects.yml": redirects(entry("html/old.md", "html/page.md#old")),
            "html/page.md": "# Page\n",
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["ANCHOR_MISSING"]
    assert "#old is not an anchor in html/page.md" in findings[0].message


def test_a_redirect_that_resolves_to_a_real_section_is_silent(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {
            "redirects.yml": redirects(entry("html/old.md", "html/page.md#old")),
            "html/page.md": '# Page\n\n<a id="old"></a>\n\n## Old\n',
        },
    )

    assert artifacts_of(target) == []


def test_a_page_leaders_redirect_to_its_own_anchor_is_expected_and_not_reported(
    tmp_path: Path,
) -> None:
    """108 of EMS 10.5.1's 1,441. Every page's first topic keeps its path, so its
    `from` is its `to` -- reporting those would bury the five that matter."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "redirects.yml": redirects(entry("html/page.md", "html/page.md#page")),
            "html/page.md": '# Page\n\n<a id="page"></a>\n\n## Page\n',
        },
    )

    assert artifacts_of(target) == []


def test_a_redirect_differing_from_its_target_only_in_case_is_a_301_loop(
    tmp_path: Path,
) -> None:
    """Five of EMS 10.5.1's, `_templates/Home.md -> _templates/home.md#home` among
    them: the packer lowercases page filenames and the source topic was capitalised.

    Necessary on a case-sensitive host, a redirect loop on a case-insensitive one.
    Nothing here knows which host it publishes to, so it is a warning that names
    the distinction rather than an error either way.
    """
    target = tmp_path / "target"
    publish(
        target,
        {
            "redirects.yml": redirects(entry("html/Home.md", "html/home.md#home")),
            "html/home.md": '# Home\n\n<a id="home"></a>\n\n## Home\n',
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["REDIRECT_SHADOWED"]
    assert "only in case" in findings[0].message
    assert "301 loop" in findings[0].message


def test_a_redirect_from_a_page_that_is_still_published_can_never_fire(
    tmp_path: Path,
) -> None:
    """The general case behind the case-only one, and the one Reframe cannot catch:
    its audit resolves both names against a set it built, where they are distinct."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "redirects.yml": redirects(entry("html/kept.md", "html/page.md#kept")),
            "html/kept.md": "# Kept\n",
            "html/page.md": '# Page\n\n<a id="kept"></a>\n\n## Kept\n',
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["REDIRECT_SHADOWED"]
    assert "can never fire" in findings[0].message


def test_an_unparseable_redirect_map_is_reported_once_and_read_no_further(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"redirects.yml": "redirects:\n  - from: [unclosed\n"})

    assert codes(artifacts_of(target)) == ["ARTIFACT_UNPARSED"]


def test_the_two_redirect_codes_are_registered_at_the_severities_they_gate_on() -> None:
    """`validate` gates on errors only, so which of the three a redirect defect gets
    is the difference between blocking a publish and annotating one."""
    assert REGISTRY["LINK_BROKEN"].severity is Severity.ERROR
    assert REGISTRY["ANCHOR_MISSING"].severity is Severity.WARNING
    assert REGISTRY["REDIRECT_SHADOWED"].severity is Severity.WARNING


# -- index.md, the reverse direction (Phase 10b) ----------------------------------


def test_a_published_file_the_index_never_names_is_a_note(tmp_path: Path) -> None:
    """The direction nothing checked. A link with no file is `LINK_BROKEN`; a file
    with no link is unreachable and, until now, reported by nobody."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "index.md": "# Release Information\n\n- [Release Notes](relnotes.pdf)\n",
            "relnotes.pdf": "pdf",
            "readme.txt": "txt",
        },
        doc_class="release-information",
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["INDEX_UNLINKED"]
    assert findings[0].severity is Severity.NOTE
    assert "readme.txt" in findings[0].message


def test_an_index_naming_every_file_is_silent(tmp_path: Path) -> None:
    """The expected state, and the one `render_index` produces by construction --
    it is handed the same routed list that decides what gets copied."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "index.md": "# Release Information\n\n- [Notes](relnotes.pdf)\n- [Readme](readme.txt)\n",
            "relnotes.pdf": "pdf",
            "readme.txt": "txt",
        },
        doc_class="release-information",
    )

    assert artifacts_of(target) == []


def test_a_percent_encoded_link_names_the_file_it_encodes(tmp_path: Path) -> None:
    """`mft platform server v7.1 ... .pdf` is a real filename, and the index has to
    encode the spaces to link it at all. Comparing the raw target would report
    every such file as unlinked -- so this resolves through the same
    `transforms/links.py` the rest of the checker uses."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "index.md": "# Guides\n\n- [Users Guide](mft%20server%20v7.1%20guide.pdf)\n",
            "mft server v7.1 guide.pdf": "pdf",
        },
        doc_class="user-guides",
    )

    assert artifacts_of(target) == []


def test_online_help_is_not_checked_because_its_index_is_not_a_manifest(
    tmp_path: Path,
) -> None:
    """Its navigation is `toc.yml` and its `index.md` -- in 2 of the sample's 17
    folders -- is a landing page. Checking it here would report every topic and
    every image in a converted tree as unlinked."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "index.md": "# Help\n\n- [Install](install.md)\n",
            "install.md": "# Install\n",
            "orphan.md": "# Nobody links me\n",
        },
    )

    assert artifacts_of(target) == []


def test_the_generated_furniture_is_never_reported_as_unlinked(tmp_path: Path) -> None:
    """`toc.yml`, `metadata.yml` and `csh.yml` are the page's furniture, not
    artifacts the index is supposed to link."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "index.md": "# Release Information\n\n- [Notes](relnotes.pdf)\n",
            "relnotes.pdf": "pdf",
            "csh.yml": '"install": "relnotes.pdf"\n',
        },
        doc_class="release-information",
    )

    assert artifacts_of(target) == []


# -- version.yml -----------------------------------------------------------------


VERSION_YML = 'versions:\n- title: "2.0.0"\n  path: "/2-0-0"\n- title: "1.0.0"\n  path: "/1-0-0"\n'


def dropdown_of(target: Path, body: str):
    from docushift.validation import artifacts

    entry = walk(target)[0]
    doc_class = entry.path / "online-help"
    (doc_class / "version.yml").write_text(body, encoding="utf-8")
    return artifacts.check_dropdown(entry, doc_class)


def test_a_consistent_drop_down_is_silent(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target)
    publish(target, segment="2-0-0")

    assert dropdown_of(target, VERSION_YML) == []


def test_a_drop_down_row_naming_no_folder_is_a_warning(tmp_path: Path) -> None:
    """A warning, not an error: `sync` preserves rows it does not own, and failing
    a run over somebody's hand-edit is how a tool teaches people to stop running it."""
    target = tmp_path / "target"
    publish(target)

    findings = dropdown_of(target, VERSION_YML)

    assert codes(findings) == ["DROPDOWN_INCONSISTENT"]
    assert REGISTRY["DROPDOWN_INCONSISTENT"].severity is Severity.WARNING
    assert "row /2-0-0 names no folder" in findings[0].message


def test_a_published_folder_with_no_row_is_a_warning(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target)
    publish(target, segment="2-0-0")
    publish(target, segment="3-0-0")

    findings = dropdown_of(target, VERSION_YML)

    assert codes(findings) == ["DROPDOWN_INCONSISTENT"]
    assert "3-0-0/ is published but has no drop-down row" in findings[0].message


def test_rows_out_of_numeric_order_are_named(tmp_path: Path) -> None:
    """`10.4.0` precedes `9.3.0`, which string ordering gets backwards."""
    target = tmp_path / "target"
    publish(target, segment="9-3-0")
    publish(target, segment="10-4-0")
    body = 'versions:\n- title: "9.3.0"\n  path: "/9-3-0"\n- title: "10.4.0"\n  path: "/10-4-0"\n'

    findings = dropdown_of(target, body)

    assert codes(findings) == ["DROPDOWN_INCONSISTENT"]
    assert "not newest-first" in findings[0].message


def test_a_hand_written_row_pointing_outside_the_doc_class_is_not_ours(tmp_path: Path) -> None:
    """`sync/versions.merge` excludes these from what it owns; so does the linter."""
    target = tmp_path / "target"
    publish(target)
    body = (
        'versions:\n- title: "Older"\n  path: "https://example.com/old"\n'
        '- title: "1.0.0"\n  path: "/1-0-0"\n'
    )

    assert dropdown_of(target, body) == []


# -- csh.py ----------------------------------------------------------------------


def csh_of(target: Path):
    folder = only(target)
    return csh_mod.check(folder, FolderIndex(folder.path))


def test_a_csh_value_pointing_at_a_deleted_topic_is_a_link_broken(tmp_path: Path) -> None:
    """CSH is checked as link integrity, because that is what it is."""
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "html/gone.md"\n'})

    findings = csh_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "help_1 -> html/gone.md is not in this version folder" in findings[0].message


def test_a_csh_anchor_that_is_not_on_the_page_is_a_warning(tmp_path: Path) -> None:
    """33 of the sample's 47, against 0 missing file parts: the half
    `transforms/csh.py` controls is perfect and the half that depends on anchor
    emission is not.

    Its own code since Phase 34 (R11-03): this is a Help button opening the page
    top instead of its section -- R8-04's 318 TRA 5.12.x markers in p35 -- and as
    `ANCHOR_MISSING` it was indistinguishable from a harmless dead fragment."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "csh.yml": 'help_1: "html/a.md#2256565"\n',
            "html/a.md": "---\ncsh: help_1\n---\n\n# A\n",
        },
    )

    findings = csh_of(target)

    assert codes(findings) == ["CSH_ANCHOR_MISSING"]
    assert "opens at the top of html/a.md" in findings[0].message
    assert REGISTRY["CSH_ANCHOR_MISSING"].severity is Severity.WARNING


def test_a_csh_anchor_that_only_repeats_its_identifier_is_a_dead_fragment(
    tmp_path: Path,
) -> None:
    """TRA 5.13.0's Flare map writes the identifier as the anchor -- 154 values in
    p35 -- on pages that are the topic. No section was ever meant, so the button
    lands right; the fragment is dead, which is `ANCHOR_MISSING`'s condition, and
    the message says why it is not the other kind."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "csh.yml": 'aa.folder.helpurl: "html/a.md#aa.folder.helpurl"\n',
            "html/a.md": "---\ncsh: aa.folder.helpurl\n---\n\n# A\n",
        },
    )

    findings = csh_of(target)

    assert codes(findings) == ["ANCHOR_MISSING"]
    assert "repeats the identifier" in findings[0].message


def test_a_frontmatter_identifier_missing_from_csh_yml_is_a_mismatch(tmp_path: Path) -> None:
    """The map and the frontmatter are written in one pass, so a disagreement is a
    regression -- but it breaks one Help button, not the page."""
    target = tmp_path / "target"
    publish(
        target,
        {
            "csh.yml": 'help_1: "html/a.md"\n',
            "html/a.md": "---\ncsh:\n  - help_1\n  - help_2\n---\n\n# A\n",
        },
    )

    findings = csh_of(target)

    assert codes(findings) == ["CSH_FRONTMATTER_MISMATCH"]
    assert REGISTRY["CSH_FRONTMATTER_MISMATCH"].severity is Severity.WARNING
    assert "frontmatter claims help_2" in findings[0].message


def test_a_page_claiming_six_lost_identifiers_is_one_row_not_six(tmp_path: Path) -> None:
    target = tmp_path / "target"
    claimed = "\n".join(f"  - help_{n}" for n in range(6))
    publish(target, {"html/a.md": f"---\ncsh:\n{claimed}\n---\n\n# A\n"})

    assert len(csh_of(target)) == 1


def test_a_csh_entry_whose_page_does_not_claim_it_is_the_other_half(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "html/a.md"\n', "html/a.md": "# A\n"})

    findings = csh_of(target)

    assert codes(findings) == ["CSH_FRONTMATTER_MISMATCH"]
    assert "whose frontmatter does not list it" in findings[0].message


def test_a_folder_with_no_csh_yml_is_not_a_finding(tmp_path: Path) -> None:
    """13 of the sample's 17 online-help folders have none: the source shipped no
    help mapping, and §9.4 gives an empty map no file rather than an empty one."""
    target = tmp_path / "target"
    publish(target, {"html/a.md": "# A\n"})

    assert csh_of(target) == []


def test_an_unparseable_csh_yml_is_reported_as_an_unparsed_artifact(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"csh.yml": "help_1: [unclosed\n"})

    assert codes(csh_of(target)) == ["ARTIFACT_UNPARSED"]


# -- csh.py, §7.6: the cross-version regression ----------------------------------


def product_of(target: Path):
    """The one product folder in a multi-version fixture tree."""
    found = walk(target)
    assert len(found) == 1, found
    return found[0]


def shelf(target: Path, maps: dict[str, str | None], *, doc_class: str = "online-help") -> Path:
    """Several published versions of one product, `{segment -> csh.yml body}`.

    `None` publishes the folder with no map at all, which is the common case:
    13 of the sample's 17 `online-help` folders have none.
    """
    for segment, body in maps.items():
        files = {} if body is None else {"csh.yml": body}
        publish(target, files, doc_class=doc_class, segment=segment)
    return target


def test_an_identifier_the_version_below_had_and_this_one_does_not_is_a_drop(
    tmp_path: Path,
) -> None:
    """The one defect that cannot be seen from inside a version.

    1-0-0's map is correct and 2-0-0's map is correct, and the Help button for
    `help_2` still breaks on upgrade. 51 of the corpus's 317 comparable pairs
    (16.1%) look like this.
    """
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/a.md"\nhelp_2: "html/b.md"\n',
        "2-0-0": 'help_1: "html/a.md"\n',
    })

    findings = csh_mod.check_regression(product_of(target))

    assert codes(findings) == ["CSH_IDENTIFIER_DROPPED"]
    assert REGISTRY["CSH_IDENTIFIER_DROPPED"].severity is Severity.WARNING
    assert findings[0].version == "2-0-0"
    assert findings[0].count == 1
    assert findings[0].message == "1 of 1-0-0's 2: help_2"
    assert findings[0].path.endswith("2-0-0/csh.yml")


def test_a_map_that_did_not_lose_anything_reports_nothing(tmp_path: Path) -> None:
    """The control. A check that fires on every pair is not a check."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/a.md"\n',
        "2-0-0": 'help_1: "html/a.md"\nhelp_2: "html/b.md"\n',
    })

    assert csh_mod.check_regression(product_of(target)) == []


def test_a_single_version_product_is_not_compared_against_anything(tmp_path: Path) -> None:
    """§7.6 asked for a note on "no prior version"; its intent was *do not fail a
    first conversion*, and 150 of the corpus's products would have earned one
    against 51 real findings."""
    target = tmp_path / "target"
    shelf(target, {"1-0-0": 'help_1: "html/a.md"\n'})

    assert csh_mod.check_regression(product_of(target)) == []


def test_a_predecessor_with_no_map_gives_nothing_to_regress_against(tmp_path: Path) -> None:
    target = tmp_path / "target"
    shelf(target, {"1-0-0": None, "2-0-0": 'help_1: "html/a.md"\n'})

    assert csh_mod.check_regression(product_of(target)) == []


def test_a_vanished_map_fires_once_and_not_in_every_version_after_it(tmp_path: Path) -> None:
    """The predecessor is the immediate next-lower folder and nothing cleverer.

    Skipping back to the last version that *had* a map sounds more thorough and
    turns one defect into an unbounded row count: 3-0-0 and 4-0-0 would each
    report 1-0-0's identifiers again, and the version that actually lost them
    would stop being identifiable.
    """
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/a.md"\nhelp_2: "html/b.md"\n',
        "2-0-0": None,
        "3-0-0": None,
        "4-0-0": None,
    })

    findings = csh_mod.check_regression(product_of(target))

    assert [(f.version, f.count) for f in findings] == [("2-0-0", 2)]


def test_losing_more_than_ninety_percent_is_named_a_re_key_in_the_message(
    tmp_path: Path,
) -> None:
    """15 of the corpus's 51 dropping pairs did, two of them losing 188 of 188.

    It changes nothing about the finding -- same code, same severity -- which is
    why it is a sentence in the message rather than a second code.
    """
    target = tmp_path / "target"
    before = "".join(f'help_{n}: "html/a.md"\n' for n in range(11))
    target = shelf(target, {"1-0-0": before, "2-0-0": 'help_0: "html/a.md"\n'})

    findings = csh_mod.check_regression(product_of(target))

    assert findings[0].count == 10
    assert findings[0].message.startswith("10 of 1-0-0's 11 -- the map was re-keyed: ")


def test_the_message_names_five_and_counts_the_rest(tmp_path: Path) -> None:
    """The register carries the magnitude in `count`; `csh report --since` carries
    the detail. The message is the bridge and it is bounded."""
    target = tmp_path / "target"
    before = "".join(f'help_{n}: "html/a.md"\n' for n in range(8))
    shelf(target, {"1-0-0": before, "2-0-0": 'help_0: "html/a.md"\n'})

    findings = csh_mod.check_regression(product_of(target))

    assert findings[0].count == 7
    assert findings[0].message.endswith(
        "help_1, help_2, help_3, help_4, help_5 and 2 more"
    )


def test_an_identifier_that_moved_to_another_page_is_carried_and_never_reported(
    tmp_path: Path,
) -> None:
    """1,084 of 8,425 survivors (12.9%) retarget between adjacent versions, in 81
    of 317 pairs. That is pages being renamed, and the Help button still works."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/old.md"\n',
        "2-0-0": 'help_1: "doc/new.md"\n',
    })
    entry = product_of(target)

    assert csh_mod.check_regression(entry) == []
    assert csh_mod.coverage(entry).diffs[0].retargeted == ("help_1",)


def test_versions_are_ordered_numerically_so_ten_comes_after_nine(tmp_path: Path) -> None:
    """`natural_version_key` over the dashed published segment: it splits on digit
    runs and compares them numerically, so `10-4-0` sorts above `9-3-0`. Sorted as
    strings the pair would invert and the drop would be blamed on the older
    folder."""
    target = tmp_path / "target"
    shelf(target, {
        "9-3-0": 'help_1: "html/a.md"\nhelp_2: "html/b.md"\n',
        "10-4-0": 'help_1: "html/a.md"\n',
    })

    findings = csh_mod.check_regression(product_of(target))

    assert [f.version for f in findings] == ["10-4-0"]


def test_two_doc_classes_are_two_sequences_and_never_compared_across(
    tmp_path: Path,
) -> None:
    """A product's `user-guides` 2-0-0 is not the successor of its `online-help`
    1-0-0. They are different documents that happen to share a slug."""
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "html/a.md"\n'}, doc_class="online-help",
            segment="1-0-0")
    publish(target, {"csh.yml": 'help_2: "html/b.md"\n'}, doc_class="user-guides",
            segment="2-0-0")

    entry = product_of(target)

    assert csh_mod.pairs(entry) == []
    assert csh_mod.check_regression(entry) == []


def test_coverage_counts_the_shelf_without_a_terminal(tmp_path: Path) -> None:
    """What `csh report` prints, computed where it can be tested."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/a.md#top"\nhelp_2: "html/b.md"\n',
        "2-0-0": 'help_1: "html/a.md"\n',
        "3-0-0": None,
    })

    found = csh_mod.coverage(product_of(target))

    assert (found.published, found.mapped) == (3, 2)
    # The union across versions, and the distinct pages they open, anchors off.
    assert (found.identifiers, found.pages) == (2, 2)
    # Both pairs are comparable -- 2-0-0 carries a map, so 3-0-0 losing it counts
    # -- and between them they lose help_2 and then help_1.
    assert (found.comparable, found.dropped) == (2, 2)


# -- driver.py -------------------------------------------------------------------


def test_an_api_reference_folder_is_checked_for_metadata_and_nothing_else(
    tmp_path: Path,
) -> None:
    """Copied Javadoc. 496 of 499 ship their own frame set, and walking them would
    dominate a run to report defects in somebody else's generator."""
    target = tmp_path / "target"
    folder = publish(target, tree=RESOURCES, doc_class="api-references")
    (folder / "index.html").write_text('<a href="gone.html">x</a>\n', encoding="utf-8")
    (folder / "stray.md").write_text("[gone](nowhere.md)\n", encoding="utf-8")

    result = Validator(target).check_folder(only(target))

    assert result.findings == []
    assert result.report.files == 0


def test_a_part_folder_yields_one_note_and_no_other_finding(tmp_path: Path) -> None:
    """However broken its contents -- the swap deliberately refused to publish it."""
    target = tmp_path / "target"
    publish(target)
    residue = target / TREE / "en-us" / SLUG / "online-help" / "1-1-0.part"
    residue.mkdir(parents=True)
    (residue / "a.md").write_text("[gone](nowhere.md)\n", encoding="utf-8")

    collected: list = []
    validator = Validator(target)
    validator._record = collected.extend  # type: ignore[method-assign]
    stats = validator.run()

    assert codes(collected) == ["SYNC_RESIDUE"]
    assert REGISTRY["SYNC_RESIDUE"].severity is Severity.NOTE
    assert stats.residue == 1


def test_the_external_pass_is_not_run_without_a_fetcher(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The external pass is reached only when a fetcher is handed over.

    Asserted by making the pass itself explode: the URLs are still collected and
    counted, which is the behaviour the report depends on, and nothing walks them.
    """
    target = tmp_path / "target"
    publish(target, {"a.md": "[s](https://example.com/a)\n"})

    def explode(urls, fetch):  # pragma: no cover - the assertion is that it is not called
        raise AssertionError(f"checked {urls} without --check-external")

    monkeypatch.setattr("docushift.validation.driver.links.check_external", explode)
    validator = Validator(target)
    stats = validator.run()

    assert stats.external_checked == 0
    assert validator.context.external == {"https://example.com/a"}


def test_the_flag_builds_the_only_http_session_there_is(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """"No network without the flag" as a property of the code, not a promise:
    with the flag off there is no session to make a call with."""
    target = tmp_path / "target"
    publish(target, {"html/a.md": "[s](https://example.com/a)\n"})
    built: list[str] = []

    def session(crawl, accept="*/*"):
        built.append(accept)
        raise AssertionError("a session was built")

    monkeypatch.setattr("docushift.utils.http.build_session", session)

    assert invoke(runner, tmp_path, target).exit_code == 0
    assert built == []


def test_a_clean_published_folder_produces_nothing(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": 'items:\n  - title: "A"\n    path: "html/a.md"\n',
            "html/a.md": "# A\n\n![shot](media/s.png)\n\n[b](b.md#top)\n",
            "html/media/s.png": "x",
            "html/b.md": "# Top\n",
        },
    )

    result = Validator(target).check_folder(only(target))

    assert result.findings == []


def test_the_run_carries_the_drop_as_a_count_not_a_row_per_identifier(
    tmp_path: Path,
) -> None:
    """§7.6 is a product-level question -- it needs two version folders -- so the
    driver asks it beside the drop-down check rather than inside the per-folder
    pass, and sums the magnitude off the finding's `count`."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "html/a.md"\nhelp_2: "html/b.md"\nhelp_3: "html/c.md"\n',
        "2-0-0": 'help_1: "html/a.md"\n',
    })

    collected: list = []
    validator = Validator(target)
    validator._record = collected.extend  # type: ignore[method-assign]
    stats = validator.run()

    assert "CSH_IDENTIFIER_DROPPED" in codes(collected)
    assert sum(1 for c in codes(collected) if c == "CSH_IDENTIFIER_DROPPED") == 1
    assert stats.dropped == 2


# -- the command -----------------------------------------------------------------


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


def invoke(runner: CliRunner, root: Path, target: Path, *argv: str):
    return runner.invoke(
        main, ["--root", str(root), "validate", "--target-dir", str(target), *argv], color=False
    )


def test_validate_exits_zero_on_a_clean_tree_and_one_on_a_broken_one(
    runner: CliRunner, tmp_path: Path
) -> None:
    """The one gating command in the tool (§7.4)."""
    target = tmp_path / "target"
    publish(target, {"html/a.md": "# A\n"})

    assert invoke(runner, tmp_path, target).exit_code == 0

    (target / TREE / "en-us" / SLUG / "online-help" / "1-0-0" / "html" / "a.md").write_text(
        "# A\n\n![shot](media/missing.png)\n", encoding="utf-8"
    )
    result = invoke(runner, tmp_path, target)

    assert result.exit_code == 1
    assert "LINK_BROKEN" in result.output


def test_a_finding_reaches_the_terminal_as_itself(runner: CliRunner, tmp_path: Path) -> None:
    """A finding is machine output and must survive printing byte for byte.

    Rich substitutes `:shortcode:` by default, and `:100:` is 💯 -- so a finding on
    line 100 printed `a.md💯` with the line number gone. Silently on a UTF-8
    terminal; on the cp1252 console a piped Windows run gets, it took the whole
    command down with a `UnicodeEncodeError` *after* the validation had finished
    (`planning.md` Phase 17c). Square brackets in a path went the same way, eaten
    as rich markup.

    The link is on line 100 on purpose. Both halves are asserted at once because
    they are one bug -- untrusted text interpolated into a markup string.
    """
    target = tmp_path / "target"
    publish(target, {"html/a[1].md": "# A\n" + "\n" * 98 + "![shot](media/missing.png)\n"})

    result = invoke(runner, tmp_path, target)

    assert result.exit_code == 1
    assert "a[1].md:100" in result.output
    assert "\U0001f4af" not in result.output


def test_warnings_alone_do_not_change_the_exit_code(runner: CliRunner, tmp_path: Path) -> None:
    """1,626 unmatched anchors in the sample. An 11.6% rate cannot gate."""
    target = tmp_path / "target"
    publish(target, {"html/a.md": "# A\n\n[x](a.md#nope)\n"})

    result = invoke(runner, tmp_path, target)

    assert result.exit_code == 0
    assert "ANCHOR_MISSING" in result.output


def test_a_selection_that_matches_nothing_exits_one(runner: CliRunner, tmp_path: Path) -> None:
    """The same rule the four stage commands took in 7a."""
    target = tmp_path / "target"
    publish(target)

    result = invoke(runner, tmp_path, target, "--product", "not-a-product")

    assert result.exit_code == 1
    assert "No published version folders match" in result.output


def test_dry_run_lists_the_selection_and_reads_no_file(
    runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "target"
    publish(target, {"html/a.md": "[gone](nowhere.md)\n"})

    def forbidden(*args, **kwargs):  # pragma: no cover - the assertion is the absence
        raise AssertionError("--dry-run read a file")

    monkeypatch.setattr(Path, "read_text", forbidden)
    result = invoke(runner, tmp_path, target, "--dry-run")

    assert result.exit_code == 0
    assert "Would validate (1)" in result.output


def test_report_run_last_reads_back_what_validate_wrote(
    runner: CliRunner, tmp_path: Path
) -> None:
    """The cross-check 7a closed on, and the reason 7b comes after it.

    Exported rather than read off the terminal: the console summary is a table
    that wraps, and the claim being made is that the *row* survived the round
    trip through `findings`, message and all.
    """
    target = tmp_path / "target"
    publish(target, {"html/a.md": "![shot](media/missing.png)\n"})
    export = tmp_path / "report.md"

    assert invoke(runner, tmp_path, target).exit_code == 1
    result = runner.invoke(
        main,
        ["--root", str(tmp_path), "report", "--run", "last", "--export", str(export)],
        color=False,
    )

    assert result.exit_code == 0
    written = export.read_text(encoding="utf-8")
    assert "LINK_BROKEN" in written
    assert "media/missing.png is not in this version folder" in written
    assert f"{TREE}/en-us/{SLUG}/online-help/1-0-0/html/a.md:1" in written


# -- the csh command group -------------------------------------------------------


def csh_cli(runner: CliRunner, root: Path, target: Path, *argv: str):
    return runner.invoke(
        main, ["--root", str(root), "csh", *argv, "--target-dir", str(target)], color=False
    )


def test_csh_list_prints_each_identifier_with_whether_its_target_is_there(
    runner: CliRunner, tmp_path: Path
) -> None:
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "a.md"\nhelp_2: "gone.md"\n', "a.md": "# A\n"})

    result = csh_cli(runner, tmp_path, target, "list")

    assert result.exit_code == 0
    assert "help_1" in result.output and "help_2" in result.output
    assert "yes" in result.output and "no" in result.output


def test_csh_list_by_identifier_names_the_versions_that_do_not_carry_it(
    runner: CliRunner, tmp_path: Path
) -> None:
    """The query the command exists for: "the Help button for X is broken in the
    new version" -- where did it go, across the whole shelf, in one call."""
    target = tmp_path / "target"
    shelf(target, {"1-0-0": 'help_1: "a.md"\n', "2-0-0": 'help_9: "a.md"\n'})

    result = csh_cli(runner, tmp_path, target, "list", "--identifier", "help_1")

    assert result.exit_code == 0
    assert "1-0-0" in result.output
    assert "does not carry help_1" in result.output


def test_csh_list_reports_a_case_only_near_miss_rather_than_matching_it(
    runner: CliRunner, tmp_path: Path
) -> None:
    """`GatewayInstances` and `gatewayInstances` are two live help targets in the
    corpus (§9.1). Folding them here is how one Help button answers for the other."""
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'GatewayInstances: "a.md"\n', "a.md": "# A\n"})

    result = csh_cli(runner, tmp_path, target, "list", "--identifier", "gatewayinstances")

    assert result.exit_code == 0
    assert "differs only in case" in result.output


def test_csh_report_counts_coverage_and_the_drop(runner: CliRunner, tmp_path: Path) -> None:
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "a.md"\nhelp_2: "b.md"\n',
        "2-0-0": 'help_1: "a.md"\n',
    })

    result = csh_cli(runner, tmp_path, target, "report")

    assert result.exit_code == 0
    assert "2 of 2 published version folder(s) carry a help map" in result.output
    # The summary line wraps at the console width, so the claim is made on the
    # halves rather than on a sentence that may have a newline through it.
    assert "1 comparable pair(s)" in result.output
    assert "identifier(s) dropped" in result.output


def test_csh_report_since_names_every_identifier_the_finding_only_counts(
    runner: CliRunner, tmp_path: Path
) -> None:
    """The register carries the magnitude, the command carries the detail --
    including the retargeting that is deliberately not a finding."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "old.md"\nhelp_2: "b.md"\n',
        "2-0-0": 'help_1: "new.md"\nhelp_3: "c.md"\n',
    })

    result = csh_cli(runner, tmp_path, target, "report", "--since", "1.0.0")

    assert result.exit_code == 0
    assert "1 dropped" in result.output and "help_2" in result.output
    assert "1 added" in result.output and "help_3" in result.output
    assert "1 retargeted" in result.output


def test_csh_report_since_a_version_with_nothing_below_it_says_so(
    runner: CliRunner, tmp_path: Path
) -> None:
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "a.md"\n', "a.md": "# A\n"})

    result = csh_cli(runner, tmp_path, target, "report", "--since", "1.0.0")

    assert result.exit_code == 0
    assert "No published version in this selection has 1-0-0 directly below it" in result.output


def test_csh_validate_warns_on_a_drop_and_still_exits_zero(
    runner: CliRunner, tmp_path: Path
) -> None:
    """16% of the corpus's version upgrades drop at least one identifier. A gate
    that fails on that is a gate nobody runs."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "a.md"\nhelp_2: "a.md"\n',
        "2-0-0": 'help_1: "a.md"\n',
    })
    for segment in ("1-0-0", "2-0-0"):
        publish(target, {"a.md": "---\ncsh:\n  - help_1\n  - help_2\n---\n\n# A\n"},
                segment=segment)

    result = csh_cli(runner, tmp_path, target, "validate")

    assert result.exit_code == 0
    assert "CSH_IDENTIFIER_DROPPED" in result.output


def test_csh_validate_gates_on_a_map_pointing_at_a_file_that_is_not_there(
    runner: CliRunner, tmp_path: Path
) -> None:
    """§7.4's one rule, unchanged: exit 1 if and only if an error was recorded."""
    target = tmp_path / "target"
    publish(target, {"csh.yml": 'help_1: "gone.md"\n'})

    result = csh_cli(runner, tmp_path, target, "validate")

    assert result.exit_code == 1
    assert "LINK_BROKEN" in result.output


def test_csh_validate_and_validate_cannot_disagree(runner: CliRunner, tmp_path: Path) -> None:
    """Both call `validation/csh.py`, which is the only thing in the tool that reads
    a help map or compares two. Asserted rather than commented."""
    target = tmp_path / "target"
    shelf(target, {
        "1-0-0": 'help_1: "a.md"\nhelp_2: "a.md"\n',
        "2-0-0": 'help_1: "a.md"\n',
    })
    for segment in ("1-0-0", "2-0-0"):
        publish(target, {"a.md": "---\ncsh:\n  - help_1\n  - help_2\n---\n\n# A\n"},
                segment=segment)

    both = csh_cli(runner, tmp_path, target, "validate")
    full = invoke(runner, tmp_path, target)

    assert both.exit_code == 0 and full.exit_code == 0
    assert "CSH_IDENTIFIER_DROPPED" in both.output
    assert "CSH_IDENTIFIER_DROPPED" in full.output


def test_a_csh_selection_that_matches_nothing_exits_one(
    runner: CliRunner, tmp_path: Path
) -> None:
    """The same rule the four stage commands took in 7a, and `validate` in 7b."""
    target = tmp_path / "target"
    publish(target)

    result = csh_cli(runner, tmp_path, target, "report", "--product", "not-a-product")

    assert result.exit_code == 1


def test_the_resources_tree_is_not_walked_for_a_help_map(
    runner: CliRunner, tmp_path: Path
) -> None:
    """`transforms/csh.py` writes `csh.yml` into the Markdown output root, which
    `sync` places in the docs tree and nowhere else. Walking the sibling would
    double `csh report`'s rows to print zeroes."""
    target = tmp_path / "target"
    publish(target, tree=RESOURCES, doc_class="api-references")

    result = csh_cli(runner, tmp_path, target, "report")

    assert result.exit_code == 1
    assert "docs tree" in result.output


# -- the published redirect map, one level up (Phase 20d.1) -----------------------
#
# The per-version map above is Reframe's record, resolved relative to the folder
# it sits in. This is the map a reader is actually 301'd through, so it is checked
# against the whole target -- and it is the file whose `to` can name a version
# folder other than its own.


def map_of(target: Path, doc_class: str = "online-help"):
    from docushift.validation import artifacts
    from docushift.validation.tree import tree_names, walk

    entry = walk(target)[0]
    return artifacts.check_redirect_map(
        entry, entry.path / doc_class, target, tree_names(target)
    )


def published_map(target: Path, *entries: str, doc_class: str = "online-help") -> None:
    (target / TREE / "en-us" / SLUG / doc_class / "redirects.yml").write_text(
        redirects(*entries), encoding="utf-8"
    )


def test_a_published_redirect_resolving_to_a_file_in_the_target_is_clean(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_map(
        target,
        entry(f"us/en/{SLUG}/online-help/1-0-0/html/old.html",
              f"us/en/{SLUG}/online-help/1-0-0/html/new.html#old"),
    )

    assert map_of(target) == []


def test_a_published_redirect_to_a_page_the_target_does_not_hold_is_an_error(
    tmp_path: Path,
) -> None:
    """The entry a reader is actually served. `LINK_BROKEN`, the code `toc.yml` and
    the per-version map already use -- two codes for one condition would make
    `report --code LINK_BROKEN` miss half the broken links."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_map(
        target,
        entry(f"us/en/{SLUG}/online-help/1-0-0/html/old.html",
              f"us/en/{SLUG}/online-help/1-0-0/html/gone.html#old"),
    )

    findings = map_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "which this target does not hold" in findings[0].message
    assert REGISTRY["LINK_BROKEN"].severity is Severity.ERROR


def test_a_redirect_out_of_this_target_is_not_resolved(tmp_path: Path) -> None:
    """A hand-added row `sync` carried through verbatim precisely so that nothing
    here has to adjudicate it. Same rule the page checker applies to an absolute
    link, reached the same way."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_map(
        target,
        entry("legacy/widget.html", "https://elsewhere.example.com/widget"),
        entry(f"us/en/{SLUG}/online-help/1-0-0/html/old.html",
              "us/en/some-other-product/online-help/1-0-0/a.html"),
    )

    assert map_of(target) == []


def test_a_host_on_the_row_does_not_stop_it_being_resolved(tmp_path: Path) -> None:
    """`validate` has the target and not the config, so it cannot know what
    `publish_base_url` was when the map was rendered. It does not need to: the tree
    name is the first path segment either way."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_map(
        target,
        entry(f"https://docs.example.com/us/en/{SLUG}/online-help/1-0-0/html/old.html",
              f"https://docs.example.com/us/en/{SLUG}/online-help/1-0-0/html/gone.html"),
    )

    assert codes(map_of(target)) == ["LINK_BROKEN"]


def test_a_percent_encoded_published_redirect_resolves_to_its_decoded_file(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"html/release notes.md": "# Notes\n"})
    published_map(
        target,
        entry(f"us/en/{SLUG}/online-help/1-0-0/html/old.html",
              f"us/en/{SLUG}/online-help/1-0-0/html/release%20notes.html"),
    )

    assert map_of(target) == []


def test_a_published_map_that_will_not_parse_is_named_and_not_read_further(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    (target / TREE / "en-us" / SLUG / "online-help" / "redirects.yml").write_text(
        "redirects:\n- to: only-one-key.md\n", encoding="utf-8"
    )

    findings = map_of(target)

    assert codes(findings) == ["ARTIFACT_UNPARSED"]
    assert "sync leaves it alone" in findings[0].message


def test_a_doc_class_with_no_published_map_reports_nothing(tmp_path: Path) -> None:
    """Every product that has not opted in to publishing merged, which is all of
    them. Absence is not a finding."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})

    assert map_of(target) == []


# -- the published origin map (Phase 22) ------------------------------------------
#
# Same `to` side, same contract, same code. The `from` side is checked by nothing
# here or anywhere: it is a live docs.tibco.com URL, and the only honest test of
# one is a network fetch, which `validate` does not make.


def origin_map_of(target: Path, doc_class: str = "online-help"):
    from docushift.validation import artifacts
    from docushift.validation.tree import tree_names, walk

    entry = walk(target)[0]
    return artifacts.check_redirect_map(
        entry, entry.path / doc_class, target, tree_names(target), "301.yml"
    )


def published_origins(target: Path, *entries: str, doc_class: str = "online-help") -> None:
    (target / TREE / "en-us" / SLUG / doc_class / "301.yml").write_text(
        redirects(*entries), encoding="utf-8"
    )


def test_an_origin_redirect_landing_on_a_published_page_is_clean(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_origins(
        target,
        entry("https://docs.tibco.com/pub/ems/1.0.0/doc/html/old.htm",
              f"us/en/{SLUG}/online-help/1-0-0/html/new.html#old"),
    )

    assert origin_map_of(target) == []


def test_an_origin_redirect_to_a_page_the_target_does_not_hold_is_an_error(
    tmp_path: Path,
) -> None:
    """The cutover's own failure mode: the old URL stops working on schedule and
    the new one was never published, so the reader gets a 301 into a 404."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_origins(
        target,
        entry("https://docs.tibco.com/pub/ems/1.0.0/doc/html/old.htm",
              f"us/en/{SLUG}/online-help/1-0-0/html/gone.html#old"),
    )

    findings = origin_map_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "docs.tibco.com" in findings[0].message


def test_the_live_url_on_the_left_is_never_resolved_against_the_target(
    tmp_path: Path,
) -> None:
    """Every row's `from` is an absolute URL on somebody else's host, so a checker
    that resolved it would report `LINK_BROKEN` on every row of a correct map."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_origins(
        target,
        entry("https://docs.tibco.com/pub/ems/1.0.0/doc/html/nowhere.htm",
              f"us/en/{SLUG}/online-help/1-0-0/html/new.html"),
    )

    assert origin_map_of(target) == []


def test_an_unparseable_origin_map_names_the_file_it_is_actually_about(
    tmp_path: Path,
) -> None:
    """`301.yml`, not `redirects.yml`. A message naming the sibling would send a
    writer to a file that is fine."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    (target / TREE / "en-us" / SLUG / "online-help" / "301.yml").write_text(
        "redirects:\n- to: only-one-key.md\n", encoding="utf-8"
    )

    findings = origin_map_of(target)

    assert codes(findings) == ["ARTIFACT_UNPARSED"]
    assert "301.yml" in findings[0].message


def test_a_doc_class_with_no_origin_map_reports_nothing(tmp_path: Path) -> None:
    """Sixteen of seventeen products, until someone declares their URL shape."""
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})

    assert origin_map_of(target) == []


# -- a hand-edited artifact that is not UTF-8 (Phase 34, R11-07) -------------------
#
# `sync` deliberately keeps rows it does not own in `version.yml`, so somebody's
# editor gets to save that file in whatever encoding it likes. A strict UTF-8 read
# used to raise `UnicodeDecodeError` past every `except OSError`, abort the run and
# leave every later folder unchecked.

CP1252 = "# r\u00e9vis\u00e9 by hand\n"


def run_findings(target: Path) -> list:
    collected: list = []
    validator = Validator(target)
    validator._record = collected.extend  # type: ignore[method-assign]
    validator.run()
    return collected


@pytest.mark.parametrize(
    ("name", "body"),
    [
        ("version.yml", "- title: '1.0.0'\n  path: /1-0-0\n"),
        ("redirects.yml", "redirects:\n- from: a.html\n  to: b.html\n  status: 301\n"),
        ("301.yml", "redirects:\n- from: a.html\n  to: b.html\n  status: 301\n"),
    ],
)
def test_a_doc_class_artifact_saved_in_another_encoding_is_unparsed_not_a_crash(
    tmp_path: Path, name: str, body: str
) -> None:
    target = tmp_path / "target"
    publish(target, {"page.md": "# Page\n"})
    (target / TREE / "en-us" / SLUG / "online-help" / name).write_bytes(
        (CP1252 + body).encode("cp1252"))

    found = run_findings(target)

    assert [(f.code, f.path.rsplit("/", 1)[-1]) for f in found] == [("ARTIFACT_UNPARSED", name)]


@pytest.mark.parametrize(
    "name", ["metadata.yml", "toc.yml", "redirects.yml", "csh.yml", "301.yml"])
def test_a_version_artifact_saved_in_another_encoding_is_unparsed_not_a_crash(
    tmp_path: Path, name: str
) -> None:
    target = tmp_path / "target"
    folder = publish(target, {"page.md": "# Page\n"})
    (folder / name).write_bytes((CP1252 + "x: 1\n").encode("cp1252"))

    found = run_findings(target)

    assert ("ARTIFACT_UNPARSED", f"{name}") in [
        (f.code, f.path.rsplit("/", 1)[-1]) for f in found]


def test_an_index_saved_in_another_encoding_is_still_read(tmp_path: Path) -> None:
    """`index.md` is a page, and pages are read with replacement everywhere else."""
    target = tmp_path / "target"
    folder = publish(target, doc_class="user-guides")
    (folder / "guide.pdf").write_bytes(b"%PDF")
    (folder / "index.md").write_bytes(("# Guides r\u00e9vis\u00e9s\n\n[g](guide.pdf)\n")
                                      .encode("cp1252"))

    assert run_findings(target) == []


# -- two reads that skipped `long_path` (Phase 34, R11-09) -------------------------
#
# The class behind the 60 false `LINK_BROKEN` already fixed in
# `check_redirect_map`: past 260 characters an unprefixed `exists()` answers False
# and an unprefixed read fails, for a file that is really there.

# Twelve segments of twenty-two characters: past MAX_PATH under any tmp_path.
DEEP = "/".join(["segment_of_some_length"] * 12)


def test_a_tree_rooted_link_to_a_file_past_260_characters_resolves(tmp_path: Path) -> None:
    from docushift.utils.longpath import long_path

    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    deep = long_path(api / DEEP)
    deep.mkdir(parents=True)
    (deep / "index.html").write_text("<html></html>", encoding="utf-8")
    reference = f"{RESOURCES}/en-us/{SLUG}/api-references/1-0-0/{DEEP}/index.html"
    publish(target, {"guide.md": f"[api]({reference})\n"})

    report, _ = links_of(target, only_docs(target))

    assert report.findings == []


def test_a_help_page_past_260_characters_has_its_frontmatter_read(tmp_path: Path) -> None:
    from docushift.utils.longpath import long_path

    target = tmp_path / "target"
    folder = publish(target, {"csh.yml": f'help_1: "{DEEP}/a.md"\n'})
    deep = long_path(folder / DEEP)
    deep.mkdir(parents=True)
    (deep / "a.md").write_text("---\ncsh: help_1\n---\n\n# A\n", encoding="utf-8")

    assert csh_of(target) == []


# -- case-exact on every platform, for every check (Phase 34, R11-04, R11-08) ------
#
# The target is published to a case-sensitive host. Two existence checks still
# went through the filesystem, which folds case on Windows, and every anchor was
# lower-cased on both sides before it was compared.


def test_a_tree_rooted_link_differing_only_in_case_is_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "Index.html").write_text("<html></html>", encoding="utf-8")
    reference = f"{RESOURCES}/en-us/{SLUG}/api-references/1-0-0/index.html"
    publish(target, {"guide.md": f"[api]({reference})\n"})

    report, _ = links_of(target, only_docs(target))

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert "differs only in case from" in report.findings[0].message
    assert "1-0-0/Index.html" in report.findings[0].message


def test_a_tree_rooted_link_differing_in_a_directory_name_is_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references", segment="1-0-0")
    (api / "Docs").mkdir()
    (api / "Docs" / "index.html").write_text("<html></html>", encoding="utf-8")
    reference = f"{RESOURCES}/en-us/{SLUG}/api-references/1-0-0/docs/index.html"
    publish(target, {"guide.md": f"[api]({reference})\n"})

    report, _ = links_of(target, only_docs(target))

    assert codes(report.findings) == ["LINK_BROKEN"]
    assert "differs only in case" in report.findings[0].message


def test_a_tree_rooted_fragment_is_checked_against_the_page_it_names(tmp_path: Path) -> None:
    """300 of p35's 820 tree-rooted links carry a fragment, and none was checked."""
    target = tmp_path / "target"
    publish(target, {"guide.md": "# Guide\n\n## Install\n"}, slug="other",
            product_metadata=PRODUCT_METADATA)
    base = f"{TREE}/en-us/other/online-help/1-0-0/guide.md"
    publish(target, {"a.md": f"[ok]({base}#install)\n[gone]({base}#nowhere)\n"})
    folder = next(f for e in walk(target) if e.slug == SLUG for f in e.versions)

    report, _ = links_of(target, folder)

    assert codes(report.findings) == ["ANCHOR_MISSING"]
    assert "#nowhere" in report.findings[0].message
    assert (report.fragments, report.anchors_matched) == (2, 1)


def test_a_published_redirect_differing_only_in_case_is_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"html/page.md": "# Page\n"})
    published_map(
        target,
        entry(f"us/en/{SLUG}/online-help/1-0-0/html/old.html",
              f"us/en/{SLUG}/online-help/1-0-0/html/PAGE.html#page"),
    )

    findings = map_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "differs only in case from" in findings[0].message


def test_an_anchor_differing_only_in_case_is_missing_and_says_so(tmp_path: Path) -> None:
    """Browsers match a fragment to an id case-sensitively, and every heading slug
    is lower case. On p35 no matched fragment depended on the folding."""
    target = tmp_path / "target"
    publish(target, {"a.md": "# Top\n\n## Install\n\n[s](#Install)\n[o](b.md#Top)\n",
                     "b.md": "# Top\n"})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_MISSING", "ANCHOR_MISSING"]
    assert all("differs only in case from #" in f.message for f in report.findings)
    assert (report.fragments, report.anchors_matched) == (2, 0)


def test_toc_redirect_and_csh_anchors_are_compared_case_exactly(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": 'docs:\n  - title: "A"\n    url: "a.md#Install"\n',
            "redirects.yml": redirects(entry("old.md", "a.md#Install")),
            "csh.yml": 'help_1: "a.md#Install"\n',
            "a.md": "---\ncsh: help_1\n---\n\n# A\n\n## Install\n",
        },
    )

    found = artifacts_of(target) + csh_of(target)

    assert len(found) == 3
    assert all("differs only in case from #install" in f.message for f in found)


# -- the per-version origin map (Phase 34, R11-05) ---------------------------------
#
# `301.yml` in a version folder has the same `to` side as Reframe's
# `redirects.yml`, relative to the folder, and nothing read it: neither its file
# half nor its anchor half was checked anywhere, while the doc-class copy's
# docstring said its anchors were "checked by the per-version map".

ORIGIN = "https://docs.tibco.com/pub/widget/1.0.0/doc/html/old.htm"


def test_a_per_version_origin_row_landing_on_no_section_is_an_anchor_missing(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"301.yml": redirects(entry(ORIGIN, "about.md#gone")),
                     "about.md": "# About\n"})

    findings = artifacts_of(target)

    assert codes(findings) == ["ANCHOR_MISSING"]
    assert findings[0].path.endswith("1-0-0/301.yml")


def test_a_per_version_origin_row_to_a_missing_page_is_a_link_broken(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"301.yml": redirects(entry(ORIGIN, "Gone.md")), "gone.md": "# Gone\n"})

    findings = artifacts_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "differs only in case from gone.md" in findings[0].message


def test_a_per_version_origin_map_that_resolves_is_silent(tmp_path: Path) -> None:
    """The `from` is a live docsite URL, never resolved here and never 'shadowed'."""
    target = tmp_path / "target"
    publish(target, {"301.yml": redirects(entry(ORIGIN, "about.md#about"),
                                          entry("about.md", "about.md#about")),
                     "about.md": "# About\n"})

    assert artifacts_of(target) == []


# -- published path length (Phase 34, R11-06) --------------------------------------
#
# Only `sync` measured it, so a tree synced before that guard, or by another
# machine, validated clean with a file no Windows reader can open.


def test_a_published_file_past_260_characters_is_an_error(tmp_path: Path) -> None:
    from docushift.utils.longpath import long_path

    target = tmp_path / "target"
    folder = publish(target, {"page.md": "# Page\n"})
    deep = long_path(folder / DEEP)
    deep.mkdir(parents=True)
    (deep / "a.png").write_bytes(b"x")

    result = Validator(target).check_folder(only(target))

    assert codes(result.findings) == ["PATH_TOO_LONG"]
    assert result.findings[0].path.endswith(f"{DEEP}/a.png")
    assert REGISTRY["PATH_TOO_LONG"].severity is Severity.ERROR


def test_a_long_path_in_an_api_reference_folder_is_a_note(tmp_path: Path) -> None:
    """Phase 67: an API reference is published as shipped, past 260 on purpose,
    so it is one note per folder and never an error."""
    from docushift.utils.longpath import long_path

    target = tmp_path / "target"
    api = publish(target, tree=RESOURCES, doc_class="api-references")
    deep = long_path(api / DEEP)
    deep.mkdir(parents=True)
    (deep / "index.html").write_text("x", encoding="utf-8")

    assert codes(Validator(target).check_folder(only(target)).findings) == ["API_PATH_LONG"]
    assert REGISTRY["API_PATH_LONG"].severity is Severity.NOTE


# -- a same-page fragment landing on an earlier topic's heading (Phase 34, R11-02) --
#
# A merged page carries every topic's headings, and duplicates are renumbered
# `-1`, `-2` in document order. `#import`, written inside the second topic, still
# resolves -- to the *first* topic's Import heading. Existence was all that was
# checked, so EMS 10.5.1's three such links passed.

MERGED = (
    "# Kafka\n\n## Export\n\n## Import\n\nFirst topic.\n\n"
    "# Another topic\n\n## Import\n\nSee [import](#import) below.\n"
)


def test_a_fragment_with_a_same_titled_heading_between_it_and_its_target_is_named(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(target, {"a.md": MERGED})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_WRONG_HEADING"]
    finding = report.findings[0]
    assert finding.path.endswith("a.md:13")
    assert "#import-1" in finding.message and "line 5" in finding.message
    assert REGISTRY["ANCHOR_WRONG_HEADING"].severity is Severity.WARNING
    # It still resolves; the count says so and the warning says where.
    assert report.anchors_matched == 1


@pytest.mark.parametrize(
    "text",
    [
        # The link sits before the duplicate: the first heading is the nearest.
        "# P\n\n## Example\n\nSee [e](#example).\n\n## Example\n",
        # The link names the renumbered heading explicitly.
        "# P\n\n## Import\n\n## Import\n\nSee [i](#import-1).\n",
        # A heading whose own text ends in a number is not a twin.
        "# P\n\n## Step\n\n## Step 1\n\nSee [s](#step).\n",
    ],
)
def test_a_fragment_whose_target_is_the_nearest_heading_of_that_title_is_silent(
    tmp_path: Path, text: str
) -> None:
    target = tmp_path / "target"
    publish(target, {"a.md": text})

    report, _ = links_of(target)

    assert report.findings == []


# -- the same guide published twice (Phase 34, R11-01) -----------------------------
#
# SFAS 1.2.0 ships every guide twice (`Tib_sfas_*` and `html/Tib_sfas_*`), both in
# `toc.yml` under the same titles, 96 pages that are two copies of 48. Nothing
# compared one entry with another, so it validated with no finding at all.

GUIDE = "# Installation\n\nInstall the enabler.\n"


def test_sibling_entries_with_one_title_opening_identical_pages_are_named(
    tmp_path: Path,
) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": (
                'docs:\n  - title: "Installation"\n    url: "html/guide/installation.md"\n'
                '  - title: "Installation"\n    url: "guide/installation.md"\n'
            ),
            "html/guide/installation.md": "---\ntitle: Installation\n---\n\n" + GUIDE,
            "guide/installation.md": "---\ntitle: Installation\nguide: x\n---\n\n" + GUIDE,
        },
    )

    findings = artifacts_of(target)

    assert codes(findings) == ["TOC_ENTRY_DUPLICATED"]
    assert "html/guide/installation.md" in findings[0].message
    assert findings[0].path.endswith("1-0-0/toc.yml")
    assert REGISTRY["TOC_ENTRY_DUPLICATED"].severity is Severity.WARNING


def test_duplicates_are_found_at_any_depth_and_in_the_old_toc_dialect(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(
        target,
        {
            "toc.yml": (
                'items:\n  - title: "Docs"\n    path: "index.md"\n    children:\n'
                '      - title: "Docs home"\n        path: "index.md"\n'
                '      - title: "Docs home"\n        path: "lvindex.md"\n'
            ),
            "index.md": GUIDE,
            "lvindex.md": GUIDE,
        },
    )

    assert codes(artifacts_of(target)) == ["TOC_ENTRY_DUPLICATED"]


@pytest.mark.parametrize(
    ("second_url", "files"),
    [
        # One title, two pages that say different things: EMS's two "Message
        # Translation" topics. Possibly a mis-title, not provably a duplicate.
        ("b.md", {"a.md": GUIDE, "b.md": "# Installation\n\nSomething else.\n"}),
        # One title, two sections of one page: a mis-titled entry, which is a
        # different defect from a guide published twice.
        ("a.md#other", {"a.md": GUIDE + "\n## Other\n"}),
    ],
)
def test_one_title_on_pages_that_differ_is_not_a_duplicate(
    tmp_path: Path, second_url: str, files: dict[str, str]
) -> None:
    target = tmp_path / "target"
    toc = (
        'docs:\n  - title: "Installation"\n    url: "a.md"\n'
        f'  - title: "Installation"\n    url: "{second_url}"\n'
    )
    publish(target, {"toc.yml": toc, **files})

    assert artifacts_of(target) == []


# -- Phase 68: published maps name the page from the repo root -------------------

ROOT = f"/en-us/{SLUG}/online-help/1-0-0/"


def test_a_repo_rooted_product_origin_row_is_resolved_like_a_served_one(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"html/new.md": "# New\n"})
    published_origins(target, entry(ORIGIN, f"{ROOT}html/new.md#old"),
                      entry(ORIGIN + "?2", f"{ROOT}html/gone.md#old"))

    findings = origin_map_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "html/gone.md" in findings[0].message


def test_a_repo_rooted_per_version_origin_row_is_checked_against_its_folder(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"301.yml": redirects(entry(ORIGIN, f"{ROOT}about.md#about"),
                                          entry(ORIGIN + "?2", f"{ROOT}about.md#gone")),
                     "about.md": "# About\n"})

    assert codes(artifacts_of(target)) == ["ANCHOR_MISSING"]


def test_a_repo_rooted_csh_value_resolves_against_its_folder(tmp_path: Path) -> None:
    target = tmp_path / "target"
    publish(target, {"csh.yml": f'"help_1": "{ROOT}html/a.md"\n"help_2": "{ROOT}html/gone.md"\n',
                     "html/a.md": "---\ncsh:\n  - \"help_1\"\n  - \"help_2\"\n---\n\n# A\n"})

    findings = csh_of(target)

    assert codes(findings) == ["LINK_BROKEN"]
    assert "help_2 -> html/gone.md" in findings[0].message


def test_an_unfiled_page_keeps_its_identifiers_without_a_map_entry(tmp_path: Path) -> None:
    """`sync` drops help entries into `unfiled/` (2026-10-29); the page's own
    frontmatter still names them, and that is not a mismatch."""
    target = tmp_path / "target"
    publish(target, {"guide/unfiled/a.md": "---\ncsh:\n  - \"help_1\"\n---\n\n# A\n"})

    assert csh_of(target) == []


def test_a_fragment_to_a_heading_holding_code_names_the_heading_with_its_code(
    tmp_path: Path,
) -> None:
    """DOCOPS-362/363. The checker slugged the code-masked title, as the writer
    did, so the two agreed on `#using-the-------------------function` and the
    reader's renderer on neither. Both read the title as written now."""
    target = tmp_path / "target"
    publish(target, {"a.md": (
        "# Top\n\n## Using the `array.forEach()` Function\n\n"
        "[good](#using-the-arrayforeach-function)\n"
        "[old](#using-the-------------------function)\n"
    )})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_MISSING"]
    assert "#using-the-------------------function" in report.findings[0].message
    assert refs.headings("## Run `x.py`\n") == {"run-xpy": (1, "run-xpy")}


def test_an_anchor_id_spanning_lines_is_an_error(tmp_path: Path) -> None:
    """DOCOPS-343. Twelve EMS pages reached staging with one and no finding; AEM
    served each cut short after it. One in a code sample is content."""
    target = tmp_path / "target"
    publish(target, {"a.md": (
        "# Top\n\nprose\n\n"
        '<a id="Certificate_EncodingsConstant_\n   _Value_\n   _TIBEMS_SSL"></a><a id="ok"></a>\n\n'
        '```\n<a id="x\ny"></a>\n```\n\n<a id="tibdg proxy shed"></a>\n'
    )})

    report, _ = links_of(target)

    assert codes(report.findings) == ["ANCHOR_ID_SPLIT"]
    assert report.findings[0].path.endswith("a.md:5")
    assert REGISTRY["ANCHOR_ID_SPLIT"].severity is Severity.ERROR


# -- Phase 80: product folders AEM can serve ----------------------------------------

LONG = "tibco-activematrix-businessworks-plug-in-for-apache-cassandra"  # 61


def _run(target: Path, product: str | None = None):
    from docushift.reporting.findings import FindingsRun

    run = FindingsRun("validate")
    Validator(target, findings=run).run(product=product)
    return [f for f in run.all if f.code == "PUBLISH_NAME_TOO_LONG"]


def test_a_product_folder_over_50_characters_is_an_error(tmp_path: Path) -> None:
    publish(tmp_path, slug=LONG)
    publish(tmp_path, slug="tibco-bw-plugin-apache-kafka")

    (found,) = _run(tmp_path)

    assert REGISTRY["PUBLISH_NAME_TOO_LONG"].severity is Severity.ERROR
    assert found.slug == LONG
    assert found.path == f"{TREE}/en-us/{LONG}"
    assert f"'{LONG[:50]}'" in found.message
    assert "same address" not in found.message


def test_two_folders_sharing_their_first_50_characters_are_named_together(tmp_path: Path) -> None:
    """Cassandra and Kafka both become `...-plug-in-for-apach`: one address, in any repo."""
    kafka = "tibco-activematrix-businessworks-plug-in-for-apache-kafka"
    publish(tmp_path, slug=LONG)
    publish(tmp_path, slug=kafka, tree=RESOURCES, segment="", doc_class="archives")

    found = _run(tmp_path, product=LONG)  # a scoped run still sees the other folder

    assert [f.slug for f in found] == [LONG]
    assert f"served at the same address as {kafka}" in found[0].message


def test_a_folder_of_exactly_50_characters_is_served(tmp_path: Path) -> None:
    publish(tmp_path, slug="x" * 50)

    assert _run(tmp_path) == []


# -- Phase 83: the committed tree (DOCOPS-374) --------------------------------------


def test_a_target_on_disk_in_its_case_but_committed_in_another_is_link_case_uncommitted(
    tmp_path: Path,
) -> None:
    """The disk resolves the link; git, with core.ignorecase, kept the old folder case."""
    import shutil
    import subprocess

    if shutil.which("git") is None:  # pragma: no cover
        pytest.skip("git not available")

    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(target / TREE), *args], check=True, capture_output=True)

    target = tmp_path / "target"
    folder = publish(target, {"page.md": "# Page\n\n![a](resources/a.png)\n",
                              "Resources/a.png": "png",
                              "toc.yml": "- title: Page\n  url: page.md\n"})
    git("init", "-q")
    git("config", "core.ignorecase", "true")
    git("add", "-A")
    (folder / "Resources").rename(folder / "aside")
    (folder / "aside").rename(folder / "resources")

    result = Validator(target).check_folder(only(target))

    found = [f for f in result.findings if f.code == "LINK_CASE_UNCOMMITTED"]
    assert len(found) == 1 and "LINK_BROKEN" not in codes(result.findings)
    assert found[0].path.endswith("page.md:3")
    assert "resources/a.png" in found[0].message and "Resources/a.png" in found[0].message
    assert REGISTRY["LINK_CASE_UNCOMMITTED"].severity is Severity.ERROR

    git("rm", "-r", "--cached", "-q", "--", "en-us")
    git("add", "--", "en-us")
    assert "LINK_CASE_UNCOMMITTED" not in codes(Validator(target).check_folder(only(target)).findings)
