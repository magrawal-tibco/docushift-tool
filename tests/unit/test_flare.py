"""Unit tests for the MadCap Flare engine (planning.md Phase 5b).

Every fixture here is a miniature output root -- `Data/HelpSystem.xml`, a TOC in
JavaScript, and a handful of topics -- because that is the unit the engine works
in and because most of §5.1's rules are only visible at that scale: which file is
a topic depends on the TOC, which page is the landing page depends on the
manifest, and whether a cross-reference becomes a link depends on what the rest
of the root turned out to contain.

The assertions are on the *corpus's* rules, not on MadCap's markup in general.
Each one is a claim `architecture.md` §5.1 makes with a number attached, and the
tests that look oddly specific -- the `t[0]` label alignment, the two roots
sharing a path, the support page picked from the TOC rather than by name -- are
the ones where the tempting implementation is wrong on real input.
"""

import json
from collections.abc import Mapping
from pathlib import Path, PurePosixPath

import pytest

from docushift.engines.base import ConversionContext, Unit, is_legal_label
from docushift.engines.flare import (
    CONTENT_SELECTOR,
    FlareEngine,
    autonum_label,
)
from docushift.engines.flare_toc import parse_define, read_manifest, read_toc, tree_files
from docushift.engines.roots import find_output_roots
from docushift.models import SourceEngine
from docushift.reporting.findings import FindingsRun
from docushift.sync import apirefs
from docushift.transforms.assets import AssetCopier
from docushift.transforms.markdown import parse

# -- fixtures in the small ------------------------------------------------------


def build(directory: Path, files: Mapping[str, str]) -> Path:
    for name, text in files.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return directory


def define(payload: object) -> str:
    """One AMD module. `json` emits a valid JavaScript object literal."""
    return f"define({json.dumps(payload)});\n"


def manifest(toc: str = "Data/Tocs/Default.js", default_url: str = "", alias: str = "") -> str:
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<CatapultHelpSystem Toc="{toc}" DefaultUrl="{default_url}" Alias="{alias}" />\n'
    )


def toc_files(tree: list, entries: Mapping[str, dict], name: str = "Default") -> dict[str, str]:
    """A tree file and its single chunk payload, as every corpus root ships them."""
    return {
        f"Data/Tocs/{name}.js": define(
            {"tree": {"n": tree}, "numchunks": 1, "prefix": f"{name}_Chunk"}
        ),
        f"Data/Tocs/{name}_Chunk0.js": define(dict(entries)),
    }


def topic(title: str, body: str = "<p>Body.</p>") -> str:
    """One MadCap topic: the container, inside it the layout wrapper, then content."""
    return (
        f"<html><head><title>{title} - truncated by MadCap</title></head><body>"
        f"<div role='main' id='mc-main-content'>"
        f"<div class='topic-frame'><h1>{title}</h1>{body}</div>"
        f"<div id='feedback-survey'><a href='javascript:void(0);'>Was this helpful?</a></div>"
        "</div></body></html>"
    )


def page(body: str) -> str:
    """A page with the container and nothing else in it."""
    return f"<html><body><div role='main' id='mc-main-content'>{body}</div></body></html>"


# Past the hero furniture a landing page is *rich* in 351 of 676 roots and *light*
# in 270; only the 55 hero-only ones get a stub. So the fixture's prose has to be
# real prose -- a one-line placeholder would trip the hero-only branch and every
# landing test would be testing the stub instead.
LANDING_PROSE = (
    "<p>Everything you need to install, configure and operate the server is "
    "collected here, starting with the release notes and the installation guide.</p>"
)


# -- running one tree -----------------------------------------------------------


class Run:
    """One conversion of one extracted tree, with its units and its findings."""

    def __init__(self, units: list[Unit], findings: FindingsRun, tree: Path,
                 context: ConversionContext):
        self.units = units
        self.findings = findings
        self.tree = tree
        self.context = context

    @property
    def unit(self) -> Unit:
        return self.units[0]

    def document(self, relative: str, unit: Unit | None = None):
        target = unit or self.unit
        for document in target.documents:
            if str(document.relative) == relative:
                return document
        raise AssertionError(f"{relative} not among {[str(d.relative) for d in target.documents]}")

    def body(self, relative: str, unit: Unit | None = None) -> str:
        return self.document(relative, unit).body

    def codes(self) -> dict[str, int]:
        tally: dict[str, int] = {}
        for finding in self.findings.all:
            tally[finding.code] = tally.get(finding.code, 0) + finding.count
        return tally


def published(tree: Path, roots: list[Path]) -> dict[Path, str]:
    """The URL map the driver builds and hands to the context (6e)."""
    return apirefs.url_map(
        tree, roots, "https://docs.example.com",
        "en-us-tib-x-userdocs-resources", "en-us", "prod", "1-0-0",
    )


def run(tmp_path: Path, files: Mapping[str, str], *, api_roots: tuple[str, ...] = (),
        product_name: str = "", publish: bool = False) -> Run:
    """Converts every output root in a tree, the way the driver does.

    `publish` hands the context the URL map the driver builds in 6e. Off by default,
    which is also production's state for a version with no API tree: an empty map
    means the rewrite does not fire, not that it fires with a broken address.
    """
    tree = build(tmp_path / "tree", files)
    output = tmp_path / "out"
    findings = FindingsRun("convert")
    roots = [tree / name for name in api_roots]
    context = ConversionContext(
        tree=tree,
        output=output,
        engine=SourceEngine.FLARE,
        slug="prod",
        version="1.0.0",
        product_name=product_name,
        api_roots=roots,
        api_urls=published(tree, roots) if publish else {},
        output_roots=find_output_roots(tree, SourceEngine.FLARE),
        findings=findings,
    )
    engine = FlareEngine()
    units = []
    for root in engine.units(context):
        name = root.relative_to(tree).as_posix()
        context.assets = AssetCopier(root, SourceEngine.FLARE, output / name if name else output)
        units.append(engine.convert_unit(context, root))
    return Run(units, findings, tree, context)


# A root that most tests start from: three topics, a TOC that files two of them,
# and a landing page in `_templates/`.
def basic() -> dict[str, str]:
    files = {
        "html/Data/HelpSystem.xml": manifest(default_url="_templates/Home.htm"),
        "html/_templates/Home.htm": topic("Product", LANDING_PROSE),
        "html/Content/intro.htm": topic("Introduction"),
        "html/Content/guide/deep.htm": topic("Deep dive"),
    }
    declared = toc_files(
        [{"i": 1}, {"i": 2}],
        {
            "Content/intro.htm": {"i": [1], "t": ["Intro"], "b": [""]},
            "Content/guide/deep.htm": {"i": [2], "t": ["Deep"], "b": ["section"]},
        },
    )
    files.update({f"html/{name}": text for name, text in declared.items()})
    return files


# -- the TOC reader (§5.1.4) ----------------------------------------------------


def test_the_toc_is_parsed_as_a_literal_and_never_executed() -> None:
    """Single quotes, unquoted keys and `\\u0027` escapes -- and no JS engine."""
    text = (
        "require(['jquery']);\n"
        "define({tree:{n:[{i:1,n:[{i:2}]}]},'numchunks':1,name:'Author\\u0027s guide'});"
    )

    assert parse_define(text) == {
        "tree": {"n": [{"i": 1, "n": [{"i": 2}]}]},
        "numchunks": 1,
        "name": "Author's guide",
    }


def test_a_file_that_is_not_an_amd_module_reads_as_nothing() -> None:
    assert parse_define("window.toc = {a: 1};") is None
    assert parse_define("define(") is None


def test_the_kth_id_takes_the_kth_label(tmp_path: Path) -> None:
    """`i`/`t`/`b` are parallel arrays; `t[0]` for every id relabels 60 corpus nodes."""
    build(tmp_path, toc_files(
        [{"i": 1}, {"i": 2}, {"i": 3}],
        {"Content/shared.htm": {"i": [1, 2, 3],
                                "t": ["First position", "Second position", "Third"],
                                "b": ["", "later", ""]}},
    ))

    toc = read_toc(tmp_path / "Data/Tocs/Default.js")

    assert [node.entry.label for node in toc.nodes] == [
        "First position", "Second position", "Third",
    ]
    assert [node.entry.anchor for node in toc.nodes] == ["", "later", ""]
    assert {node.entry.path for node in toc.nodes} == {"Content/shared.htm"}


def test_a_ragged_array_and_an_unmatched_id_are_counted(tmp_path: Path) -> None:
    """0 of 37,598 sampled entries are ragged, so a ragged one is news."""
    build(tmp_path, toc_files(
        [{"i": 1}, {"i": 2}, {"i": 99}],
        {"Content/a.htm": {"i": [1, 2], "t": ["Only one"], "b": []}},
    ))

    toc = read_toc(tmp_path / "Data/Tocs/Default.js")

    assert toc.ragged == 1
    assert toc.unmatched == 1
    assert [node.entry.label for node in toc.nodes] == ["Only one", "", ""]


def test_a_headless_node_keeps_its_label_and_loses_its_path(tmp_path: Path) -> None:
    build(tmp_path, toc_files(
        [{"i": 1, "n": [{"i": 2}]}],
        {"___": {"i": [1], "t": ["Concepts"], "b": [""]},
         "Content/a.htm": {"i": [2], "t": ["A"], "b": [""]}},
    ))

    toc = read_toc(tmp_path / "Data/Tocs/Default.js")

    assert toc.nodes[0].entry.label == "Concepts"
    assert toc.nodes[0].entry.path == ""
    assert toc.nodes[0].children[0].entry.path == "Content/a.htm"


def test_a_bare_tree_array_reads_the_same_as_a_wrapped_one(tmp_path: Path) -> None:
    build(tmp_path, {
        "Data/Tocs/Default.js": define({"tree": [{"i": 1}], "numchunks": 1,
                                        "prefix": "Default_Chunk"}),
        "Data/Tocs/Default_Chunk0.js": define({"Content/a.htm": {"i": [1], "t": ["A"], "b": [""]}}),
    })

    toc = read_toc(tmp_path / "Data/Tocs/Default.js")

    assert [node.entry.label for node in toc.nodes] == ["A"]


def test_a_malformed_toc_reads_as_an_empty_one_rather_than_raising(tmp_path: Path) -> None:
    build(tmp_path, {"Data/Tocs/Default.js": "define({tree:{n:[{i:1},"})

    toc = read_toc(tmp_path / "Data/Tocs/Default.js")

    assert toc.nodes == []
    assert read_toc(tmp_path / "Data/Tocs/Absent.js").nodes == []


def test_chunk_payloads_are_not_tree_files(tmp_path: Path) -> None:
    build(tmp_path, {
        "Data/Tocs/Default.js": "", "Data/Tocs/Default_Chunk0.js": "",
        "Data/Tocs/_HTML_gateway.js": "", "Data/Tocs/notes.txt": "",
    })

    # A set, not a list: `Path` sorts case-insensitively on Windows and not on
    # Linux, and the ordering that matters -- declared tree first -- is the
    # engine's, applied to this list rather than expressed by it.
    assert {path.name for path in tree_files(tmp_path)} == {"Default.js", "_HTML_gateway.js"}


def test_an_unreadable_manifest_or_declared_toc_is_reported(tmp_path: Path) -> None:
    """Both used to come back empty with no word; only `TOC_ORPHAN` showed it (R5-12)."""
    broken_toc = basic()
    broken_toc["html/Data/Tocs/Default.js"] = "define({tree:{n:[{i:1},"
    assert run(tmp_path / "toc", broken_toc).codes()["TOC_UNREADABLE"] == 1

    broken_manifest = basic()
    broken_manifest["html/Data/HelpSystem.xml"] = "<CatapultHelpSystem Toc="
    assert run(tmp_path / "manifest", broken_manifest).codes()["TOC_UNREADABLE"] == 1

    assert "TOC_UNREADABLE" not in run(tmp_path / "fine", basic()).codes()


def test_only_a_file_with_a_tree_is_read_as_a_toc(tmp_path: Path) -> None:
    """11 helper scripts and 6 `*_Chunk0_ja.js` payloads sit beside the trees (R5-12).

    Read as trees, the payloads are empty trees and the scripts fail to parse;
    neither is a second navigation, and neither is a failure to report.
    """
    files = basic()
    files["html/Data/Tocs/apply_fr.js"] = "function apply() { return 1; }"
    files["html/Data/Tocs/Default_Chunk0_ja.js"] = define(
        {"Content/intro.htm": {"i": [1], "t": ["はじめに"], "b": [""]}}
    )

    result = run(tmp_path, files)

    assert [node.label for node in result.unit.nav] == ["Intro", "Deep"]
    assert "TOC_UNREADABLE" not in result.codes()


def test_the_manifest_is_read_by_attribute_and_forward_slashed(tmp_path: Path) -> None:
    build(tmp_path, {"Data/HelpSystem.xml": (
        '<?xml version="1.0"?><CatapultHelpSystem Toc="Data\\Tocs\\Default.js" '
        'DefaultUrl="/_templates/Home.htm" Alias="Data\\Alias.xml" />'
    )})

    found = read_manifest(tmp_path)

    assert found is not None
    assert (found.toc, found.default_url) == ("Data/Tocs/Default.js", "_templates/Home.htm")


def test_an_absent_or_unparseable_manifest_is_none(tmp_path: Path) -> None:
    assert read_manifest(tmp_path) is None
    build(tmp_path, {"Data/HelpSystem.xml": "<CatapultHelpSystem"})
    assert read_manifest(tmp_path) is None


# -- the unit of work (§5.1.1) --------------------------------------------------


def test_a_flare_tree_with_no_manifest_is_reported_and_not_converted(tmp_path: Path) -> None:
    """The 5 partial outputs: MadCap topics, no runtime, so no root boundary."""
    result = run(tmp_path, {"html/Content/intro.htm": topic("Introduction")})

    assert result.units == []
    assert "OUTPUT_ROOT_MISSING" in result.codes()


def test_the_innermost_output_root_owns_its_files(tmp_path: Path) -> None:
    """153 corpus roots nest; stopping at the first drops 22,456 topics."""
    files = {
        "html/Data/HelpSystem.xml": manifest(),
        "html/Content/outer.htm": topic("Outer"),
        "html/Subsystems/admin/Data/HelpSystem.xml": manifest(),
        "html/Subsystems/admin/Content/inner.htm": topic("Inner"),
    }
    files.update({f"html/{k}": v for k, v in toc_files([], {}).items()})

    result = run(tmp_path, files)
    outer, inner = result.units

    assert [str(d.relative) for d in outer.documents] == ["Content/outer.md"]
    assert [str(d.relative) for d in inner.documents] == ["Content/inner.md"]
    assert outer.skipped["nested-output-root"] == 1


def test_a_link_into_another_output_root_of_the_version_is_kept(tmp_path: Path) -> None:
    """`tp/1.1.0`: 92 of 109 "dangling" links targeted topics its nested
    `Subsystems/*` roots convert, and 1,332 such links across 18 versions became
    plain text (R5-08). A link across roots is emitted between the two published
    subtrees; one to a topic no root converts is still `TOPIC_LINK_DANGLING`."""
    files = {
        "html/Data/HelpSystem.xml": manifest(),
        "html/Content/outer.htm": topic("Outer", (
            "<p><a href='../Subsystems/admin/Content/inner.htm#s1'>Inner</a> "
            "<a href='../Subsystems/admin/Content/absent.htm'>Absent</a></p>"
        )),
        "html/Subsystems/admin/Data/HelpSystem.xml": manifest(),
        "html/Subsystems/admin/Content/inner.htm": topic(
            "Inner", "<p><a href='../../../Content/outer.htm'>Back</a></p>"
        ),
    }
    files.update({f"html/{k}": v for k, v in toc_files([], {}).items()})

    result = run(tmp_path, files)
    outer, inner = result.units

    assert "[Inner](../Subsystems/admin/Content/inner.md#s1)" in result.body("Content/outer.md", outer)
    assert "[Back](../../../Content/outer.md)" in result.body("Content/inner.md", inner)
    assert "Absent" in result.body("Content/outer.md", outer)
    assert "absent.md" not in result.body("Content/outer.md", outer)
    assert result.codes()["TOPIC_LINK_DANGLING"] == 1


def test_two_roots_sharing_a_relative_path_both_convert_it(tmp_path: Path) -> None:
    """30,736 paths are shared between two roots of one version; ~15% differ."""
    files = {}
    for name, release in (("html", "9.3.1"), ("html2", "9.3.2")):
        files[f"{name}/Data/HelpSystem.xml"] = manifest()
        files[f"{name}/release-notes/new-features.htm"] = topic(f"New in {release}")
        files.update({f"{name}/{k}": v for k, v in toc_files([], {}).items()})

    result = run(tmp_path, files)
    first, second = result.units

    assert (first.name, second.name) == ("html", "html2")
    assert result.document("release-notes/new-features.md", first).title == "New in 9.3.1"
    assert result.document("release-notes/new-features.md", second).title == "New in 9.3.2"


def test_output_mirrors_the_source_tree_so_colliding_stems_survive(tmp_path: Path) -> None:
    """Stems collide 6.0% inside one root, so flat output loses topics."""
    files = {
        "html/Data/HelpSystem.xml": manifest(),
        "html/Content/install/setup.htm": topic("Install setup"),
        "html/Content/config/setup.htm": topic("Config setup"),
    }
    files.update({f"html/{k}": v for k, v in toc_files([], {}).items()})

    result = run(tmp_path, files)

    assert sorted(str(d.relative) for d in result.unit.documents) == [
        "Content/config/setup.md", "Content/install/setup.md",
    ]


# -- what is a topic (§5.1.9) ---------------------------------------------------


def test_generated_directories_and_runtime_stubs_are_skipped_but_home_is_not(
    tmp_path: Path,
) -> None:
    """The predecessor's `skip_filenames`, minus its `Home.htm` entry."""
    files = basic()
    files["html/Resources/frame.htm"] = topic("Frame")
    files["html/_globalpages/global.htm"] = topic("Global")
    files["html/Content/Default.htm"] = topic("Stub")
    files["html/Content/Default_CSH.htm"] = topic("Stub")

    result = run(tmp_path, files)

    assert result.unit.skipped["generated-directory"] == 2
    assert result.unit.skipped["runtime-stub"] == 2
    assert result.unit.landing == PurePosixPath("_templates/Home.md")
    assert result.document("_templates/Home.md").title == "Product"


def test_runtime_stubs_named_after_the_project_are_stubs(tmp_path: Path) -> None:
    """`<stem>.htm` and `<stem>_CSH.htm` beside `<stem>.mcwebhelp` (R5-10).

    278 of them in 139 roots, none with a container: each raised a false
    `CONTENT_MISSING`, and a link to one would emit a `.md` never written.
    """
    files = basic()
    files["html/platform-ct.mcwebhelp"] = "<CatapultWebHelp />"
    stub = "<html data-mc-runtime-file-type='Default;TriPane'><body>frameset</body></html>"
    files["html/platform-ct.htm"] = stub
    files["html/platform-ct_CSH.htm"] = stub
    # The same name below the root is somebody's topic, not the runtime's.
    files["html/Content/platform-ct.htm"] = topic("Control Tower")

    result = run(tmp_path, files)

    assert result.unit.skipped["runtime-stub"] == 2
    assert "CONTENT_MISSING" not in result.codes()
    assert result.document("Content/platform-ct.md").title == "Control Tower"


def test_a_topic_named_like_a_stub_below_the_root_is_a_topic(tmp_path: Path) -> None:
    """EMS 10.4-10.5's `users-guide/default.htm`, the "default" overflow policy.

    In the TOC and marked `Topic`, it was skipped by name alone (DOCOPS-349), as
    was ibi's `INDEX.htm`. The root's own entry pages are stubs whatever they say;
    below the root a frameset (even one in the TOC), a redirect, and a marked page
    no TOC lists (FOCUS 9.3.4's `Content/_globalpages/index.htm`) still are.
    """
    marked = topic("default").replace("<html>", "<html data-mc-runtime-file-type='Topic'>")
    files = basic()
    files.update({
        "html/Default.htm": marked.replace("'Topic'", "'Default;TriPane'"),
        "html/Default_CSH.htm": marked.replace("'Topic'", "'CSH'"),
        "html/index.htm": marked,
        "html/users-guide/default.htm": marked,
        "html/users-guide/INDEX.htm": marked.replace("default", "INDEX"),
        "html/old/index.html": "<html><head><meta http-equiv='refresh' content='0; url=../Default.htm'/>"
                               "</head><body></body></html>",
        "html/frames/Default.htm": "<html data-mc-runtime-file-type='Default;TriPane'>"
                                   "<frameset><frame src='a.htm'/></frameset></html>",
        "html/Content/_globalpages/index.htm": marked,
    })
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1}, {"i": 2}, {"i": 3}],
        {
            "users-guide/default.htm": {"i": [1], "t": ["default"], "b": [""]},
            "users-guide/INDEX.htm": {"i": [2], "t": ["INDEX"], "b": [""]},
            "frames/Default.htm": {"i": [3], "t": ["Frames"], "b": [""]},
        },
    ).items()})

    result = run(tmp_path, files)

    assert result.unit.skipped["runtime-stub"] == 6
    assert result.document("users-guide/default.md").title == "default"
    assert result.document("users-guide/INDEX.md").title == "INDEX"
    assert result.codes().get("NAV_NODE_DROPPED") == 1
    assert "CONTENT_MISSING" not in result.codes()


def test_the_localized_subtree_is_skipped_and_counted(tmp_path: Path) -> None:
    """8,004 files, and the corpus's only localized tree."""
    files = basic()
    files["html/ja/Content/intro.htm"] = topic("はじめに")

    result = run(tmp_path, files)

    assert result.unit.skipped["localized-subtree"] == 1
    assert result.codes()["LOCALIZED_TREE_SKIPPED"] == 1


def test_an_api_tree_is_skipped_by_the_marker_predicate_and_not_by_its_name(
    tmp_path: Path,
) -> None:
    """The same `is_api_reference()` Stage 4 counted with -- 8,078 files, 56 versions."""
    files = basic()
    files["html/api/javadoc/index-all.html"] = "<html><body>Javadoc</body></html>"
    files["html/api/javadoc/Foo.html"] = "<html><body>class Foo</body></html>"

    skipped = run(tmp_path, files, api_roots=("html/api/javadoc",))
    assert skipped.unit.skipped["api-reference"] == 2
    assert "CONTENT_MISSING" not in skipped.codes()

    # Without the recorded roots the same files are a *report line*, never a guess:
    # the name `javadoc` decides nothing here, which is the whole point of §6.3.
    unrecorded = run(tmp_path, files)
    assert unrecorded.codes()["CONTENT_MISSING"] == 2
    assert unrecorded.unit.skipped["no-content-container"] == 2


def test_a_template_is_converted_when_the_toc_points_at_it(tmp_path: Path) -> None:
    """1,737 TOC entries across 660 of 676 roots point into `_templates/`."""
    files = basic()
    files["html/_templates/Legal.htm"] = topic("Legal and Third-Party Notices")
    files["html/_templates/Unused.htm"] = topic("Unused")
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1}, {"i": 2}],
        {"Content/intro.htm": {"i": [1], "t": ["Intro"], "b": [""]},
         "_templates/Legal.htm": {"i": [2], "t": ["Legal"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)

    assert result.document("_templates/Legal.md").title == "Legal and Third-Party Notices"
    assert result.unit.skipped["unreferenced-template"] == 1


# -- content, chrome and titles (§5.1.6) ---------------------------------------


def test_there_is_one_content_selector_and_a_miss_is_a_report_line(tmp_path: Path) -> None:
    """4,656 of 4,660; the predecessor's fallbacks convert non-Flare files instead."""
    files = basic()
    files["html/Content/other.htm"] = "<html><body><div id='content'><h1>Other</h1></div></body></html>"

    result = run(tmp_path, files)

    assert [str(d.relative) for d in result.unit.documents if d.relative.name == "other.md"] == []
    assert result.unit.skipped["no-content-container"] == 1
    assert result.codes()["CONTENT_MISSING"] == 1


def bare_topic(title: str, body: str = "<p>Body.</p>") -> str:
    """A MadCap topic built by a skin that puts content straight in `<body>`.

    The Statistica LTS roots (`dsc-stat/14.1.0/StatLTSReleases`): runtime type
    `Topic`, a frameset link, and no `#mc-main-content`.
    """
    return (
        "<html data-mc-runtime-file-type='Topic'><head><title>x</title></head>"
        "<body class='refbody'><p class='MCWebHelpFramesetLink MCWebHelpFramesetLinkTop'>"
        "<a href='../Default.htm#Content/x.htm'>Open topic with navigation</a></p>"
        f"<h1 class='referencetitle'>{title}</h1><div class='section'>{body}</div></body></html>"
    )


def test_a_root_built_without_the_container_converts_from_the_body_and_says_so_once(
    tmp_path: Path,
) -> None:
    """10 Statistica roots: every topic was `CONTENT_MISSING`, one at a time (R5-09).

    The landing page under `_templates/` carries the container, as in 14.2.0, and
    does not count: the skin's templates do not show how the topics were built.
    """
    files = basic()
    files["html/Content/intro.htm"] = bare_topic("Introduction", "<p>Visible prose.</p>")
    files["html/Content/guide/deep.htm"] = bare_topic("Deep dive")

    result = run(tmp_path, files)

    body = result.body("Content/intro.md")
    assert body == "# Introduction\n\nVisible prose."
    assert result.document("Content/guide/deep.md").title == "Deep dive"
    assert "CONTENT_MISSING" not in result.codes()
    fallback = [f for f in result.findings.all if f.code == "CONTENT_BODY_FALLBACK"]
    assert len(fallback) == 1 and fallback[0].count == 2


def test_one_bare_topic_in_a_root_built_with_the_container_is_still_missing(
    tmp_path: Path,
) -> None:
    """The fallback is a root's shape, not a per-file second chance (§5.1.6)."""
    files = basic()
    files["html/Content/stray.htm"] = bare_topic("Stray")

    result = run(tmp_path, files)

    assert result.codes()["CONTENT_MISSING"] == 1
    assert "CONTENT_BODY_FALLBACK" not in result.codes()


# -- source topics shipped in the output (Phase 41) ----------------------------


def source_topic(body: str) -> str:
    """A Flare topic as authored, copied into the output by the build.

    `designer-user/Link_Tile_8207.htm` in Client 9.3.2: an XML declaration, the
    MadCap namespace, no runtime marker, no container.
    """
    return (
        '\ufeff<?xml version="1.0" encoding="utf-8"?>\n'
        '<html xmlns:MadCap="http://www.madcapsoftware.com/Schemas/MadCap.xsd" class="concept">'
        f"<head><title>x</title></head><body>{body}</body></html>"
    )


def built_terms() -> str:
    """A built topic showing one variable's value and the build's conditions."""
    return topic("Built", (
        "<p>Use <span class='mc-variable ibi-productNames.focus-3rd variable'>FOCUS</span>.</p>"
        "<p data-mc-conditions='Product.focus'>Kept alone.</p>"
        "<p data-mc-conditions='Product.webfocus,Product.focus'>Shared.</p>"
    ))


def test_a_shipped_source_topic_is_converted_and_finished_from_its_built_siblings(
    tmp_path: Path,
) -> None:
    """FOCUS 9.3.0 `DisplayFormats114`: linked, planned, and dropped until Phase 41."""
    files = basic()
    files["html/Content/intro.htm"] = built_terms()
    files["html/Content/raw.htm"] = source_topic(
        "<h1>Raw page</h1>"
        "<p><MadCap:keyword term='Index entry' />Run <MadCap:variable name='ibi-productNames.focus-3rd' /> now.</p>"
        "<p MadCap:conditions='Product.focus'>For FOCUS.</p>"
        "<p MadCap:conditions='Product.webfocus'>For WebFOCUS only.</p>"
        "<p MadCap:conditions='releaseNumber.8205'>Unknown tag.</p>"
        "<p>See <MadCap:xref href='guide/deep.htm'>the deep dive</MadCap:xref>.</p>"
    )

    result = run(tmp_path, files)

    body = result.body("Content/raw.md")
    assert body.startswith("# Raw page\n\nRun FOCUS now.")
    assert "For FOCUS." in body and "Unknown tag." in body
    assert "WebFOCUS only" not in body and "Index entry" not in body
    assert "[the deep dive](guide/deep.md)" in body
    assert "CONTENT_MISSING" not in result.codes()
    [note] = [f for f in result.findings.all if f.code == "CONTENT_SOURCE_TOPIC"]
    assert note.count == 1
    assert "1 element(s) of excluded conditions removed" in note.message
    assert "left in: releaseNumber.8205" in note.message


def test_a_variable_no_built_topic_shows_is_dropped_and_counted(tmp_path: Path) -> None:
    files = basic()
    files["html/Content/raw.htm"] = source_topic(
        "<h1>Raw</h1><p>Run <MadCap:variable name='globalvar.unknown' /> now.</p>"
    )

    result = run(tmp_path, files)

    assert "Run now." in " ".join(result.body("Content/raw.md").split())
    [note] = [f for f in result.findings.all if f.code == "CONTENT_SOURCE_TOPIC"]
    assert "1 variable(s) unresolved: globalvar.unknown" in note.message


def test_an_xml_page_without_the_madcap_namespace_is_still_missing(tmp_path: Path) -> None:
    """A Javadoc page has no MadCap marker; §5.1.6 still has no fallback for it."""
    files = basic()
    files["html/Content/other.htm"] = (
        '<?xml version="1.0" encoding="utf-8"?>\n<html><body><h1>Other</h1></body></html>'
    )

    result = run(tmp_path, files)

    assert result.codes()["CONTENT_MISSING"] == 1
    assert "CONTENT_SOURCE_TOPIC" not in result.codes()


def test_a_topic_that_breaks_the_renderer_is_skipped_and_the_root_still_converts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`convert_unit` never raises (base contract); one topic must not end the version (R5-15)."""
    from docushift.engines import flare

    render = flare.FlareRenderer.render

    def deep(self, node):
        if self.source.name == "deep.htm":
            raise RecursionError("maximum recursion depth exceeded")
        return render(self, node)

    monkeypatch.setattr(flare.FlareRenderer, "render", deep)

    result = run(tmp_path, basic())

    assert result.body("Content/intro.md") == "# Introduction\n\nBody."
    assert result.unit.skipped["render-error"] == 1
    assert result.codes()["CONTENT_MISSING"] == 1


def test_the_title_is_the_h1_and_the_nav_label_is_the_tocs(tmp_path: Path) -> None:
    """`<title>` is the truncated one in ~10% of topics; the labels differ in 83 of 2,512."""
    result = run(tmp_path, basic())

    assert result.document("Content/intro.md").title == "Introduction"
    assert result.unit.nav[0].label == "Intro"


def test_the_feedback_survey_goes_before_any_link_is_read(tmp_path: Path) -> None:
    """95% of topics, 47.7% of every raw href -- all of them `javascript:void(0)`."""
    body = result_body = run(tmp_path, basic()).body("Content/intro.md")

    assert "helpful" not in result_body
    assert "javascript" not in body
    assert body == "# Introduction\n\nBody."


def test_a_comment_inside_the_container_is_not_prose(tmp_path: Path) -> None:
    """bs4 makes `Comment` a `NavigableString`, so the naive walk emits its text."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<!-- TODO: rewrite this --><p>Visible.</p>"
    )

    assert "TODO" not in run(tmp_path, files).body("Content/intro.md")


def test_embedded_media_reaches_the_versions_count(tmp_path: Path) -> None:
    """The walk counts what it cannot render; the engine hands it to the driver,
    which reports it as `ELEMENT_UNRENDERED` (R8-13)."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", '<p>Watch:</p><iframe src="https://www.youtube.com/embed/x"></iframe>'
    )

    result = run(tmp_path, files)

    assert "[https://www.youtube.com/embed/x](https://www.youtube.com/embed/x)" in (
        result.body("Content/intro.md")
    )
    assert result.context.unrendered == {"iframe": 1}


# -- `data-mc-autonum` (§5.1.8) -------------------------------------------------


def test_a_note_div_carrying_a_warning_autonum_is_a_warning(tmp_path: Path) -> None:
    """The class is ambiguous and the label is not: `div.note` + `Warning:` is one."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<div class='note' data-mc-autonum='Warning: '><p>Data is lost.</p></div>",
    )

    assert "> **Warning:**\n> Data is lost." in run(tmp_path, files).body("Content/intro.md")


def test_the_note_prefix_comes_off_the_class_before_the_vocabulary_sees_it(
    tmp_path: Path,
) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<div class='noteCaution'><p>Careful.</p></div>"
    )

    assert "> **Caution:**\n> Careful." in run(tmp_path, files).body("Content/intro.md")


def test_an_unmapped_callout_falls_back_to_note_and_is_reported_once(tmp_path: Path) -> None:
    """Detection is wider than the mapping, so an unknown kind is a NOTE and a finding.

    Reported once per distinct label rather than per occurrence: the point of the
    row is *which* word was seen, and the corpus's own vocabulary is closed at six
    class names, so the row means a project stylesheet the survey did not cover.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<div class='noteBestPractice'><p>Prefer this.</p></div>"
    )
    files["html/Content/guide/deep.htm"] = topic(
        "Deep dive", "<div class='noteBestPractice'><p>And this.</p></div>"
    )

    result = run(tmp_path, files)

    assert "> **Note:**\n> Prefer this." in result.body("Content/intro.md")
    assert [f.code for f in result.findings.all].count("ALERT_LABEL_UNMAPPED") == 1


def test_an_autonum_label_carrying_markup_arrives_as_text() -> None:
    """5 of 2,174 sampled topics; left alone the label emits HTML into the prose."""
    tag = parse(
        '<p data-mc-autonum=\'<b><span class="mcFormatSize">Note: </span></b>\'>x</p>'
    ).find("p")

    assert autonum_label(tag) == "Note:"


def test_a_task_label_runs_in_before_prose_and_stands_alone_before_a_list(
    tmp_path: Path,
) -> None:
    """Task structure survives only as autonum values: `Procedure` 702, `Result` 88."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<p data-mc-autonum='{b}Before you begin{/b}'>Install the server.</p>"
        "<div data-mc-autonum='{b}Procedure{/b}'><ol><li>Open the console.</li></ol></div>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "**Before you begin** Install the server." in body
    assert "**Procedure**\n\n1. Open the console." in body


def test_an_autonum_label_is_escaped_like_text(tmp_path: Path) -> None:
    """The label is text the skin drew, and was the one text written unescaped
    beside the menu cascade (DOCOPS-360). (A `<` in it is gone already: the
    attribute is parsed as markup by `autonum_label`.)"""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<p data-mc-autonum='Step [*]: '>Open the console.</p>",
    )

    assert r"**Step \[\*\]:** Open the console." in run(tmp_path, files).body("Content/intro.md")


def test_the_rendered_autonumber_span_is_dropped_so_the_label_is_not_doubled(
    tmp_path: Path,
) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<p data-mc-autonum='{b}Result{/b}'>"
        "<span class='autonumber'><span style='font-weight: bold;'>Result </span></span>"
        "The server starts.</p>",
    )

    assert run(tmp_path, files).body("Content/intro.md").count("Result") == 1


@pytest.mark.parametrize(
    ("markup", "kept"),
    [
        # fr-fr 9.3.6 ol-analytic-process/olap14.htm: the note's text inside the label span.
        ("<div class='note' data-mc-autonum='Remarquer: '><span class='autonumber'>"
         "<span class='noteHead'>Remarquer: </span>Vous pouvez sélectionner plusieurs valeurs."
         "</span></div>", "Vous pouvez sélectionner plusieurs valeurs."),
        # fr-fr 9.3.6 html5charts/chart_specific_props114.htm: words wrapped on their own.
        ("<div class='note' data-mc-autonum='Remarquer: '><span class='autonumber'>"
         "<span class='noteHead'>Remarque : </span></span>Utilisez la propriété "
         "<span class='autonumber'>minorGrid</span> de <span class='autonumber'>yaxis</span>."
         "</div>", "Utilisez la propriété minorGrid de yaxis."),
        # fr-fr 9.3.6 securityAdmin/authn_authz34.htm: emphasis after the label stays.
        ("<div class='note' data-mc-autonum='Remarquer: '><span class='autonumber'>"
         "<span class='noteHead'>Remarquer: </span>le format <i>domaine\\ID</i> seul.</span></div>",
         "le format *domaine"),
    ],
)
def test_text_inside_a_translated_label_span_is_kept_and_the_label_is_not(
    tmp_path: Path, markup: str, kept: str,
) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic("Introduction", markup)

    body = run(tmp_path, files).body("Content/intro.md")
    assert kept in body
    assert "Remarquer: " not in body.replace("**Remarquer:**", "")


# -- the span vocabulary (§5.1.10, inherited) ----------------------------------


@pytest.mark.parametrize(
    ("markup", "expected"),
    [
        ("<span class='uicontrol'>OK</span>", "**OK**"),
        ("<span class='wintitle'>Console</span>", "**Console**"),
        ("<span class='filepath'>/etc/hosts</span>", "`/etc/hosts`"),
        ("<span class='varname'>name</span>", "*name*"),
        ("<span class='menucascade'>File &gt; Save</span>", "**File > Save**"),
        # BusinessEvents' Start-menu paths: the placeholder was written raw and read
        # as a tag (DOCOPS-360).
        ("<span class='menucascade'><span class='uicontrol'>TIBCO &gt; </span>"
         "<span class='uicontrol'>BusinessEvents <span class='varname'>&lt;version_number&gt;</span></span></span>",
         "**TIBCO > BusinessEvents &lt;version_number>**"),
        ("<code class='CodeItalic'>value</code>", "*value*"),
    ],
)
def test_the_span_vocabulary_maps_to_markdown(tmp_path: Path, markup: str, expected: str) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic("Introduction", f"<p>Click {markup} now.</p>")

    assert f"Click {expected} now." in run(tmp_path, files).body("Content/intro.md")


# -- lists that are tables (§5.1.7) --------------------------------------------


def test_an_autonumber_table_is_a_list_and_the_last_cell_is_the_item(
    tmp_path: Path,
) -> None:
    """1,321 in 7% of sampled topics; as a table each is a one-column pipe table."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table class='TableStyle-AutoNumber_p_Bullet'>"
        "<tr><td>·</td><td><p>First</p></td></tr>"
        "<tr><td>·</td><td><p>Second</p></td></tr>"
        "</table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "- First\n- Second" in body
    assert "|" not in body


def test_the_autonum_decides_ordered_not_the_class_name(tmp_path: Path) -> None:
    """`Step` and `Bullet` both appear with and without numbering."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table class='TableStyle-AutoNumber_p_Bullet'>"
        "<tr><td data-mc-autonum='{n+}. '><p>First</p></td></tr>"
        "</table>",
    )

    assert "1. First" in run(tmp_path, files).body("Content/intro.md")


def test_each_step_is_its_own_table_and_they_merge_into_one_list(tmp_path: Path) -> None:
    """Un-merged, every step restarts at 1 and every code block falls out of it."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table class='TableStyle-AutoNumber_p_Step'>"
        "<tr><td data-mc-autonum='{n+}. '><p>Run the build.</p></td></tr></table>"
        "<pre>make build</pre>"
        "<table class='TableStyle-AutoNumber_p_Step'>"
        "<tr><td data-mc-autonum='{n+}. '><p>Check the log.</p></td></tr></table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "1. Run the build." in body
    assert "2. Check the log." in body
    assert "make build" in body


def test_a_full_width_colspan_row_becomes_a_label_and_the_table_splits(
    tmp_path: Path,
) -> None:
    """One ragged table GFM cannot carry becomes a label and tables that it can."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table>"
        "<tr><td colspan='2'>Connection settings</td></tr>"
        "<tr><td>host</td><td>The server name</td></tr>"
        "</table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "**Connection settings**" in body
    assert "| host | The server name |" in body
    assert "colspan" not in body


def test_a_tables_own_target_survives_being_split_or_listed(tmp_path: Path) -> None:
    """Flare puts it between `<col>` and `<thead>`, where no row carries it away.

    Both rewrites move rows into a new element and discard the old table, so a
    target in no cell went with it -- 24 of the `ems` tree's missing anchors.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table><col/><a name='ID-00002B38'></a>"
        "<tr><td colspan='2'>Connection settings</td></tr>"
        "<tr><td>host</td><td>The server name</td></tr>"
        "</table>"
        "<table class='TableStyle-AutoNumber_p_Bullet'>"
        "<col/><a name='ID-00002D5C'></a>"
        "<tr><td>First step.</td></tr>"
        "</table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert '<a id="ID-00002B38"></a>' in body
    assert '<a id="ID-00002D5C"></a>' in body
    assert "**Connection settings**" in body
    assert "- First step." in body


def test_a_split_labels_anchor_target_survives_the_rebuild(tmp_path: Path) -> None:
    """The label's anchor target is carried out of the bold run, ahead of it.

    100 of the `ems` tree's missing anchors were an `<a name=>` inside one of
    these full-width rows -- a destination discarded while every link to it
    converted cleanly (§5.7).
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table>"
        "<tr><td colspan='2'><code><a name='tibemsd_P'></a>tibemsd </code>settings</td></tr>"
        "<tr><td>host</td><td>The server name</td></tr>"
        "</table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert '<a id="tibemsd_P"></a>' in body
    # The code formatting rides along now (R5-04), and so does the space the
    # source put inside it.
    assert "**`tibemsd` settings**" in body


def _step(number: int, text: str) -> str:
    """One `AutoNumber_p_Step` table, as EMS 10.5.1 writes it: drawn number in cell 2."""
    return (
        "<table class='AutoNumber_p_Step'><col/><col/><col/><tr><td valign='top'/>"
        f"<td class='AutoNumber_p_Step'><span>{number}. </span></td>"
        f"<td class='AutoNumber_p_Step' data-mc-autonum='{number}. '>{text}</td>"
        "</tr></table>"
    )


def test_a_procedure_interrupted_by_prose_resumes_at_its_drawn_number(tmp_path: Path) -> None:
    """EMS `Deploying-the-FTL-Server-Cluster`: step 3 came out as "1." (R5-02).

    Two `div`s of prose sit between step 2's code block and step 3, so nothing
    merges across them -- correctly -- and the third list restarted at 1.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        _step(1, "Choose two directories.") + _step(2, "Configure the server.")
        + "<pre>servers:\n  - realm:</pre>"
        "<div style='text-indent: 0.5in;'>If not specified, both default to the</div>"
        "<div style='text-indent: 0.5in;'>current working directory.</div>"
        + _step(3, "Run the FTL server executable.")
        + "<pre><code>tibftlserver -n name</code></pre>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "1. Choose two directories.\n\n2. Configure the server." in body
    assert "3. Run the FTL server executable." in body
    assert "1. Run the FTL server executable." not in body


def test_an_icon_table_is_a_callout_with_its_label(tmp_path: Path) -> None:
    """`TableStyle-IconTable`: label in cell 1, text in cell 2 (R5-03).

    GridServer Manager 7.1.1 `About_Grid_Libraries` rendered as a pipe table with
    an empty header, and the word "Note" was gone.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table class='TableStyle-IconTable' cellspacing='0'><col/><col/><tbody>"
        "<tr class='TableStyle-IconTable-Body-Body1'>"
        "<td><p class='IconNote' data-mc-autonum='Note'><span class='autonumber'>"
        "<span class='noteHead'>Note</span></span>&#160;</p></td>"
        "<td><p>If the substitution is not found in the file, the empty string is "
        "substituted.</p></td>"
        "</tr></tbody></table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "> **Note:**\n> If the substitution is not found in the file" in body
    assert "|" not in body


def test_a_colspan_heading_cell_keeps_its_link_code_and_paragraph(tmp_path: Path) -> None:
    """EMS `tibemsmsg`: the row became one bold run and the link was gone (R5-04)."""
    files = basic()
    files["html/Content/headers.htm"] = topic("Headers")
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table>"
        "<tr><td><code>tibemsMsg_Print</code></td><td>Print a message.</td></tr>"
        "<tr><td colspan='2'><b>Headers and Properties</b>"
        "<p>For details, see <code><a href='headers.htm'>Headers</a></code>.</p></td></tr>"
        "<tr><td colspan='2'><b>Use the <code>/MT</code> compiler option.</b></td></tr>"
        "<tr><td><code>tibemsMsg_ClearProperties</code></td><td>Clear.</td></tr>"
        "</table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "**Headers and Properties**\n\nFor details, see [`Headers`](headers.md)." in body
    assert "**Use the `/MT` compiler option.**" in body


def test_splitting_a_captioned_table_keeps_its_caption(tmp_path: Path) -> None:
    """EMS `tibems-status`: "Status Codes" vanished with the table (R5-05)."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table><caption><span class='tabletitle'>Status Codes</span></caption>"
        "<thead><tr><th>Constant</th><th>Code</th></tr></thead><tbody>"
        "<tr><td>TIBEMS_OK</td><td>0</td></tr>"
        "<tr><td colspan='2'>TLS</td></tr>"
        "<tr><td>TIBEMS_TLS_ERROR</td><td>51</td></tr>"
        "</tbody></table>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "**Status Codes**" in body
    assert body.index("**Status Codes**") < body.index("TIBEMS_OK")


def test_an_authored_list_never_absorbs_code_across_the_prose_after_it(
    tmp_path: Path,
) -> None:
    """ActiveSpaces `LIKE-Operator`: the example nested under a bullet (R5-07).

    The `<pre>` came ahead of the sentence that introduces it, in all six
    versions. The list is authored, and a list MadCap did not split has no
    continuation to merge.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<p>Two wildcard characters can be used: <ul><li>% (percent) - any characters</li>"
        "<li>_ (underscore) - a single character</li></ul>If the pattern needs a wildcard, "
        "specify an escape character. <pre>completed LIKE '100\\%' ESCAPE '\\'</pre></p>"
        "<ul><li>An authored item.</li></ul><pre>authored code</pre>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert body.index("specify an escape character") < body.index("completed LIKE")
    assert "\n   ```" not in body and "\n  ```" not in body
    assert "- An authored item.\n\n```\nauthored code\n```" in body


def test_a_step_list_does_not_merge_across_prose(tmp_path: Path) -> None:
    """A fake list absorbs its neighbour only when nothing but whitespace is between."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<div>" + _step(1, "Open the console.") + "Then, from a shell:"
        "<pre>make build</pre></div>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert body.index("Then, from a shell:") < body.index("make build")
    assert "1. Open the console.\n\nThen, from a shell:" in body


def test_a_merged_list_keeps_what_was_written_straight_into_it(tmp_path: Path) -> None:
    """Flogo VS Code 1.3.5 `Extension-with-Dev-Containers`: step 5's `docker commit`
    and its two sub-steps sit in an `<ol data-mc-continue>` outside any `<li>`, and
    the merge moved only the items (DOCOPS-370)."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<ol><li><p>List the containers.</p></li></ol>"
        "<ol data-mc-continue='true'><li>Commit it:</li><pre>docker commit c img</pre>"
        "<ol><li>Replace c.</li></ol></ol>"
        "<ol start='3'><li><p>Push it.</p></li></ol>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert (
        "1. List the containers.\n\n2. Commit it:\n\n   ```\n   docker commit c img\n   ```\n\n"
        "   1. Replace c.\n\n3. Push it."
    ) in body


def test_a_merged_list_keeps_a_stray_picture_and_table(tmp_path: Path) -> None:
    """Control Plane 1.20.0 `developer-hub` (`<ul><p><img/></p><li>`) and EDISIM
    6.21.0 (`<li>..</li><p>..</p><table>`) each lost them in the merge."""
    files = basic()
    files["html/Content/images/shot.png"] = "png"
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<ul><li>Import.</li></ul><ul><p><img src='images/shot.png'/></p><li>Refresh.</li></ul>"
        "<ul><li>Comparator.</li></ul><ul><li>Viewer.</li><p>Other products:</p>"
        "<table><tr><th>Product</th></tr><tr><td>Instream</td></tr></table></ul>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "- Import.\n\n![](images/shot.png)\n\n- Refresh." in body
    assert "- Viewer.\n\n  Other products:\n\n  | Product |\n  | --- |\n  | Instream |" in body


def test_a_labelled_procedure_is_never_merged_into_the_one_before(tmp_path: Path) -> None:
    """Control Plane 1.20.0 `Configuring-monitoring-for-machines`: four `<ol
    class="steps">`, each with its "Procedure" label and `<b>` title ahead of
    step 1. Merged, two titles vanished and their steps ran on as 5-7 (DOCOPS-370)."""
    def procedure(title: str, *steps: str) -> str:
        return (
            "<ol class='steps' data-mc-autonum='Procedure'><span class='autonumber'>"
            f"<span class='stephead'>Procedure</span></span><b>{title}</b>"
            + "".join(f"<li><p>{step}</p></li>" for step in steps) + "</ol>"
        )

    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        procedure("To Add an Event", "Add.", "Save.")
        + procedure("To Clear a Configuration", "Clear.")
        + "<ol><b>To Delete</b><li>Delete.</li></ol>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert (
        "**Procedure** **To Add an Event**\n\n1. Add.\n2. Save.\n\n"
        "**Procedure** **To Clear a Configuration**\n\n1. Clear.\n\n"
        "**To Delete**\n\n1. Delete."
    ) in body


def test_a_text_popup_is_kept_apart_from_the_words_around_it(tmp_path: Path) -> None:
    """`sfire-dsc/7.1.0`: "PCA Apply1This operator is deprecated" (R5-13)."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<div class='dd'><a href='guide/deep.htm'>PCA Apply</a>"
        "<a href='javascript:void(0)' class='MCTextPopup popup popupHead' "
        "style='font-size: 0.9em; vertical-align: super'>1"
        "<span class='MCTextPopupBody MCTextPopupBody_Closed popupBody' aria-hidden='true'>"
        "<span class='MCTextPopupArrow'> </span>This operator is deprecated. \n\t\t</span></a>"
        "</div>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "[PCA Apply](guide/deep.md)<sup>1</sup> (This operator is deprecated.)" in body


def test_a_table_that_gfm_cannot_carry_passes_through_with_its_links_resolved(
    tmp_path: Path,
) -> None:
    """Invariant 13 does not stop at the edge of a pipe table -- 43% take this branch."""
    files = basic()
    files["html/Content/shot.png"] = "png"
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<table><tr><td rowspan='2'><img src='shot.png'/></td>"
        "<td><a href='guide/deep.htm'>Deep</a></td></tr>"
        "<tr><td><a href='gone.htm'>Gone</a></td></tr></table>",
    )

    result = run(tmp_path, files)
    body = result.body("Content/intro.md")

    assert "<table>" in body
    assert 'src="shot.png"' in body
    assert 'href="guide/deep.md"' in body
    # The dangling one keeps its text and loses the claim that it leads somewhere.
    assert "Gone</a>" not in body and "Gone" in body
    assert PurePosixPath("Content/shot.png") in result.context.assets.copy_set


# -- links and assets (§5.1.3, invariant 13) -----------------------------------


def test_a_cross_reference_becomes_a_relative_markdown_path(tmp_path: Path) -> None:
    files = basic()
    files["html/Content/guide/deep.htm"] = topic(
        "Deep dive", "<p>See <a href='../intro.htm#section'>the introduction</a>.</p>"
    )

    body = run(tmp_path, files).body("Content/guide/deep.md")

    assert "[the introduction](../intro.md#section)" in body


def test_a_cross_reference_takes_the_files_letter_case_not_the_hrefs(tmp_path: Path) -> None:
    """`dsc-stat/14.1.0`: the href said `Statistica`, the directory `statistica` (R5-06).

    Resolved on Windows, the link 404s on GitHub and AEM, where paths are
    case-sensitive.
    """
    files = basic()
    files["html/Content/10-working-with-statistica-query/file-new.htm"] = topic("New")
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<p>See <a href='10-working-with-Statistica-query/File-New.htm#top'>New</a>.</p>",
    )

    body = run(tmp_path, files).body("Content/intro.md")

    assert "[New](10-working-with-statistica-query/file-new.md#top)" in body


def test_a_reference_to_a_topic_this_run_did_not_produce_keeps_its_text(
    tmp_path: Path,
) -> None:
    """1.7% of the corpus's topic links already point at nothing in the source."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<p>See <a href='gone.htm'>the old page</a>.</p>"
    )

    result = run(tmp_path, files)

    assert "See the old page." in result.body("Content/intro.md")
    assert result.codes()["TOPIC_LINK_DANGLING"] == 1


@pytest.mark.parametrize(
    ("href", "expected"),
    [
        ("https://docs.example/x", "[here](https://docs.example/x)"),
        ("mailto:support@example.com", "[here](mailto:support@example.com)"),
        ("javascript:void(0);", "here"),
        ("#later", "[here](#later)"),
        ("/shared/x.htm", "[here](/shared/x.htm)"),
    ],
)
def test_references_that_are_not_topic_paths_are_emitted_verbatim_or_not_at_all(
    tmp_path: Path, href: str, expected: str
) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic("Introduction", f"<p>Look <a href='{href}'>here</a>.</p>")

    assert f"Look {expected}." in run(tmp_path, files).body("Content/intro.md")


def test_an_asset_is_resolved_and_copied_by_the_same_call_and_a_topic_is_not(
    tmp_path: Path,
) -> None:
    """The copy set is what the Markdown references, and it holds no HTML."""
    files = basic()
    files["html/Content/images/shot.png"] = "png"
    files["html/Content/files/guide.pdf"] = "pdf"
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        "<p><img src='images/shot.png' alt='The console'/>"
        "<a href='files/guide.pdf'>The guide</a>"
        "<a href='guide/deep.htm'>Deep</a></p>",
    )

    result = run(tmp_path, files)
    body = result.body("Content/intro.md")

    assert "![The console](images/shot.png)" in body
    assert "[The guide](files/guide.pdf)" in body
    assert "[Deep](guide/deep.md)" in body
    assert set(result.context.assets.copy_set) == {
        PurePosixPath("Content/images/shot.png"), PurePosixPath("Content/files/guide.pdf"),
    }


def test_a_missing_image_emits_neither_link_nor_copy(tmp_path: Path) -> None:
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", "<p><img src='images/gone.png' alt='Gone'/>Text.</p>"
    )

    result = run(tmp_path, files)

    assert "Gone" not in result.body("Content/intro.md")
    assert result.context.assets.copy_set == {}
    assert result.context.assets.counts.dangling == 1


# -- the landing page (§5.1.5) --------------------------------------------------


def test_the_landing_page_is_converted_and_named_even_when_the_toc_omits_it(
    tmp_path: Path,
) -> None:
    """`DefaultUrl` resolves in 676 of 676 roots and is in no TOC in 55 of 60."""
    result = run(tmp_path, basic())

    assert result.unit.landing == PurePosixPath("_templates/Home.md")
    assert "Everything you need to install" in result.body("_templates/Home.md")
    # It is not an orphan: the Unfiled node is for topics, not for the landing page.
    labels = [node.label for node in result.unit.nav]
    assert "_templates/Home.md" not in [
        str(child.document) for node in result.unit.nav for child in node.children
    ]
    assert labels[:2] == ["Intro", "Deep"]


def test_a_landing_page_with_no_container_falls_back_to_the_body(tmp_path: Path) -> None:
    """5 roots, all `statistica-lts-release/overview.htm`, 3,444 chars of real prose."""
    files = basic()
    files["html/_templates/Home.htm"] = (
        f"<html><body><h1>Overview</h1>{LANDING_PROSE}</body></html>"
    )

    result = run(tmp_path, files)

    assert result.document("_templates/Home.md").title == "Overview"
    assert "Everything you need to install" in result.body("_templates/Home.md")


def test_a_landing_title_falls_back_to_the_product_variable_then_the_catalog(
    tmp_path: Path,
) -> None:
    """24 landing pages have no `h1` and only 2 of those a usable `<title>`."""
    files = basic()
    files["html/_templates/Home.htm"] = page(
        "<span class='mc-variable productvar productName'>Acme Server</span>"
        "<p>Everything you need to run the server is here.</p>"
    )
    assert run(tmp_path, files).document("_templates/Home.md").title == "Acme Server"

    files["html/_templates/Home.htm"] = page("<p>Everything you need is here on this page.</p>")
    named = run(tmp_path, files, product_name="TIBCO Acme")
    assert named.document("_templates/Home.md").title == "TIBCO Acme"


def test_a_hero_only_landing_page_becomes_a_generated_stub(tmp_path: Path) -> None:
    """55 of 676 roots: a title and a version and nothing else."""
    files = basic()
    files["html/_templates/Home.htm"] = page(
        "<h1>Acme Server</h1><div id='release-info'>10.5.0</div>"
        "<div class='download-button'><a href='x.zip'>Download</a></div>"
    )

    result = run(tmp_path, files)
    landing = result.document("_templates/Home.md")

    assert landing.body == "# Acme Server"
    assert landing.frontmatter == {"generated": True}
    assert result.codes()["LANDING_PAGE_EMPTY"] == 1


def test_dropdowns_unroll_on_the_landing_page_and_nowhere_else(tmp_path: Path) -> None:
    """457 of the 459 files using the construct are this page; 1 content topic is.

    The label is `Getting Started` rather than the corpus's own `Release Documents`
    because the latter is a portal block and `_trim_portal` now cuts the page there
    -- which is a different rule, tested on its own below.
    """
    dropdown = (
        "<div class='MCDropDown'>"
        "<div class='MCDropDownHead'><a href='javascript:void(0);'>Getting Started</a></div>"
        f"<div class='MCDropDownBody'>{LANDING_PROSE}</div>"
        "</div>"
    )
    files = basic()
    files["html/_templates/Home.htm"] = page(f"<h1>Acme Server</h1>{dropdown}")
    files["html/Content/intro.htm"] = topic("Introduction", dropdown)

    result = run(tmp_path, files)

    assert "## Getting Started" in result.body("_templates/Home.md")
    assert "## Getting Started" not in result.body("Content/intro.md")
    assert "Everything you need to install" in result.body("Content/intro.md")


# -- What's New and the portal blocks (Phase 11) --------------------------------

PLACEHOLDER = (
    "<h1>What's New</h1>"
    "<p>[Provide list of update made to the product documentation. You can either "
    "provide list or categorize in sections of different features and components.]</p>"
    "<h2>[Feature Name]</h2>"
    "<p>[Use sections with h2 styles to further categorize new features.]</p>"
)
REAL_WHATS_NEW = "<h1>What's New</h1><p>No new features have been added in this release.</p>"


def test_a_real_whats_new_is_converted_even_though_no_toc_entry_reaches_it(tmp_path) -> None:
    """74 roots: today `_rejection` discards it as an unreferenced template."""
    files = basic()
    files["html/_templates/Whats-New.htm"] = page(REAL_WHATS_NEW)

    result = run(tmp_path, files)

    assert str(result.unit.whats_new) == "_templates/Whats-New.md"
    assert "No new features" in result.body("_templates/Whats-New.md")


@pytest.mark.parametrize("name", ["Whats-New.html", "What_s-New.htm", "Whats_New.htm"])
def test_the_spellings_of_the_filename_all_match(tmp_path, name: str) -> None:
    """`Whats-New.html` 12, `What_s-New.htm` 9, `Whats_New.htm` 6, `What's-New.htm` 5."""
    files = basic()
    files[f"html/_templates/{name}"] = page(REAL_WHATS_NEW)

    assert run(tmp_path, files).unit.whats_new is not None


def test_a_per_component_variant_is_not_promoted(tmp_path) -> None:
    """`Whats-New-old.htm`, `-client`, `-server`: the filename does not say which."""
    files = basic()
    files["html/_templates/Whats-New-old.htm"] = page(REAL_WHATS_NEW)

    assert run(tmp_path, files).unit.whats_new is None


def test_an_unfilled_whats_new_is_neither_converted_nor_reported_as_a_topic(tmp_path) -> None:
    """167 of 648 are the authoring template; publishing it is worse than nothing."""
    files = basic()
    files["html/_templates/Whats-New.htm"] = page(PLACEHOLDER)

    result = run(tmp_path, files)

    assert result.unit.whats_new is None
    assert "_templates/Whats-New.md" not in [str(d.relative) for d in result.unit.documents]
    assert result.codes()["WHATS_NEW_PLACEHOLDER"] == 1


def test_an_unfilled_whats_new_is_dropped_even_when_the_toc_files_it(tmp_path) -> None:
    """The 4 versions where this overrules the source TOC."""
    files = basic()
    files["html/_templates/Whats-New.htm"] = page(PLACEHOLDER)
    files.update({f"html/{name}": text for name, text in toc_files(
        [{"i": 1}],
        {"_templates/Whats-New.htm": {"i": [1], "t": ["What's New"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)

    assert result.unit.skipped["placeholder-template"] == 1
    assert "What's New" not in [node.label for node in result.unit.nav]


def test_the_landing_page_is_cut_at_its_first_portal_block(tmp_path) -> None:
    """688 of 778 landing pages. The blocks' targets are external or gone."""
    files = basic()
    files["html/_templates/Home.htm"] = page(
        f"<h1>Acme Server</h1>{LANDING_PROSE}"
        "<h2>Key New Features</h2><ul><li>Faster startup</li></ul>"
        "<h2>Release Documents</h2><ul><li>Readme</li></ul>"
        "<h2>Downloadable PDF Guides</h2><ul><li>Installation Guide</li></ul>"
    )

    body = run(tmp_path, files).body("_templates/Home.md")

    assert "Key New Features" in body and "Faster startup" in body
    assert "Release Documents" not in body
    assert "Downloadable PDF Guides" not in body


def test_genuine_sections_below_key_new_features_survive(tmp_path) -> None:
    """10 landing pages categorize their features; anchoring on the heading loses them."""
    files = basic()
    files["html/_templates/Home.htm"] = page(
        f"<h1>Acme Server</h1>{LANDING_PROSE}"
        "<h2>Key New Features</h2><p>Plenty.</p>"
        "<h2>Governance &amp; Security</h2><p>Tightened.</p>"
        "<h2>Most Visited Topics</h2><ul><li>Install</li></ul>"
    )

    body = run(tmp_path, files).body("_templates/Home.md")

    assert "Governance" in body and "Tightened" in body
    assert "Most Visited Topics" not in body


def test_a_landing_page_with_no_portal_block_is_left_alone(tmp_path) -> None:
    """90 of 778. The rule subtracts or does nothing; it never rewrites."""
    result = run(tmp_path, basic())

    assert "Everything you need to install" in result.body("_templates/Home.md")


# -- navigation (§5.1.4, §5.1.5) ------------------------------------------------


def test_a_topic_in_no_toc_entry_is_filed_under_unfiled_and_counted(tmp_path: Path) -> None:
    """Coverage is 85.9% corpus-wide, so 14% is normal and silence is not."""
    files = basic()
    files["html/Content/orphan.htm"] = topic("Orphan")

    result = run(tmp_path, files)

    unfiled = result.unit.nav[-1]
    assert unfiled.label == "Unfiled"
    assert [str(child.document) for child in unfiled.children] == ["Content/orphan.md"]
    assert result.codes()["TOC_ORPHAN"] == 1


def test_a_headless_node_keeps_its_children_and_a_childless_one_is_dropped(
    tmp_path: Path,
) -> None:
    """165 headless nodes: 158 have children and 7 do not."""
    files = basic()
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1, "n": [{"i": 2}]}, {"i": 3}],
        {"___": {"i": [1, 3], "t": ["Concepts", "Empty"], "b": ["", ""]},
         "Content/intro.htm": {"i": [2], "t": ["Intro"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)

    concepts = result.unit.nav[0]
    assert (concepts.label, concepts.document) == ("Concepts", None)
    assert [child.label for child in concepts.children] == ["Intro"]
    assert "Empty" not in [node.label for node in result.unit.nav]
    assert result.codes()["NAV_NODE_DROPPED"] == 1


def test_a_merged_project_node_is_named_for_what_it_is(tmp_path: Path) -> None:
    """`tp/1.1.0`: six `*.flprj` keys mark where sub-projects' TOCs go (R5-11).

    They were dropped as "no page and no children", which misdescribes them:
    each is a sub-guide that converts as its own unit and loses its place.
    """
    files = basic()
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1}, {"i": 2}, {"i": 3}],
        {"Content/intro.htm": {"i": [1], "t": ["Intro"], "b": [""]},
         "/../../../../tp-ems-capability-userdocs/ems-capability.flprj":
             {"i": [2], "t": ["TIBCO Enterprise Message Service"], "b": [""]},
         "___": {"i": [3], "t": ["Empty"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)

    placed = [f for f in result.findings.all if f.code == "TOC_SUBPROJECT_UNPLACED"]
    assert len(placed) == 1 and placed[0].count == 1
    assert "TIBCO Enterprise Message Service" in placed[0].message
    assert "ems-capability" in placed[0].message
    # The headless one is still the ordinary drop, and counted apart.
    assert result.codes()["NAV_NODE_DROPPED"] == 1


# -- Phase 51: a runtime-merged help system -------------------------------------


def merged_manifest(*subsystems: str) -> str:
    """A master's `HelpSystem.xml`, listing the subsystems its TOC merges in."""
    urls = "".join(f'<Url Source="{s}/{s.rsplit("/", 1)[-1]}.mcwebhelp" TocPath="" />'
                   for s in subsystems)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<CatapultHelpSystem Toc="Data/Tocs/Default.js" DefaultUrl="">'
        f"<Subsystems>{urls}</Subsystems></CatapultHelpSystem>\n"
    )


def merged_tree(master_merge: list) -> dict[str, str]:
    """Instream 9.4.0 in miniature: a master and two subsystems.

    `rules` is the shared-library shape -- its TOC lists a page whose current copy
    is the master's, and it repeats an unlisted stale page. `extra` is the
    self-contained shape (Control Plane): its pages are its own.
    """
    files = {
        "html/Data/HelpSystem.xml": merged_manifest("Subsystems/rules", "Subsystems/extra"),
        "html/Content/intro.htm": topic("Intro", (
            "<p><a href='../Subsystems/rules/rules/a.htm'>Copy</a></p>"
        )),
        "html/rules/a.htm": topic("Rule A", "<p>Current build.</p>"),
        "html/Subsystems/rules/Data/HelpSystem.xml": manifest(),
        "html/Subsystems/rules/rules/a.htm": topic("Rule A", "<p>Older build.</p>"),
        "html/Subsystems/rules/stale/old.htm": topic("Old"),
        "html/Subsystems/extra/Data/HelpSystem.xml": manifest(),
        "html/Subsystems/extra/extra/only.htm": topic("Only here"),
        "html/Subsystems/extra/extra/two.htm": topic("Two"),
        "html/Subsystems/extra/stale/old.htm": topic("Old"),
    }
    files.update({f"html/{k}": v for k, v in toc_files(
        master_merge,
        {"Content/intro.htm": {"i": [1], "t": ["Intro"], "b": [""]},
         "___": {"i": [2], "t": ["Business Rules"], "b": [""]},
         "/../../../../shared/shared.flprj": {"i": [3, 4], "t": ["rules", "Extras"], "b": ["", ""]}},
    ).items()})
    files.update({f"html/Subsystems/rules/{k}": v for k, v in toc_files(
        [{"i": 1}], {"/rules/a.htm": {"i": [1], "t": ["Rule A"], "b": [""]}},
    ).items()})
    files.update({f"html/Subsystems/extra/{k}": v for k, v in toc_files(
        [{"i": 1}, {"i": 2}],
        {"/extra/only.htm": {"i": [1], "t": ["Only here"], "b": [""]},
         "/extra/two.htm": {"i": [2], "t": ["Two"], "b": [""]}},
    ).items()})
    return files


def test_the_manifest_lists_its_subsystems_and_a_node_keeps_its_merge_index(tmp_path: Path) -> None:
    """`<Subsystems><Url Source>` in document order; `m` indexes it."""
    build(tmp_path, {"Data/HelpSystem.xml": merged_manifest("Subsystems/a", "Subsystems/b"),
                     **toc_files([{"i": 1, "m": 1}, {"i": 2}],
                                 {"/x/p.flprj": {"i": [1], "t": ["P"], "b": [""]},
                                  "Content/q.htm": {"i": [2], "t": ["Q"], "b": [""]}})})

    found = read_manifest(tmp_path)
    nodes = read_toc(tmp_path / "Data/Tocs/Default.js").nodes

    assert found is not None and found.subsystems == ("Subsystems/a", "Subsystems/b")
    assert [(node.entry.project, node.merge) for node in nodes] == [("p", 1), ("", None)]


def test_a_merged_subsystem_s_toc_is_spliced_in_where_the_master_places_it(tmp_path: Path) -> None:
    """Instream 9.4.0: 14 merge nodes dropped left 97% of the pages unfiled."""
    result = run(tmp_path, merged_tree(
        [{"i": 1}, {"i": 2, "n": [{"i": 3, "m": 0}]}, {"i": 4, "m": 1}],
    ))

    # One unit: a merged subsystem is part of its master, never its own.
    assert len(result.units) == 1
    nav = result.unit.nav
    assert [node.label for node in nav[:3]] == ["Intro", "Business Rules", "Extras"]
    # The only child of a labelled node: the merge label `rules` is never shown.
    assert [(c.label, str(c.document)) for c in nav[1].children] == [("Rule A", "rules/a.md")]
    # Several entries beside siblings stay together under the merge label.
    assert [(c.label, str(c.document)) for c in nav[2].children] == [
        ("Only here", "Subsystems/extra/extra/only.md"),
        ("Two", "Subsystems/extra/extra/two.md"),
    ]
    assert "TOC_SUBPROJECT_UNPLACED" not in result.codes()


def test_a_subsystem_copy_of_a_master_page_is_not_converted(tmp_path: Path) -> None:
    """Every Instream subsystem copy is an older build of the master's page.

    An unlisted page several subsystems repeat converts once, as an orphan."""
    result = run(tmp_path, merged_tree(
        [{"i": 1}, {"i": 2, "n": [{"i": 3, "m": 0}]}, {"i": 4, "m": 1}],
    ))

    assert "Current build." in result.body("rules/a.md")
    converted = sorted(str(d.relative) for d in result.unit.documents)
    assert "Subsystems/rules/rules/a.md" not in converted
    assert [p for p in converted if p.endswith("stale/old.md")] == ["Subsystems/extra/stale/old.md"]
    assert result.unit.skipped["merged-subsystem-copy"] == 2


def test_a_link_into_a_subsystem_copy_reaches_the_master_page(tmp_path: Path) -> None:
    result = run(tmp_path, merged_tree(
        [{"i": 1}, {"i": 2, "n": [{"i": 3, "m": 0}]}, {"i": 4, "m": 1}],
    ))

    assert "[Copy](../rules/a.md)" in result.body("Content/intro.md")
    assert "TOPIC_LINK_DANGLING" not in result.codes()


def test_a_subsystem_entry_takes_the_master_s_underscore_one_rename(tmp_path: Path) -> None:
    """Instream 9.4.0: the master writes 68 Business Rules pages as `<stem>_1.htm`
    while the subsystem's TOC still names `<stem>.htm`, an older build of it."""
    files = merged_tree([{"i": 1}, {"i": 2, "n": [{"i": 3, "m": 0}]}, {"i": 4, "m": 1}])
    files["html/rules/a_1.htm"] = files.pop("html/rules/a.htm")
    files["html/Content/intro.htm"] = topic("Intro", "<p><a href='../Subsystems/rules/rules/a.htm'>Copy</a></p>")

    result = run(tmp_path, files)

    rules = result.unit.nav[1]
    assert [(c.label, str(c.document)) for c in rules.children] == [("Rule A", "rules/a_1.md")]
    assert "Current build." in result.body("rules/a_1.md")
    assert "Subsystems/rules/rules/a.md" not in [str(d.relative) for d in result.unit.documents]
    assert "[Copy](../rules/a_1.md)" in result.body("Content/intro.md")


def test_a_merge_node_naming_no_shipped_subsystem_stays_unplaced(tmp_path: Path) -> None:
    """An `m` out of range: nothing to splice, so today's report, and the
    subsystem roots still convert as units of their own."""
    result = run(tmp_path, merged_tree(
        [{"i": 1}, {"i": 2, "n": [{"i": 3, "m": 5}]}, {"i": 4}],
    ))

    assert len(result.units) == 3
    assert result.codes()["TOC_SUBPROJECT_UNPLACED"] == 2


def test_a_container_pointing_at_its_own_child_s_page_keeps_the_topic_once(
    tmp_path: Path,
) -> None:
    """30 corpus containers do this; both nodes would publish the same page twice."""
    files = basic()
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1, "n": [{"i": 2}, {"i": 3}]}],
        {"Content/intro.htm": {"i": [1, 2], "t": ["Introduction", "Overview"], "b": ["", ""]},
         "Content/guide/deep.htm": {"i": [3], "t": ["Deep"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)
    parent = result.unit.nav[0]

    assert str(parent.document) == "Content/intro.md"
    assert [child.label for child in parent.children] == ["Deep"]
    # Counted, not silent (invariant 10).
    assert any("same page" in f.message for f in result.findings.all
               if f.code == "NAV_NODE_DROPPED")


def test_an_anchored_child_on_its_container_s_page_is_kept(tmp_path: Path) -> None:
    """R7-01's Flare copy: a bookmark into the parent's page is a section entry (§5.3.4)."""
    files = basic()
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1, "n": [{"i": 2}]}],
        {"Content/intro.htm": {"i": [1, 2], "t": ["Introduction", "Requirements"],
                               "b": ["", "#requirements"]}},
    ).items()})

    result = run(tmp_path, files)
    parent = result.unit.nav[0]

    assert [(child.label, str(child.document), child.anchor) for child in parent.children] == [
        ("Requirements", "Content/intro.md", "requirements"),
    ]


def test_the_bookmark_on_a_toc_entry_survives(tmp_path: Path) -> None:
    """12.1% carry one, and several entries routinely share a page."""
    result = run(tmp_path, basic())

    assert [(node.label, node.anchor) for node in result.unit.nav] == [
        ("Intro", ""), ("Deep", "section"),
    ]


def test_a_second_toc_tree_becomes_a_sibling_top_level_node(tmp_path: Path) -> None:
    """The declared tree covers 53 of 106 topics in `bctcm/6.2.0`."""
    files = basic()
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1}],
        {"Content/guide/deep.htm": {"i": [1], "t": ["Deep"], "b": [""]}},
        name="_HTML_gateway_server",
    ).items()})

    result = run(tmp_path, files)

    assert [node.label for node in result.unit.nav] == ["Intro", "Deep", "gateway server"]
    assert [child.label for child in result.unit.nav[-1].children] == ["Deep"]


# -- the support and legal tail (§5.1.5) ---------------------------------------


def test_the_tail_pages_are_picked_by_the_toc_and_never_by_name(tmp_path: Path) -> None:
    """49 roots ship 2+ support pages and in all 54 the TOC references exactly one."""
    files = basic()
    files["html/_templates/Support.htm"] = topic("ibi Documentation and Support Services")
    files["html/_templates/Support_old.htm"] = topic("TIBCO Documentation and Support Services")
    files["html/_templates/Legal-and-Third-Party-Notices.htm"] = topic("Legal Notices")
    files["html/_templates/Legal_and_Third-Party_Notices.htm"] = topic("Legal Notices")
    files.update({f"html/{k}": v for k, v in toc_files(
        [{"i": 1}, {"i": 2}, {"i": 3}],
        {"Content/intro.htm": {"i": [1], "t": ["Intro"], "b": [""]},
         "_templates/Support.htm": {"i": [2],
                                    "t": ["ibi Documentation and Support Services"], "b": [""]},
         "_templates/Legal-and-Third-Party-Notices.htm": {"i": [3],
                                                          "t": ["Legal Notices"], "b": [""]}},
    ).items()})

    result = run(tmp_path, files)

    assert result.unit.support == PurePosixPath("_templates/Support.md")
    assert result.unit.legal == PurePosixPath("_templates/Legal-and-Third-Party-Notices.md")
    # The label is carried, never constanted: `ibi` in 49 roots, `Spotfire` in 45.
    assert result.document("_templates/Support.md").title.startswith("ibi ")
    assert "TAIL_PAGE_MISSING" not in result.codes()


@pytest.mark.parametrize(
    ("label", "path"),
    [
        ("Legal and Third-Party Notices", "_templates/Legal-and-Third-Party-Notices.htm"),
        ("Legal and Third Party Notices", "welcome/legal-and-third-party-notices.htm"),
        ("Legal Notices", "legal_notices.htm"),
        ("Legal and Third-Party", "legal_3rdparty.htm"),
        ("Important Information", "copyrigh.htm"),
        ("TIBCO Designer™ Add-in for TIBCO Business Studio™", "copyrigh.htm"),
        ("Legal and Third-Party Notices", "copyright.htm"),
        ("Third-Party Notices", "notices.htm"),
        ("Copyright and Trademarks", ""),
    ],
)
def test_every_legal_label_the_corpus_ships_is_still_a_legal_page(label: str, path: str) -> None:
    """Phase 36 narrowed the test; these are the labels it must keep matching."""
    assert is_legal_label(label, path)


@pytest.mark.parametrize(
    ("label", "path"),
    [
        ("Using the ActiveSpaces JDBC Driver With Third-Party Tools",
         "Concepts/Using-the-ActiveSpaces-JDBC-Driver-With-Third-Party-Tools.htm"),
        ("Integrating with Third-Party Products", "users-guide/integrating-with-thi.htm"),
        ("Third-Party Licenses for the Container Image",
         "Third_Party_Licenses_for_the_Container_Image.htm"),
        ("Third Party Libraries", "TIB_TRA_installation/install.3.15.htm"),
        ("Legal State Transitions Shown in LVTables", "lv-devel/lv-add-drop-start.htm"),
        ("CLIENT.ILLEGAL_PUBLISH", "CLIENT_ILLEGAL_PUBLISH.htm"),
        ("Legal Characters", "Legal_Characters.htm"),
        ("Customizing the Company Logo and Copyright", "customizing-logo.htm"),
    ],
)
def test_a_topic_about_third_parties_or_legality_is_not_the_legal_page(
    label: str, path: str
) -> None:
    """The first match in TOC order takes the slot and moves to the bottom of the
    navigation, so each of these -- all real corpus labels -- used to drag a content
    topic out of its chapter: 65 of 953 Flare roots in the predecessor's cache."""
    assert not is_legal_label(label, path)


def test_a_root_with_no_tail_pages_reports_their_absence_and_synthesizes_nothing(
    tmp_path: Path,
) -> None:
    """7 roots ship no legal page and 8 no support page."""
    result = run(tmp_path, basic())

    assert (result.unit.support, result.unit.legal) == (None, None)
    assert result.codes()["TAIL_PAGE_MISSING"] == 2


# -- the selector itself --------------------------------------------------------


def test_the_content_selector_is_one_selector(tmp_path: Path) -> None:
    """A guard on the rule, not on the string: a fallback chain is what §5.1.6 forbids."""
    assert "," not in CONTENT_SELECTOR


# -- the cross-boundary rewrite (§10.7, 6e) -------------------------------------


def test_a_link_into_an_api_tree_becomes_its_published_url(tmp_path: Path) -> None:
    """456 Flare references across 30 versions, and `ftl`'s roots sit inside `html/`.

    The target is a real page this run deliberately does not convert, so the
    pre-6e answer was to drop the link and report it. It is the same file the
    `-resources` copy publishes, and the URL says so.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction",
        '<p>See <a href="../api/javadoc/index.html#method-summary">the API</a>.</p>',
    )
    files["html/api/javadoc/index.html"] = "<html><!-- Generated by javadoc --></html>"
    files["html/api/javadoc/index-all.html"] = "<html></html>"

    result = run(tmp_path, files, api_roots=("html/api/javadoc",), publish=True)

    assert (
        "[the API](https://docs.example.com/us/en/prod/resources"
        "/api-references/1-0-0/javadoc/index.html#method-summary)"
    ) in result.body("Content/intro.md")
    assert "TOPIC_LINK_DANGLING" not in result.codes()
    assert result.context.api_links == 1


def test_a_link_into_an_api_tree_still_dangles_when_nothing_is_published(
    tmp_path: Path,
) -> None:
    """`--input` and every non-primary locale: an empty map drops, never guesses."""
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", '<p>See <a href="../api/javadoc/index.html">the API</a>.</p>'
    )
    files["html/api/javadoc/index.html"] = "<html><!-- Generated by javadoc --></html>"

    result = run(tmp_path, files, api_roots=("html/api/javadoc",))

    assert "the API" in result.body("Content/intro.md")
    assert "](" not in result.body("Content/intro.md").split("the API")[1][:2]
    assert result.codes()["TOPIC_LINK_DANGLING"] == 1
    assert result.context.api_links == 0


def test_a_path_inside_an_api_tree_that_is_not_on_disk_stays_dangling(
    tmp_path: Path,
) -> None:
    """`apiref.py`'s rule on the link side: a marker decides and a name never does.

    Emitting a URL for a page the copy will not contain trades a reported failure
    for a silent 404, which is the one trade this tool does not make.
    """
    files = basic()
    files["html/Content/intro.htm"] = topic(
        "Introduction", '<p>See <a href="../api/javadoc/Gone.html">the API</a>.</p>'
    )
    files["html/api/javadoc/index.html"] = "<html><!-- Generated by javadoc --></html>"

    result = run(tmp_path, files, api_roots=("html/api/javadoc",), publish=True)

    assert result.codes()["TOPIC_LINK_DANGLING"] == 1
    assert result.context.api_links == 0
