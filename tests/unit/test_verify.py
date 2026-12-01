"""Phase 55: `verify` finds what was lost, and only that.

The verification rule from the plan: a fixture with one dropped paragraph, one
dropped image and one moved TOC entry produces exactly those findings; a clean
fixture, and one whose only differences are known drops, produce none.
"""

from __future__ import annotations

import json
import threading
import time
import zlib
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from docushift.models import Catalog, SourceEngine
from docushift.reporting.findings import FindingsRun
from docushift.sync import redirects
from docushift.validation.tree import walk
from docushift.verify import anchors, fetch, images, live, published
from docushift.verify import redirects as redirect_maps
from docushift.verify import text as texts
from docushift.verify.driver import Verifier
from docushift.verify.fetch import Fetched
from docushift.verify.toc import Node, by_page, by_title, pages_only, root
from tests.conftest import make_product, make_version
from tests.unit.test_flare import build, manifest, toc_files, topic

# -- text ------------------------------------------------------------------------


def test_a_clean_conversion_covers_every_sentence() -> None:
    old = texts.html_text(topic("Install", "<p>Run the installer. Then restart the service.</p>"),
                          "div#mc-main-content", ("div#feedback-survey",))
    new = texts.markdown_text("# Install\n\nRun the installer. Then restart the service.\n")

    cover = texts.coverage(old, new)
    assert cover.missing == [] and cover.percent == 100.0


def test_a_dropped_paragraph_is_quoted_sentence_by_sentence() -> None:
    old = texts.Text(["Keep this sentence here please.", "This whole paragraph went missing somewhere."])
    new = texts.markdown_text("Keep this sentence here please.\n")

    assert texts.coverage(old, new).missing == ["This whole paragraph went missing somewhere."]


def test_table_cells_match_however_the_row_is_laid_out() -> None:
    html = ("<div id='c'><table><tbody><tr><td>WebFOCUS URL</td><td>http://localhost:8080/ibi_apps</td>"
            "<td>The base URL of your server.</td></tr></tbody></table></div>")
    md = ("| Field | Default | Notes |\n| --- | --- | --- |\n"
          "| WebFOCUS URL | http://localhost:8080/ibi_apps | The base URL of your server. |\n")

    assert texts.coverage(texts.html_text(html, "#c"), texts.markdown_text(md)).missing == []


def test_comments_and_hidden_chrome_are_not_page_text() -> None:
    html = "<div id='c'><p>Real text stays here.</p><!-- <p>Note to writers: fill this in later.</p> --></div>"

    assert texts.html_text(html, "#c").blocks == ["Real text stays here."]


def test_a_hard_line_break_ends_a_block_as_aem_renders_it() -> None:
    """`**Question?**\\` then the answer: AEM serves them as two blocks (2026-10-23)."""
    md = "**Can the assistant see my reports?**\\\nNo. It reads only what you can.\n"

    assert texts.markdown_text(md).blocks == ["Can the assistant see my reports?", "No. It reads only what you can."]


def test_inline_code_keeps_angle_brackets_and_backslashes() -> None:
    new = texts.markdown_text("Settings live in `<install-root>/config\\.env` on disk.\n")

    assert "<install-root>/config\\.env" in new.blocks[0]


def test_a_changed_word_is_forgiven_and_a_dropped_clause_is_not() -> None:
    target = texts.markdown_text(
        "The assistant reads the page you are on and suggests three follow-up questions for you.\n")
    close = "The assistant reads the page you are on and suggests three follow-up questions for users."
    cut = "The assistant reads the page you are on and then writes a whole new report for you."

    assert texts.present(close, target)
    assert not texts.present(cut, target)


def test_the_landing_page_is_cut_where_the_converter_cuts_it() -> None:
    old = texts.Text(["Product overview text here.", "Release Documents", "Readme", "Release Notes"])

    assert texts.cut_at(old, frozenset({"release documents"})).blocks == ["Product overview text here."]


# -- images ----------------------------------------------------------------------


def _png(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


def test_a_renamed_image_still_matches_by_content(tmp_path: Path) -> None:
    _png(tmp_path / "src/Resources/Images/a-very-long-original-name.png", b"same bytes")
    _png(tmp_path / "out/images/short.png", b"same bytes")
    page = tmp_path / "src/topic.htm"
    soup = BeautifulSoup("<div><img src='Resources/Images/a-very-long-original-name.png'></div>", "html.parser")

    found = images.html_images(soup.div, page)
    held = images.markdown_images("![](images/short.png)", tmp_path / "out/topic.md")

    assert images.missing(found, held) == []


def test_skin_pictures_are_chrome_and_a_dropped_picture_is_missing(tmp_path: Path) -> None:
    _png(tmp_path / "src/Skins/Default/transparent.gif", b"spacer")
    _png(tmp_path / "src/Resources/shot.png", b"screenshot")
    soup = BeautifulSoup("<div><img src='Skins/Default/transparent.gif'><img src='Resources/shot.png'></div>",
                         "html.parser")

    found = images.html_images(soup.div, tmp_path / "src/topic.htm")

    assert [p.src for p in found.pictures] == ["Resources/shot.png"]
    assert [p.src for p in images.missing(found, images.PageImages())] == ["Resources/shot.png"]


def test_an_image_whose_alt_has_escaped_brackets_is_on_the_page(tmp_path: Path) -> None:
    """DOCOPS-366, Statistica 14.4.0: `![\\[Animated Cauchy Distribution\\]](an-cauchy.gif)`
    was not read as an image, so 12 published pictures read as missing."""
    _png(tmp_path / "src/an-cauchy.gif", b"cauchy")
    _png(tmp_path / "out/an-cauchy.gif", b"cauchy")
    soup = BeautifulSoup("<div><img src='an-cauchy.gif' alt='[Animated Cauchy Distribution]'></div>",
                         "html.parser")
    page = r"See the curve: ![\[Animated Cauchy Distribution\]](an-cauchy.gif) below."

    found = images.html_images(soup.div, tmp_path / "src/topic.htm")
    held = images.markdown_images(page, tmp_path / "out/topic.md")

    assert [p.alt for p in held.pictures] == [r"\[Animated Cauchy Distribution\]"]
    assert images.missing(found, held) == []
    assert texts.markdown_text(page).blocks == ["See the curve: below."]


# -- TOC ------------------------------------------------------------------------


def _tree() -> Node:
    return root([
        Node("Guide", "guide.md", [Node("One", "one.md"), Node("Two", "two.md"), Node("Three", "three.md")]),
        Node("Other", "other.md", [Node("Four", "four.md")]),
    ])


def test_an_identical_toc_has_no_issues() -> None:
    assert by_page(_tree(), _tree()).issues == []


def test_a_moved_entry_is_one_move_and_not_also_a_reorder() -> None:
    new = root([
        Node("Guide", "guide.md", [Node("One", "one.md"), Node("Three", "three.md")]),
        Node("Other", "other.md", [Node("Two", "two.md"), Node("Four", "four.md")]),
    ])

    assert [(i.kind, i.key) for i in by_page(_tree(), new).issues] == [("moved", "two.md")]


def test_swapped_siblings_are_one_order_issue_for_their_parent() -> None:
    new = root([
        Node("Guide", "guide.md", [Node("Two", "two.md"), Node("One", "one.md"), Node("Three", "three.md")]),
        Node("Other", "other.md", [Node("Four", "four.md")]),
    ])

    assert [(i.kind, i.key) for i in by_page(_tree(), new).issues] == [("order", "guide.md")]


def test_a_missing_entry_is_reported_unless_it_is_a_known_drop() -> None:
    new = root([Node("Guide", "guide.md", [Node("One", "one.md"), Node("Two", "two.md")]),
                Node("Other", "other.md", [Node("Four", "four.md")])])

    assert [(i.kind, i.key) for i in by_page(_tree(), new).issues] == [("missing", "three.md")]
    assert by_page(_tree(), new, skip={"three.md"}).issues == []


def test_a_row_repeating_its_parents_page_adds_nothing_to_compare() -> None:
    old = root([Node("Guide", "guide.md", [Node("Guide again", "guide.md")])])

    assert by_page(old, root([Node("Guide", "guide.md")])).issues == []


def test_the_served_menu_is_matched_by_title_and_learns_each_url() -> None:
    local = root([Node("Install", "a.md", [Node("Linux", "b.md"), Node("Windows", "c.md")])])
    served = root([Node("Install", ref="u/a", children=[Node("Windows", ref="u/c"), Node("Linux", ref="u/b")])])

    compared = by_title(local, served)

    assert [(i.kind, i.key) for i in compared.issues] == [("order", "Install")]
    assert {local.children[0].children[0].title: compared.matched[id(local.children[0].children[0])].ref} == {
        "Linux": "u/b"}


# -- staging ---------------------------------------------------------------------

BASE = "https://stg.example.com"
VERSION = f"{BASE}/us/en/prod/online-help/1-0-0.html"


def _served(path: str, article: str = "", menu: str = "", title: str = "Guide") -> str:
    """A staging page: the menu, then the title *above* the article, as AEM lays it out."""
    return (
        f"<html><body><nav class='cmp-navigation'><ul class='cmp-navigation__group'>{menu}</ul></nav>"
        f"<main id='section-topic' data-page-path='/content/ibi/us/en/prod/online-help/1-0-0{path}'>"
        f"<h1 id='topic-title'>{title}</h1>"
        f"<div class='topic-renderer__content'>{article}</div></main></body></html>"
    )


def _item(title: str, href: str, children: str = "") -> str:
    sub = f"<ul class='cmp-navigation__group'>{children}</ul>" if children else ""
    return (f"<li class='cmp-navigation__item'><div class='cmp-navigation__item-container'>"
            f"<a class='cmp-navigation__item-link' href='{href}'>{title}</a></div>{sub}</li>")


class FakeFetcher:
    def __init__(self, pages: dict[str, tuple[int, bytes]]) -> None:
        self.pages, self.requests = pages, 0

    def get(self, url: str, fresh: bool | None = None) -> Fetched:
        self.fresh_asked = [*getattr(self, "fresh_asked", []), (url, fresh)]
        status, body = self.pages.get(url, (200, _served("").encode()))  # the home-page fallback
        return Fetched(url, status, body)


def test_the_version_url_is_built_from_the_locale_and_segment() -> None:
    assert published.version_url(BASE, "en-us", "prod", "online-help", "1-0-0") == VERSION


def test_the_menu_is_read_from_the_first_rows_page_before_the_version_stub() -> None:
    """`.../9-3-8.html` is a landing stub with no menu (2026-10-23); `_templates/Home.md`
    is served as `.../9-3-8/home.html` (the probe)."""
    toc = root([Node("Product", "_templates/Home.md"), Node("Guide", "guide.md")])

    assert published.entry_urls(BASE, "en-us", "prod", "online-help", "1-0-0", toc) == [
        f"{BASE}/us/en/prod/online-help/1-0-0/home.html", VERSION]


def test_the_page_title_above_the_article_is_page_text(tmp_path: Path) -> None:
    folder = tmp_path / "online-help" / "1-0-0"
    folder.mkdir(parents=True)
    (folder / "guide.md").write_text("# Choosing an AI Model Wisely\n\nBody text that is served here.\n",
                                     encoding="utf-8")
    menu = _item("Guide", "/us/en/prod/online-help/1-0-0/guide.html")
    url = f"{BASE}/us/en/prod/online-help/1-0-0/guide.html"
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        url: (200, _served("/guide", "<p>Body text that is served here.</p>", menu,
                           title="Choosing an AI Model Wisely").encode()),
    })

    checked = published.check(fetcher, VERSION, root([Node("Guide", "guide.md")]), folder)

    assert checked.pages["guide.md"].missing == []


def test_a_home_page_fallback_is_not_the_page() -> None:
    url = f"{BASE}/us/en/prod/online-help/1-0-0/guide/one.html"

    assert published.is_page(_served("/guide/one"), url)
    assert not published.is_page(_served(""), url)


def test_staging_reports_unlabelled_notes_dropped_alt_text_and_changed_bytes(tmp_path: Path) -> None:
    folder = tmp_path / "online-help" / "1-0-0"
    _png(folder / "images/a.png", b"repo bytes")
    _png(folder / "images/b.png", b"other bytes")
    (folder / "guide.md").write_text(
        "# Guide\n\n> [!NOTE]\n> Mind the gap please.\n\n![Alt words: here](images/a.png)\n\n"
        "![Plain](images/b.png)\n\nA served sentence that is long enough.\n", encoding="utf-8")
    menu = _item("Guide", "/us/en/prod/online-help/1-0-0/guide.html")
    article = ("<div class='lq'><a data-attr-keyref='!NOTE'></a> Mind the gap please.</div>"
               "<img src='/content/dam/ibi/us/en/prod/online-help/1-0-0/images/a.png'>"
               "<img src='/content/dam/ibi/us/en/prod/online-help/1-0-0/images/b.png' alt='Plain'>"
               "<p>A served sentence that is long enough.</p>")
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/guide.html": (200, _served("/guide", article, menu).encode()),
        f"{BASE}/content/dam/ibi/us/en/prod/online-help/1-0-0/images/a.png": (200, b"repo bytes"),
        f"{BASE}/content/dam/ibi/us/en/prod/online-help/1-0-0/images/b.png": (200, b"stale bytes"),
    })

    checked = published.check(fetcher, VERSION, root([Node("Guide", "guide.md")]), folder)

    page = checked.pages["guide.md"]
    assert checked.reachable and checked.menu.issues == []
    assert page.callouts == 1 and page.missing == []
    assert page.alt_dropped == ["images/a.png"]
    assert page.broken_images == ["images/b.png: served bytes differ from the repo"]


def test_the_menu_is_compared_with_page_rows_only() -> None:
    """The staging menu lists pages, not a merged page's sections (TIBCO, 2026-11-09)."""
    local = root([Node("Guide", "guide.md", [
        Node("Intro", "guide.md#intro", [Node("Child page", "child.md"), Node("Deep", "guide.md#deep")]),
        Node("Other", "other.md")])])
    served = root([Node("Guide", ref="u/guide", children=[Node("Child page", ref="u/child"),
                                                          Node("Other", ref="u/other")])])

    pruned = pages_only(local)

    assert [c.key for c in pruned.children[0].children] == ["child.md", "other.md"]
    assert by_title(pruned, served).issues == []


def _anchor_site(tmp_path: Path):
    """One merged page whose served heading ids follow the TIBCO site's rule (2026-11-11)."""
    folder = tmp_path / "online-help" / "1-0-0"
    folder.mkdir(parents=True)
    (folder / "guide.md").write_text(
        "# Guide\n\n## Kept\n\n## Modes, Roles\n\n## Guide\n\nSee [modes](#modes-roles).\n", encoding="utf-8")
    (folder / "other.md").write_text("# Other\n\nRead [modes](guide.md#modes-roles) first.\n", encoding="utf-8")
    menu = (_item("Guide", "/us/en/prod/online-help/1-0-0/guide.html")
            + _item("Other", "/us/en/prod/online-help/1-0-0/other.html"))
    article = ("<h2 id='kept'>Kept</h2><div class='topic' id='modes,-roles'><h2>Modes, Roles</h2></div>"
               "<h2 id='guide'>Guide</h2><p>See modes.</p>")
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/guide.html": (200, _served("/guide", article, menu).encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/other.html": (
            200, _served("/other", "<p>Read modes first.</p>", menu, title="Other").encode()),
    })
    toc = root([Node("Guide", "guide.md", [Node("Kept", "guide.md#kept"), Node("Modes", "guide.md#modes-roles"),
                                           Node("Again", "guide.md#guide-1"), Node("Gone", "guide.md#gone")]),
                Node("Other", "other.md")])
    return folder, published.check(fetcher, VERSION, toc, folder), toc


def test_a_menu_pairing_that_lands_on_another_page_is_not_compared(tmp_path: Path) -> None:
    """DOCOPS-352: with pages left out of the menu, the pairing slipped (FTL 7.1.0
    Transport Bridge was read against "IPv4 and IPv6"). The page's own address is
    tried; failing that, the page is unmatched, not reported as lost text."""
    folder = tmp_path / "online-help" / "1-0-0"
    folder.mkdir(parents=True)
    (folder / "guide.md").write_text("# Guide\n\nAll about the guide here.\n", encoding="utf-8")
    (folder / "bridge.md").write_text("---\ntitle: Bridge\n---\n\n# Bridge\n\nA bridge forwards messages.\n",
                                      encoding="utf-8")
    (folder / "gone.md").write_text("# Gone\n\nThis page is not served anywhere.\n", encoding="utf-8")
    ipv = "/us/en/prod/online-help/1-0-0/ipv.html"
    menu = (_item("Guide", "/us/en/prod/online-help/1-0-0/guide.html")
            + _item("Bridge", ipv) + _item("Gone", ipv))
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/guide.html": (
            200, _served("/guide", "<p>All about the guide here.</p>", menu).encode()),
        f"{BASE}{ipv}": (200, _served("/ipv", "<p>Addresses.</p>", menu, title="IPv4 and IPv6").encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/bridge.html": (
            200, _served("/bridge", "<p>A bridge forwards messages.</p>", menu, title="Bridge").encode()),
    })
    toc = root([Node("Guide", "guide.md"), Node("Bridge", "bridge.md"), Node("Gone", "gone.md")])

    checked = published.check(fetcher, VERSION, toc, folder)

    bridge, gone = checked.pages["bridge.md"], checked.pages["gone.md"]
    assert (bridge.status, bridge.url, bridge.missing) == ("ok", f"{BASE}/us/en/prod/online-help/1-0-0/bridge.html", [])
    assert (gone.status, gone.url, gone.missing) == ("unmatched", "", [])


def test_two_pages_sharing_a_title_are_each_read_at_their_own_address(tmp_path: Path) -> None:
    """DOCOPS-352: FTL keeps "Key-Value Maps" in two guides; matched by title, the menu
    swapped them, and the titles agree, so only the address can tell them apart."""
    folder = tmp_path / "online-help" / "1-0-0"
    (folder / "admin").mkdir(parents=True)
    (folder / "dev").mkdir()
    (folder / "admin/maps.md").write_text("# Maps\n\nAdministrators configure maps here.\n", encoding="utf-8")
    (folder / "dev/maps.md").write_text("# Maps\n\nDevelopers call the map methods here.\n", encoding="utf-8")
    root_url = "/us/en/prod/online-help/1-0-0"
    menu = _item("Maps", f"{root_url}/dev/maps.html") + _item("Maps", f"{root_url}/admin/maps.html")
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        f"{BASE}{root_url}/admin/maps.html": (
            200, _served("/admin/maps", "<p>Administrators configure maps here.</p>", menu, title="Maps").encode()),
        f"{BASE}{root_url}/dev/maps.html": (
            200, _served("/dev/maps", "<p>Developers call the map methods here.</p>", menu, title="Maps").encode()),
    })
    toc = root([Node("Maps", "admin/maps.md"), Node("Maps", "dev/maps.md")])

    checked = published.check(fetcher, VERSION, toc, folder)

    assert checked.pages["admin/maps.md"].url == f"{BASE}{root_url}/admin/maps.html"
    assert checked.pages["dev/maps.md"].url == f"{BASE}{root_url}/dev/maps.html"
    assert checked.pages["admin/maps.md"].missing == checked.pages["dev/maps.md"].missing == []


def test_a_link_target_with_brackets_is_read_whole_and_matched_in_any_case(tmp_path: Path) -> None:
    """DOCOPS-361: `#GetChannels()` was read as `#GetChannels(`; staging serves the id
    lowercased, which a browser does not match, so it differs rather than being missing."""
    folder = tmp_path / "online-help" / "1-0-0"
    folder.mkdir(parents=True)
    (folder / "jmx.md").write_text('# JMX\n\n- [GetChannels()](#GetChannels())\n\n'
                                   '<a id="GetChannels()"></a>\n\n## GetChannels()\n\nLists channels.\n',
                                   encoding="utf-8")
    menu = _item("JMX", "/us/en/prod/online-help/1-0-0/jmx.html")
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        f"{BASE}/us/en/prod/online-help/1-0-0/jmx.html": (200, _served(
            "/jmx", "<ul><li>GetChannels()</li></ul><h2 id='getchannels()'>GetChannels()</h2><p>Lists channels.</p>",
            menu, title="JMX").encode()),
    })
    toc = root([Node("JMX", "jmx.md")])
    checked = published.check(fetcher, VERSION, toc, folder)

    targets = anchors.gather(toc, [], folder, set(checked.pages))
    for target in targets.values():
        anchors.classify(target, checked.pages[target.page])

    assert {key: (t.outcome, t.served_id) for key, t in targets.items()} == {
        "jmx.md#GetChannels()": ("differs", "getchannels()")}


def test_link_targets_are_ok_differs_or_missing(tmp_path: Path) -> None:
    folder, checked, toc = _anchor_site(tmp_path)
    redirects = [("https://old/a.htm", "guide.md#modes-roles"), ("https://old/b.htm", "guide.md#kept"),
                 ("https://old/guide.htm", "guide.md")]

    targets = anchors.gather(toc, redirects, folder, set(checked.pages))
    for target in targets.values():
        anchors.classify(target, checked.pages[target.page])

    assert checked.menu.issues == []
    got = {key: (t.outcome, t.served_id) for key, t in targets.items()}
    assert got == {"guide.md#kept": ("ok", ""), "guide.md#modes-roles": ("differs", "modes,-roles"),
                   "guide.md#guide-1": ("differs", "guide"), "guide.md#gone": ("missing", "")}
    # One target, every source: the menu, a 301 and two links (same page and another page).
    assert anchors.sources(targets["guide.md#modes-roles"]) == "301:1 link:2 toc:1"
    # The old page a reader came from: the section's own 301 row, else its topic's,
    # else the page's own.
    old = {key: (t.old_url, t.old_url_is) for key, t in targets.items()}
    assert old["guide.md#modes-roles"] == ("https://old/a.htm", "section")
    assert old["guide.md#guide-1"] == ("https://old/a.htm", "topic")
    assert old["guide.md#gone"] == ("https://old/guide.htm", "page")


def test_a_target_naming_the_page_title_is_fine_without_an_id() -> None:
    """The title has no id on staging, but the page opens at its top (anchor list row 121, 2026-11-11)."""
    check = published.PageCheck("guide.md", "u", headings=[("Appendix B: Monitor Messages", ""), ("Events", "events")])
    title, other = anchors.Target("guide.md", "appendix-b-monitor-messages"), anchors.Target("guide.md", "gone")

    anchors.classify(title, check)
    anchors.classify(other, check)

    assert (title.outcome, other.outcome) == ("ok", "missing")


def test_the_anchor_list_replaces_only_its_own_versions_rows(tmp_path: Path) -> None:
    from docushift.utils.csvio import read_rows

    def target(anchor: str, outcome: str) -> anchors.Target:
        return anchors.Target("guide.md", anchor, outcome=outcome)

    anchors.write_list(tmp_path, "tibco", "prod", "1.0.0", [target("a", "differs"), target("b", "ok")], {}, "d1")
    anchors.write_list(tmp_path, "tibco", "other", "2.0.0", [target("c", "missing")], {}, "d1")
    anchors.write_list(tmp_path, "tibco", "prod", "1.0.0", [target("d", "differs")], {}, "d2")

    rows = read_rows(tmp_path / "verify" / anchors.FILE)
    assert [(r["slug"], r["anchor"], r["outcome"]) for r in rows] == [
        ("other", "c", "missing"), ("prod", "d", "differs")]


# -- live sample -----------------------------------------------------------------


def test_the_sample_is_spread_across_the_version() -> None:
    rows = [(f"u{i}", f"p{i}") for i in range(100)]

    assert [r[0] for r in live.sample(rows, 4)] == ["u0", "u25", "u50", "u75"]
    assert live.sample(rows[:3], 20) == rows[:3]


def test_a_sign_in_page_is_uncheckable_not_drift() -> None:
    fetcher = FakeFetcher({"https://docs.example.com/p.htm": (
        200, b"<html><head><title>Sign in</title></head><body>pureauth login</body></html>")})

    assert live.check(fetcher, "https://docs.example.com/p.htm", texts.Text(["x"]), "body").status == "uncheckable"


# -- the driver, end to end -------------------------------------------------------

SLUG, NUMBER = "prod", "1.0.0"


def _fixture(config, state, *, drop_paragraph=False, drop_image=False, move_entry=False, orphan=False,
             maps=True):
    """A Flare package, its recorded conversion, and the published version folder."""
    extracted = config.extracted_dir("ibi", "webfocus") / SLUG / NUMBER
    html = extracted / "pkg/html"
    build(html, {
        "Data/HelpSystem.xml": manifest(default_url="Home.htm"),
        **toc_files(
            [{"i": 1, "n": [{"i": 2}, {"i": 3}]}],
            {"/guide.htm": {"i": [1], "t": ["Guide"], "b": [""]},
             "/one.htm": {"i": [2], "t": ["One"], "b": [""]},
             "/two.htm": {"i": [3], "t": ["Two"], "b": [""]}},
        ),
        "guide.htm": topic("Guide", "<p>The guide introduces the product and its parts.</p>"),
        "one.htm": topic("One", "<p>Step one installs the product on the server.</p>"
                                "<p>Step one also configures the default port.</p>"
                                "<img src='Resources/shot.png'>"),
        "two.htm": topic("Two", "<p>Step two connects the product to WebFOCUS.</p>"),
        "orphan.htm": topic("Orphan", "<p>A page that no TOC entry reaches at all.</p>"),
    })
    _png(html / "Resources/shot.png", b"shot")
    outputs = [("pkg/html/guide.htm", "guide.md", ""), ("pkg/html/one.htm", "one.md", ""),
               ("pkg/html/two.htm", "two.md", "")]
    if orphan:
        outputs.append(("pkg/html/orphan.htm", "unfiled/orphan.md", ""))
    state.record_output_map(SLUG, NUMBER, outputs)

    folder = config.root_dir / "repos/en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/1-0-0"
    one = "# One\n\nStep one installs the product on the server.\n"
    one += "" if drop_paragraph else "\nStep one also configures the default port.\n"
    one += "" if drop_image else "\n![](images/shot.png)\n"
    pages = {"guide.md": "# Guide\n\nThe guide introduces the product and its parts.\n", "one.md": one,
             "two.md": "# Two\n\nStep two connects the product to WebFOCUS.\n"}
    for name, body in pages.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(body, encoding="utf-8")
    _png(folder / "images/shot.png", b"shot")
    if move_entry:
        toc = ('docs:\n  - title: "Guide"\n    url: "guide.md"\n    subfolderlist:\n'
               '      - title: "One"\n        url: "one.md"\n  - title: "Two"\n    url: "two.md"\n')
    else:
        toc = ('docs:\n  - title: "Guide"\n    url: "guide.md"\n    subfolderlist:\n'
               '      - title: "One"\n        url: "one.md"\n      - title: "Two"\n        url: "two.md"\n')
    (folder / "toc.yml").write_text(toc, encoding="utf-8")
    if maps:
        _maps(folder, {f"{OLD}/{name}.htm": f"{name}.md#{name}" for name in ("guide", "one", "two")})
    return config.root_dir / "repos"


OLD = "https://docs.tibco.com/pub/prod/1.0.0/doc/html"


def _maps(folder: Path, rows: dict[str, str], product: dict[str, str] | None = None) -> None:
    """The version's `301.yml` and its product's, as `sync` writes them."""
    def write(path: Path, pairs: dict[str, str]) -> None:
        body = "".join(f"- from: {frm}\n  to: {to}\n  status: 301\n" for frm, to in pairs.items())
        path.write_text("redirects:\n" + body, encoding="utf-8")

    write(folder / "301.yml", rows)
    served = {frm: redirects.published("", "", "en-us", SLUG, "online-help", folder.name, to)
              for frm, to in rows.items()}
    write(folder.parent / "301.yml", served if product is None else product)


def _verify(config, state, target: Path, sample: int = 10, fetcher=None, host: str = "") -> FindingsRun:
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings, fetcher=fetcher,
                        base_url=host, redirect_sample=sample, seed=7)
    for folder in verifier.selection(SLUG, None):
        verifier.version(folder)
    findings.flush()
    return findings


def _codes(findings: FindingsRun) -> list[str]:
    return sorted(f.code for f in findings.recorded if f.code != "VERIFY_REDIRECT_SAMPLED")


def test_a_clean_version_produces_no_findings(config, state) -> None:
    assert _codes(_verify(config, state, _fixture(config, state))) == []


def test_another_languages_root_in_the_package_is_not_the_english_folders_loss(config, state) -> None:
    """Phase 64. WebFOCUS 9.3.5+ ships `html/ja-jp` as a Flare root of its own; the
    English folder was converted without it, so its topics are not missing."""
    target = _fixture(config, state)
    ja = config.extracted_dir("ibi", "webfocus") / SLUG / NUMBER / "pkg/html/ja-jp"
    build(ja, {
        "Data/HelpSystem.xml": manifest(default_url="Home.htm"),
        **toc_files([{"i": 1}], {"/guide.htm": {"i": [1], "t": ["ガイド"], "b": [""]}}),
        "guide.htm": topic("ガイド", "<p>製品の概要です。</p>"),
    })

    assert _codes(_verify(config, state, target)) == []


def test_only_known_drops_produce_no_loss(config, state) -> None:
    target = _fixture(config, state, orphan=True)

    assert _codes(_verify(config, state, target)) == ["VERIFY_TOPIC_UNFILED"]


def test_a_dropped_paragraph_image_and_moved_entry_are_exactly_what_is_found(config, state) -> None:
    target = _fixture(config, state, drop_paragraph=True, drop_image=True, move_entry=True)

    findings = _verify(config, state, target)

    assert _codes(findings) == ["VERIFY_IMAGE_MISSING", "VERIFY_TEXT_DROPPED", "VERIFY_TOC_MOVED"]
    dropped = next(f for f in findings.recorded if f.code == "VERIFY_TEXT_DROPPED")
    assert "Step one also configures the default port." in dropped.message


def test_the_selection_reads_only_online_help(config, state) -> None:
    target = _fixture(config, state)
    (target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "release-information/1-0-0").mkdir(parents=True)

    folders = [v for e in walk(target, SLUG, None, "online-help") for v in e.versions]
    assert [f.doc_class for f in folders] == ["online-help"]


def test_a_locale_keeps_only_that_languages_folders(config, state) -> None:
    """Phase 64. An English-only change is checked without re-reading the `loc-` tree."""
    target = _fixture(config, state)
    (target / "loc-ibi-webfocus-userdocs/ja-jp" / SLUG / "online-help/1-0-0").mkdir(parents=True)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, FindingsRun("verify"))

    assert [f.locale for f in verifier.selection(SLUG, None)] == ["en-us", "ja-jp"]
    assert [f.locale for f in verifier.selection(SLUG, None, locale="en-us")] == ["en-us"]


# -- Phase 58: records, status, triage, waves ---------------------------------------


def test_a_verify_result_is_kept_per_run_and_the_latest_is_read_back(state) -> None:
    base = {"slug": "prod", "version": "1.0.0", "scope": "local", "outcome": "lost", "errors": 2}
    state.record_verify({**base, "run_id": 1, "at": "2026-10-20T10:00:00+00:00"})
    state.record_verify({**base, "run_id": 2, "at": "2026-10-23T10:00:00+00:00", "outcome": "clean", "errors": 0})

    latest = state.verify_latest()[("prod", "1.0.0")]

    assert (latest["run_id"], latest["outcome"]) == (2, "clean")
    assert len(state._all("SELECT * FROM verify_result")) == 2


def test_verify_status_reads_not_verified_the_outcome_and_stale_after_a_later_sync() -> None:
    from docushift.reporting.status import _verify

    placed = {("sync", "ok"): ("2026-10-22T09:00:00+00:00", "target")}
    checked = {"at": "2026-10-23T10:00:00+00:00", "outcome": "explained"}

    assert _verify(None, {}, "") == ("", "")
    assert _verify(None, placed, "2026-10-22") == ("not-verified", "")
    assert _verify(checked, placed, "2026-10-22") == ("explained", "2026-10-23")
    resynced = {("sync", "ok"): ("2026-10-24T09:00:00+00:00", "target")}
    assert _verify(checked, resynced, "2026-10-24") == ("stale", "2026-10-23")


def test_the_shipped_triage_file_loads(repo_root: Path) -> None:
    from docushift.verify import triage

    entries = triage.load(repo_root / "config" / "verify-triage.yaml")

    assert {e.code for e in entries} >= {"VERIFY_PUBLISHED_ALT_DROPPED", "VERIFY_PUBLISHED_CALLOUT_UNRENDERED"}


def test_a_malformed_triage_entry_stops_the_run_naming_it(tmp_path: Path) -> None:
    import pytest

    from docushift.verify import triage

    path = tmp_path / "verify-triage.yaml"
    path.write_text("triage:\n  - code: VERIFY_TEXT_DROPPED\n    decision: platform\n    reason: AEM\n",
                    encoding="utf-8")

    with pytest.raises(triage.TriageError, match="entry 1: a `platform` decision needs"):
        triage.load(path)


def test_triage_matches_by_code_and_narrows_by_product_and_path() -> None:
    from docushift.verify import triage

    entries = [triage.Entry("VERIFY_TEXT_DROPPED", "accepted", "intro rewritten", slug="prod",
                            path="*/intro.md")]

    assert triage.match(entries, "VERIFY_TEXT_DROPPED", "prod", "1.0.0", "guide/intro.md") is entries[0]
    assert triage.match(entries, "VERIFY_TEXT_DROPPED", "other", "1.0.0", "guide/intro.md") is None
    assert triage.match(entries, "VERIFY_IMAGE_MISSING", "prod", "1.0.0", "guide/intro.md") is None


def test_a_triaged_loss_is_reported_and_the_version_reads_explained(config, state) -> None:
    from docushift.verify import triage

    target = _fixture(config, state, drop_paragraph=True)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify")
    entries = [triage.Entry("VERIFY_TEXT_DROPPED", "accepted", "rewritten on purpose", path="one.md")]
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings, triaged=entries)

    result = verifier.version(verifier.selection(SLUG, None)[0])
    findings.flush()

    assert result.outcome == "explained" and (result.errors, result.explained) == (0, 1)
    assert "[triage: accepted]" in findings.recorded[0].message
    assert next(r for r in result.rows if r["new_path"] == "one.md")["triage"] == "accepted"


def test_the_outcome_order_puts_logged_between_issues_and_explained() -> None:
    """Phase 77: logged = every finding triaged, one of them in Jira to fix later."""
    from docushift.verify import triage

    assert triage.outcome(1, 0, 1, 1) == "lost"
    assert triage.outcome(0, 1, 1, 1) == "issues"
    assert triage.outcome(0, 0, 1, 2) == "logged"
    assert triage.outcome(0, 0, 0, 2) == "explained"
    assert triage.outcome(0, 0, 0, 0) == "clean"


def test_a_logged_entry_needs_its_jira_key(tmp_path: Path) -> None:
    import pytest

    from docushift.verify import triage

    path = tmp_path / "verify-triage.yaml"
    path.write_text("triage:\n  - code: VERIFY_TEXT_DROPPED\n    decision: logged\n    reason: later\n",
                    encoding="utf-8")

    with pytest.raises(triage.TriageError, match="a `logged` decision needs its Jira `ticket`"):
        triage.load(path)


def _stored_wave(config, state):
    """A version verified `lost`, stored as `verify` stores it: findings and result."""
    target = _fixture(config, state, drop_paragraph=True)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify", store=state).start()
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings)
    folder = verifier.selection(SLUG, None)[0]
    result = verifier.version(folder)
    findings.flush()
    state.record_verify({"slug": SLUG, "version": result.version, "run_id": findings.run_id,
                         "at": "2026-11-11T10:00:00+00:00", "scope": result.scope, "target": str(folder.path),
                         "errors": result.errors, "warnings": result.warnings, "explained": result.explained,
                         "outcome": result.outcome})
    return result


def test_retriage_turns_a_logged_loss_into_logged_without_a_request(config, state) -> None:
    from docushift.verify import issues, triage

    assert _stored_wave(config, state).outcome == "lost"
    entries = [triage.Entry("VERIFY_TEXT_DROPPED", "logged", "fix later", ticket="DOCOPS-1")]

    changed = issues.retriage(state, entries, {})

    assert changed == [(SLUG, NUMBER, "lost", "logged")]
    assert state.verify_latest()[(SLUG, NUMBER)]["outcome"] == "logged"
    assert issues.retriage(state, entries, {}) == []  # nothing left to change


def test_the_issue_list_groups_by_kind_and_puts_unlogged_first(config, state) -> None:
    from docushift.verify import issues, triage

    _stored_wave(config, state)

    before = issues.build(state, [], {}, {SLUG: "webfocus"})
    after = issues.build(state, [triage.Entry("VERIFY_TEXT_DROPPED", "logged", "later", ticket="DOCOPS-1")],
                         {}, {SLUG: "webfocus"})

    dropped = next(r for r in before if r["code"] == "VERIFY_TEXT_DROPPED")
    assert (dropped["kind"], dropped["versions"], dropped["families"]) == ("unlogged", "1", "webfocus")
    assert dropped["example_page"] == "one.md" and "[triage" not in dropped["example_message"]
    logged = next(r for r in after if r["code"] == "VERIFY_TEXT_DROPPED")
    assert (logged["kind"], logged["decision"], logged["jira"]) == ("triaged", "logged", "DOCOPS-1")


def test_progress_counts_verified_and_left_per_family_and_bu() -> None:
    from docushift.verify import report

    def row(family: str, status: str) -> dict[str, str]:
        return {"bu": "tibco", "family": family, "verify_status": status}

    rows = report.progress([row("ems", "logged"), row("ems", "not-verified"), row("bw", "stale"),
                            row("bw", "clean")])

    by = {(r["bu"], r["family"]): r for r in rows}
    assert (by["tibco", "ems"]["verified"], by["tibco", "ems"]["left"], by["tibco", "ems"]["logged"]) == ("1", "1", "1")
    assert (by["tibco", "(all)"]["published"], by["tibco", "(all)"]["left"]) == ("4", "2")


def test_an_unexplained_loss_reads_lost(config, state) -> None:
    target = _fixture(config, state, drop_image=True)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, FindingsRun("verify"))

    assert verifier.version(verifier.selection(SLUG, None)[0]).outcome == "lost"


def test_a_wave_selects_by_bu_status_newest_version_and_size(config, state) -> None:
    target = _fixture(config, state)
    older = target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/0-9-0"
    older.mkdir(parents=True)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER), "0.9.0": make_version(SLUG, "0.9.0")}
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, FindingsRun("verify"))

    def segments(**kw) -> list[str]:
        return [f.segment for f in verifier.selection(None, None, **kw)]

    assert segments() == ["0-9-0", "1-0-0"]
    assert segments(latest_only=True) == ["1-0-0"]
    assert segments(bu="tibco") == []
    statuses = {(SLUG, NUMBER): "explained", (SLUG, "0.9.0"): "not-verified"}
    assert segments(statuses=statuses, wanted=("not-verified",)) == ["0-9-0"]
    assert segments(limit=1) == ["0-9-0"]


def test_each_run_keeps_its_own_report_and_the_index_links_it(config, state, tmp_path: Path) -> None:
    from docushift.verify import report

    target = _fixture(config, state)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, FindingsRun("verify"))
    result = verifier.version(verifier.selection(SLUG, None)[0])

    first = report.write_version(tmp_path, "ibi", result, "2026-10-23")
    second = report.write_version(tmp_path, "ibi", result, "2026-10-30")
    _, html = report.write_index(tmp_path, [{
        "bu": "ibi", "family": "webfocus", "slug": SLUG, "version": NUMBER, "verify_status": "clean",
        "verify_date": "2026-10-30", "scope": "local", "pages": "3", "errors": "0", "warnings": "0",
        "explained": "0", "findings": "", "commit": "", "report": "reports/verify/ibi/prod/1.0.0-2026-10-30.csv"}])

    assert first != second and first.is_file() and second.is_file()
    assert 'href="ibi/prod/1.0.0-2026-10-30.html"' in html.read_text(encoding="utf-8")


def test_the_staging_host_is_chosen_by_business_unit(project_root: Path) -> None:
    from docushift.config import ConfigManager

    (project_root / "config" / "publishing.yaml").write_text(
        'verify_base_urls:\n  ibi: "https://stg-docs.ibi.com/"\n  tibco: "https://stg-docs.tibco.com"\n',
        encoding="utf-8")

    assert ConfigManager(root_dir=project_root).verify_base_urls() == {
        "ibi": "https://stg-docs.ibi.com", "tibco": "https://stg-docs.tibco.com"}


# -- Phase 60: the 301 maps ----------------------------------------------------------


def _version_folder(target: Path) -> Path:
    return target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/1-0-0"


def test_a_version_without_its_301_map_is_lost(config, state) -> None:
    target = _fixture(config, state, maps=False)

    assert _codes(_verify(config, state, target)) == ["VERIFY_REDIRECT_MAP_MISSING"]


def test_only_the_version_map_is_read_in_either_shape(config, state) -> None:
    """Phase 72: no product-level map is compared any more, and the published
    `"old": "new"` shape reads like the working tree's list."""
    target = _fixture(config, state)
    folder = _version_folder(target)
    rows = {f"{OLD}/{n}.htm": f"/en-us/{SLUG}/online-help/1-0-0/{n}.md#{n}" for n in ("guide", "one", "two")}
    (folder / "301.yml").write_text("".join(f'"{old}": "{new}"\n' for old, new in rows.items()), encoding="utf-8")
    (folder.parent / "301.yml").unlink(missing_ok=True)

    assert _codes(_verify(config, state, target)) == []
    (folder / "301.yml").unlink()
    assert _codes(_verify(config, state, target)) == ["VERIFY_REDIRECT_MAP_MISSING"]


def test_an_asset_row_must_name_a_published_document(config, state) -> None:
    """Phase 72: an asset row's DAM path names `<doc-class>/<version>/<file>` of the
    product; it is checked for every row, and kept out of the page sample."""
    target = _fixture(config, state)
    folder = _version_folder(target)
    pdf = f"{OLD}/../pdf/guide.pdf"
    rows = {f"{OLD}/{n}.htm": f"/en-us/{SLUG}/online-help/1-0-0/{n}.md#{n}" for n in ("guide", "one", "two")}
    rows[pdf] = f"/content/dam/ibi/us/en/{SLUG}/user-guides/1-0-0/guide.pdf"
    (folder / "301.yml").write_text("".join(f'"{old}": "{new}"\n' for old, new in rows.items()), encoding="utf-8")

    assert _codes(_verify(config, state, target)) == ["VERIFY_REDIRECT_TARGET_MISSING"]
    document = folder.parent.parent / "user-guides" / "1-0-0" / "guide.pdf"
    document.parent.mkdir(parents=True)
    document.write_bytes(b"%PDF")
    # (The fixture's package ships no such PDF, so the documents check calls it extra.)
    assert "VERIFY_REDIRECT_TARGET_MISSING" not in _codes(_verify(config, state, target))


def test_a_sampled_row_into_a_missing_anchor_or_the_wrong_page_is_found(config, state) -> None:
    target = _fixture(config, state)
    _maps(_version_folder(target), {f"{OLD}/guide.htm": "guide.md#nowhere", f"{OLD}/one.htm": "two.md#two",
                                    f"{OLD}/two.htm": "gone.md"})

    findings = _verify(config, state, target)

    assert _codes(findings) == ["VERIFY_REDIRECT_TARGET_MISSING", "VERIFY_REDIRECT_TARGET_MISSING",
                                "VERIFY_REDIRECT_WRONG_PAGE"]


def test_a_zero_sample_checks_only_that_the_maps_are_there(config, state) -> None:
    target = _fixture(config, state)
    _maps(_version_folder(target), {f"{OLD}/one.htm": "two.md#two"})

    assert _codes(_verify(config, state, target, sample=0)) == []


def test_the_sample_is_repeatable_from_its_seed(tmp_path) -> None:
    rows = [(f"{OLD}/p{i}.htm", f"p{i}.md") for i in range(40)]
    ctx = redirect_maps.Context(tmp_path, "en-us", SLUG, "online-help", "1-0-0", "", [], {}, tmp_path, "body")

    assert redirect_maps._pick(rows, 5, 7, ctx) == redirect_maps._pick(rows, 5, 7, ctx)
    assert redirect_maps._pick(rows, 5, 7, ctx) != redirect_maps._pick(rows, 5, 8, ctx)
    assert len(redirect_maps._pick(rows, 50, 7, ctx)) == 40


def test_coverage_names_a_published_topic_with_no_row_and_counts_the_rest(tmp_path) -> None:
    folder = tmp_path / "online-help/1-0-0"
    folder.mkdir(parents=True)
    _maps(folder, {f"{OLD}/one.htm": "one.md"})
    pages = [f"{OLD}/one.htm", f"{OLD}/two.htm", f"{OLD}/orphan.htm", f"{OLD}/api/index.html"]
    sources = {"pkg/html/one.htm": "one.md", "pkg/html/two.htm": "two.md",
               "pkg/html/orphan.htm": "unfiled/orphan.md"}
    ctx = redirect_maps.Context(folder, "en-us", SLUG, "online-help", "1-0-0", "", pages, sources,
                                tmp_path, "body")

    issues = redirect_maps.check(ctx, 0, 1).issues

    assert [(i.code, i.path) for i in issues] == [("VERIFY_REDIRECT_UNMAPPED", "two.md"),
                                                  ("VERIFY_REDIRECT_UNCONVERTED", "")]
    assert "1 more are unpublished orphans" in issues[1].message


def test_staging_that_serves_no_target_is_not_yet_there_and_one_gap_is_unserved(config, state) -> None:
    target = _fixture(config, state)
    nothing = FakeFetcher({})

    assert "VERIFY_REDIRECT_NOT_ON_STAGING" in _codes(_verify(config, state, target, fetcher=nothing, host=BASE))

    guide = f"{BASE}/us/en/{SLUG}/online-help/1-0-0/guide.html"
    some = FakeFetcher({guide: (200, _served("/guide").encode())})
    codes = _codes(_verify(config, state, target, fetcher=some, host=BASE))
    assert codes.count("VERIFY_REDIRECT_UNSERVED") == 2
    assert "VERIFY_REDIRECT_NOT_ON_STAGING" not in codes


def _publish_merged(config) -> None:
    """`reframe.yaml` opting the fixture's BU into publishing its merged tree."""
    config.reframe_path.parent.mkdir(parents=True, exist_ok=True)
    config.reframe_path.write_text("bus:\n  ibi:\n    publish: true\n", encoding="utf-8")
    config._reframe_cache = None


def test_a_merge_left_on_disk_is_read_only_where_sync_publishes_it(config, state) -> None:
    """DOCOPS-366, Spotfire Statistica: a 21 Oct merge sat in `reframed/` while `sync`
    published `output/`; verify looked for 13,922 merged pages that were never published."""
    target = _fixture(config, state)
    reframed = config.reframed_path("ibi", "webfocus", SLUG, NUMBER)
    reframed.mkdir(parents=True, exist_ok=True)
    (reframed / "redirects.yml").write_text(
        "redirects:\n" + "".join(f"- from: {n}.md\n  to: merged.md#{n}\n" for n in ("one", "two")),
        encoding="utf-8")

    assert _codes(_verify(config, state, target)) == []

    _publish_merged(config)
    assert "VERIFY_TOPIC_MISSING" in _codes(_verify(config, state, target))


def test_a_page_opening_at_its_own_top_heading_matches_the_bare_toc_entry(config, state) -> None:
    """Phase 63's unmerged reframe maps a topic to `page.md#top`; the TOC lists `page.md`."""
    target = _fixture(config, state)
    _publish_merged(config)
    reframed = config.reframed_path("ibi", "webfocus", SLUG, NUMBER)
    reframed.mkdir(parents=True, exist_ok=True)
    (reframed / "redirects.yml").write_text(
        "redirects:\n" + "".join(f"- from: {n}.md\n  to: {n}.md#{n}\n" for n in ("guide", "one", "two")),
        encoding="utf-8")

    assert _codes(_verify(config, state, target)) == []


def test_escaped_markdown_and_a_run_together_label_are_not_dropped_text() -> None:
    source = texts.Text(["Copy the driver inside the <webfocus-ce>/wfs/lib folder now.",
                         "ResultYou can see five images loaded to your docker.",
                         "The URL is solr.{{ env | default }}.svc.cluster.local for the search."])
    page = texts.markdown_text("1. Copy the driver inside the \\<webfocus-ce>/wfs/lib folder now.\n\n"
                               "**Result** You can see five images loaded to your docker.\n\n"
                               "| Key | The URL is solr.{{ env \\| default }}.svc.cluster.local for the search. |\n")

    assert texts.coverage(source, page).missing == []


def test_a_bracket_written_as_an_entity_is_not_dropped_text() -> None:
    """The converter writes `<` as `&lt;` since DOCOPS-360, `<br>` included."""
    source = texts.Text(["Click Start > TIBCO BusinessEvents <version_number> > Studio.",
                         "Use the <br> code to insert line breaks in the string."])
    page = texts.markdown_text("Click **Start > TIBCO BusinessEvents &lt;version_number> > Studio**.\n\n"
                               "Use the &lt;br> code to insert line breaks in the string.\n")

    assert texts.coverage(source, page).missing == []


def test_a_heading_only_parent_given_a_page_is_the_same_parent() -> None:
    """Phase 63 gives a heading-only TOC row a generated page; its children did not move."""
    old = root([Node("Guide", None, [Node("One", "one.md"), Node("Two", "two.md")])])
    new = root([Node("Guide", "guide.md", [Node("One", "one.md"), Node("Two", "two.md")])])

    assert by_page(old, new).issues == []
    other = root([Node("Other", "other.md", [Node("One", "one.md"), Node("Two", "two.md")])])
    assert [i.kind for i in by_page(old, other).issues] == ["moved", "moved"]


def test_raw_html_entities_split_tokens_and_continued_lines_are_not_dropped_text() -> None:
    source = texts.Text(["All values come from <webfocus-ce>/scripts/helmfile and the defaults.",
                         "ETC_TAG = wfs-etc-9.3.7 (From export-defaults.sh)",
                         "NFS server with connectivity to PCF is available, You can check it using this command."])
    page = texts.markdown_text("<td>All values come from <code>&lt;webfocus-ce&gt;/scripts/helmfile</code> "
                               "and the defaults.</td>\n\n"
                               "<td>ETC_TAG = wfs-etc-<span>9.3.7</span> (From export-defaults.sh)</td>\n\n"
                               "NFS server with connectivity to PCF is available,\\\n"
                               "You can check it using this command.\n")

    assert texts.coverage(source, page).missing == []


# -- Phase 66: PDF-only versions -------------------------------------------------------

PDFS = {"install guide.pdf": b"%PDF install", "admin.pdf": b"%PDF admin"}


def _pdf_fixture(config, *, published=None, listed=None, extra=None) -> Path:
    """A package of PDFs only, and its `user-guides` folder as `sync` writes it."""
    package = config.extract_path("ibi", "webfocus", SLUG, NUMBER) / "pdf"
    package.mkdir(parents=True)
    for name, data in PDFS.items():
        (package / name).write_bytes(data)
    target = config.root_dir / "repos"
    folder = target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "user-guides/1-0-0"
    folder.mkdir(parents=True)
    for name, data in (PDFS if published is None else published).items():
        (folder / name).write_bytes(data)
    for name, data in (extra or {}).items():
        (folder / name).write_bytes(data)
    links = "".join(f"- [{n}]({n.replace(' ', '%20')})\n" for n in (PDFS if listed is None else listed))
    (folder / "index.md").write_text(f"---\ntitle: Guides\n---\n\n# Guides\n\n{links}", encoding="utf-8")
    (folder / "toc.yml").write_text("docs: []\n", encoding="utf-8")
    (folder / "metadata.yml").write_text("{}\n", encoding="utf-8")
    return target


def _verify_pdfs(config, state, target: Path):
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.OTHER)}
    findings = FindingsRun("verify")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings)
    results = [verifier.version(folder) for folder in verifier.selection(SLUG, None)]
    findings.flush()
    return findings, results


def test_a_pdf_only_version_published_as_shipped_is_clean(config, state) -> None:
    findings, results = _verify_pdfs(config, state, _pdf_fixture(config))

    assert _codes(findings) == []
    assert [(r.version, r.outcome) for r in results] == [(NUMBER, "clean")]
    assert sorted(row["new_path"] for row in results[0].rows) == [
        "user-guides/admin.pdf", "user-guides/install guide.pdf"]
    assert {row["published_status"] for row in results[0].rows} == {"ok"}


def test_a_missing_or_altered_pdf_is_lost(config, state) -> None:
    target = _pdf_fixture(config, published={"install guide.pdf": b"%PDF other"})

    findings, results = _verify_pdfs(config, state, target)

    assert _codes(findings) == ["VERIFY_DOCUMENT_CHANGED", "VERIFY_DOCUMENT_MISSING"]
    assert results[0].outcome == "lost"
    status = {row["new_path"]: (row["published_status"], row["findings"]) for row in results[0].rows}
    assert status["user-guides/admin.pdf"] == ("missing locally", "VERIFY_DOCUMENT_MISSING")


def test_an_unlisted_pdf_and_a_leftover_file_are_issues(config, state) -> None:
    target = _pdf_fixture(config, listed={"admin.pdf": b""}, extra={"old.pdf": b"%PDF old"})

    findings, results = _verify_pdfs(config, state, target)

    assert _codes(findings) == ["VERIFY_DOCUMENT_EXTRA", "VERIFY_DOCUMENT_UNLISTED"]
    assert results[0].outcome == "issues"


def test_a_version_with_help_and_pdfs_is_selected_once_and_both_are_checked(config, state) -> None:
    target = _fixture(config, state)
    package = config.extract_path("ibi", "webfocus", SLUG, NUMBER) / "pdf"
    package.mkdir(parents=True)
    (package / "admin.pdf").write_bytes(b"%PDF admin")
    guides = target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "user-guides/1-0-0"
    guides.mkdir(parents=True)
    (guides / "index.md").write_text("# Guides\n\n- [Admin](admin.pdf)\n", encoding="utf-8")
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings)

    folders = verifier.selection(SLUG, None)
    result = verifier.version(folders[0])

    assert [f.doc_class for f in folders] == ["online-help"]
    assert result.outcome == "lost"
    assert result.codes == {"VERIFY_DOCUMENT_MISSING": 1}
    assert [row["new_path"] for row in result.rows][-1] == "user-guides/admin.pdf"


def test_placing_the_help_or_the_documents_after_the_check_reads_stale() -> None:
    from docushift.reporting.status import _verify

    checked = {"at": "2026-10-23T10:00:00+00:00", "outcome": "clean"}
    before = ("2026-10-22T09:00:00+00:00", "target")
    after = ("2026-10-24T09:00:00+00:00", "target")

    assert _verify(checked, {("sync-docs", "ok"): after}, "2026-10-24") == ("stale", "2026-10-23")
    assert _verify(checked, {("sync", "ok"): before, ("sync-docs", "ok"): after}, "2026-10-22") == \
        ("stale", "2026-10-23")
    assert _verify(checked, {("sync", "ok"): before, ("sync-docs", "ok"): before}, "2026-10-22") == \
        ("clean", "2026-10-23")


def test_a_release_note_published_under_user_guides_is_missing_from_its_own_folder(config, state) -> None:
    """Measured on Omni-Gen 4.3.0: published before release notes had their own folder."""
    target = _pdf_fixture(config, extra={"prod_1.0.0_release_notes.pdf": b"%PDF notes"})
    (config.extract_path("ibi", "webfocus", SLUG, NUMBER) / "pdf/prod_1.0.0_release_notes.pdf").write_bytes(
        b"%PDF notes")

    _, results = _verify_pdfs(config, state, target)

    status = {row["new_path"]: (row["published_status"], row["findings"]) for row in results[0].rows}
    assert status["user-guides/prod_1.0.0_release_notes.pdf"] == ("extra", "VERIFY_DOCUMENT_EXTRA")
    assert status["release-information/prod_1.0.0_release_notes.pdf"] == ("missing locally",
                                                                          "VERIFY_DOCUMENT_MISSING")


def test_a_translated_folder_reads_the_english_package_it_ships_in(config, state) -> None:
    """Phase 66. A `--locale ja-jp` run has no extracted tree of its own: the translated
    help ships inside the English package, so the check must find it there."""
    import shutil

    from docushift.config import ConfigManager

    target = _fixture(config, state)
    english = target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/1-0-0"
    shutil.copytree(english, target / "loc-ibi-webfocus-userdocs/ja-jp" / SLUG / "online-help/1-0-0")
    localized = ConfigManager(root_dir=config.root_dir, locale="ja-jp")
    ja_state = localized.state_store()
    ja_state.record_output_map(SLUG, NUMBER, [("pkg/html/guide.htm", "guide.md", ""),
                                              ("pkg/html/one.htm", "one.md", ""), ("pkg/html/two.htm", "two.md", "")])
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    verifier = Verifier(localized, Catalog(products={SLUG: product}), ja_state, target, FindingsRun("verify"))

    results = [verifier.version(f) for f in verifier.selection(SLUG, None, locale="ja-jp")]

    # Compared page by page, nothing lost; the fixture has no `ja-jp` Flare root or
    # product-level 301.yml, which is what the two other codes say.
    assert [(r.folder.locale, r.skipped, len(r.rows)) for r in results] == [("ja-jp", "", 3)]
    # Phase 72: no product-level map is asked for, so none is missing.
    assert set(results[0].codes) == {"VERIFY_TOC_UNCHECKED"}
    ja_state.close()


def test_a_default_run_checks_each_language_against_its_own_conversion(config, state, catalog) -> None:
    """Phase 66. Without `--locale` a `ja-jp` folder was read with the English output map
    and its result replaced the English one in `state.db`; its report, another
    language's of the same day. Each language now runs on its own state and report."""
    import datetime
    import shutil

    from click.testing import CliRunner

    from docushift.cli import main
    from docushift.config import ConfigManager
    from docushift.state import StateStore

    target = _fixture(config, state)
    english = target / "en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/1-0-0"
    shutil.copytree(english, target / "loc-ibi-webfocus-userdocs/ja-jp" / SLUG / "online-help/1-0-0")
    ja_state = ConfigManager(root_dir=config.root_dir, locale="ja-jp").state_store()
    ja_state.record_output_map(SLUG, NUMBER, [("pkg/html/guide.htm", "guide.md", "")])
    ja_state.close()
    built = make_product(SLUG, bu="ibi", family="webfocus")
    built.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    catalog.merge_fetch_results([built])

    result = CliRunner().invoke(main, ["--root", str(config.root_dir), "verify", "--target-dir", str(target),
                                       "--skip-published", "--live-sample", "0", "--redirect-sample", "0"],
                                color=False)

    assert "Traceback" not in result.output, result.output
    english_result = StateStore(config.state_db_path).verify_latest()[(SLUG, NUMBER)]
    ja = ConfigManager(root_dir=config.root_dir, locale="ja-jp").state_store()
    japanese_result = ja.verify_latest()[(SLUG, NUMBER)]
    ja.close()
    assert "/en-us/" in english_result["target"].replace("\\", "/")
    assert "/ja-jp/" in japanese_result["target"].replace("\\", "/")
    # Each against its own output map: three English pages, one Japanese.
    assert (english_result["pages"], japanese_result["pages"]) == (3, 1)
    day = datetime.date.today().isoformat()
    reports = sorted(p.name for p in (config.root_dir / "reports/verify/ibi" / SLUG).glob("*.csv"))
    assert reports == [f"{NUMBER}-{day}.csv", f"{NUMBER}-ja-jp-{day}.csv"]


def test_repo_rooted_maps_read_like_folder_relative_ones(config, state) -> None:
    """Phase 68: `sync` publishes `to` from the repo root. The checks read it back
    folder-relative, and a wrong anchor is still found through the prefix."""
    target = _fixture(config, state, maps=False)
    folder = _version_folder(target)
    root = f"/en-us/{SLUG}/online-help/1-0-0/"
    rows = {f"{OLD}/{name}.htm": f"{root}{name}.md#{name}" for name in ("guide", "one", "two")}
    _maps(folder, rows, product=rows)

    assert _codes(_verify(config, state, target)) == []

    rows[f"{OLD}/one.htm"] = f"{root}one.md#nowhere"
    _maps(folder, rows, product=rows)
    assert _codes(_verify(config, state, target)) == ["VERIFY_REDIRECT_TARGET_MISSING"]


def test_a_live_page_is_compared_with_its_own_topic_on_a_merged_page(config, state) -> None:
    """Phase 58, step 8: a merged page holds three topics; the live `one.htm` is checked
    against `one.htm`, not whichever topic of the page came first (2 false drifts on
    Foresight Connect with FHIR 1.0.1)."""
    target = _fixture(config, state)
    _publish_merged(config)
    reframed = config.reframed_path("ibi", "webfocus", SLUG, NUMBER)
    reframed.mkdir(parents=True, exist_ok=True)
    (reframed / "redirects.yml").write_text(
        "redirects:\n" + "".join(f"- from: {n}.md\n  to: guide.md#{n}\n" for n in ("one", "two")), encoding="utf-8")
    folder = config.root_dir / "repos/en-us-ibi-webfocus-userdocs/en-us" / SLUG / "online-help/1-0-0"
    _maps(folder, {f"{OLD}/one.htm": "guide.md#one"})
    one = (config.extracted_dir("ibi", "webfocus") / SLUG / NUMBER / "pkg/html/one.htm").read_bytes()
    fetcher = FakeFetcher({f"{OLD}/one.htm": (200, one)})

    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings, fetcher=fetcher,
                        live_sample=5)
    for found in verifier.selection(SLUG, None):
        verifier.version(found)
    findings.flush()
    assert "VERIFY_LIVE_DRIFT" not in [f.code for f in findings.all]


def test_placeholders_in_angle_brackets_and_a_fence_on_a_list_item_are_page_text() -> None:
    """DOCOPS-366. `\\<var>` in a Windows path is a tag; `< version_number >` (a space
    after `<`) and `&lt;version_number>` are text as Markdown shows them; a fence opened
    on a list item's line pairs with its own close, so later code blocks are read."""
    source = texts.Text([
        r"The scripts are created in the TIBCO_HOME\bw\palettes\oracleebs\version_number\sql directory:",
        "Click Start > All Programs > TIBCO Business Studio <version_number > Studio for Designers.",
        "Open the TIBCO Business Studio <version_number> folder for the designers.",
        '<appender name="FILE" class="ch.qos.logback.core.FileAppender"> <file>c:/.log</file> </appender>',
    ])
    page = texts.markdown_text(
        '<td>The scripts are created in the <span class="filepath"><var class="varname">TIBCO_HOME</var>'
        r'\bw\palettes\oracleebs\<var class="varname">version_number</var>\sql</span> directory:</td>'
        "\n\n"
        "- Click **Start > All Programs > TIBCO Business Studio < version_number > Studio for Designers**.\n"
        "- Open the TIBCO Business Studio &lt;version_number> folder for the designers.\n\n"
        "   - ```\n"
        '     <logger name="com.tibco.bw.palette.oerp.runtime"><level value="DEBUG"/></logger>\n'
        "     ```\n\n"
        "2. Add the node:\n\n"
        "   ```\n"
        '   <appender name="FILE" class="ch.qos.logback.core.FileAppender">\n'
        "      <file>c:/.log</file>\n"
        "   </appender>\n"
        "   ```\n")

    assert texts.coverage(source, page).missing == []


def test_a_version_whose_old_menu_sits_under_unfiled_has_lost_its_menu(config, state) -> None:
    """DOCOPS-366: more than half the pages the old TOC lists are under `unfiled/`
    (OData S/4HANA 6.4.0, SAP BTP 6.0.0); a few there stay a note."""
    target = _fixture(config, state)
    state.record_output_map(SLUG, NUMBER, [("pkg/html/guide.htm", "guide.md", ""),
                                           ("pkg/html/one.htm", "unfiled/one.md", ""),
                                           ("pkg/html/two.htm", "unfiled/two.md", "")])
    findings = _verify(config, state, target)

    assert "VERIFY_TOC_LOST" in _codes(findings)
    lost = next(f for f in findings.recorded if f.code == "VERIFY_TOC_LOST")
    assert lost.message.startswith("2 of the 3 pages")

    state.record_output_map(SLUG, NUMBER, [("pkg/html/guide.htm", "guide.md", ""),
                                           ("pkg/html/one.htm", "one.md", ""),
                                           ("pkg/html/two.htm", "unfiled/two.md", "")])
    assert "VERIFY_TOC_LOST" not in _codes(_verify(config, state, target))


# -- Phase 80: a product published under its publish name -------------------------


def test_a_product_moved_to_its_publish_name_is_read_at_the_short_url(config, state) -> None:
    """Found under its folder, looked up by its slug, and every staging URL names the folder."""
    target = _fixture(config, state)
    home = target / "en-us-ibi-webfocus-userdocs/en-us"
    (home / SLUG).rename(home / "prd")
    config.publish_names_path.write_text(f"{SLUG}: prd\n", encoding="utf-8")
    asked: list[str] = []

    class Recording(FakeFetcher):
        def get(self, url: str, fresh: bool | None = None) -> Fetched:
            asked.append(url)
            return super().get(url)

    product = make_product(SLUG, bu="ibi", family="webfocus")
    (folder,) = Verifier(config, Catalog(products={SLUG: product}), state, target,
                         FindingsRun("verify")).selection(SLUG, None)
    findings = _verify(config, state, target, fetcher=Recording({}), host=BASE)

    assert (folder.slug, folder.folder_name) == (SLUG, "prd")
    assert folder.relative.as_posix() == "en-us-ibi-webfocus-userdocs/en-us/prd/online-help/1-0-0"
    assert asked and all(url.startswith(f"{BASE}/us/en/prd/online-help/1-0-0") for url in asked)
    assert {f.slug for f in findings.recorded} == {SLUG}
    assert "VERIFY_TOPIC_MISSING" not in _codes(findings)


# -- concurrent fetching (verify speed-up, 2026-11-14) ------------------------------


class SlowFetcher(FakeFetcher):
    """A fake site that answers out of order: each URL waits its own few milliseconds."""

    def __init__(self, pages: dict[str, tuple[int, bytes]], workers: int) -> None:
        super().__init__(pages)
        self.workers, self.asked = workers, []
        self.running = self.most = 0
        self._lock = threading.Lock()

    def get(self, url: str, fresh: bool | None = None) -> Fetched:
        with self._lock:
            self.asked.append(url)
            self.running += 1
            self.most = max(self.most, self.running)
        time.sleep((zlib.crc32(url.encode()) % 7) / 1000 + 0.002)
        try:
            return super().get(url)
        finally:
            with self._lock:
                self.running -= 1


def _staged_site() -> dict[str, tuple[int, bytes]]:
    """The fixture's three pages on staging: one picture's bytes changed, one sentence lost."""
    path = f"/us/en/{SLUG}/online-help/1-0-0"
    menu = _item("Guide", f"{path}/guide.html", _item("One", f"{path}/one.html") + _item("Two", f"{path}/two.html"))
    shot = f"/content/dam/ibi{path}/images/shot.png"
    return {
        f"{BASE}{path}/guide.html": (200, _served("/guide", "<p>The guide introduces the product and its parts.</p>",
                                                  menu).encode()),
        f"{BASE}{path}/one.html": (200, _served("/one", f"<p>Step one installs the product on the server.</p>"
                                                f"<img src='{shot}'>", menu, title="One").encode()),
        f"{BASE}{path}/two.html": (200, _served("/two", "<p>Nothing else.</p>", menu, title="Two").encode()),
        f"{BASE}{shot}": (200, b"other bytes"),
        f"{OLD}/one.htm": (200, topic("One", "<p>Step one installs the product on the server.</p>"
                                             "<p>A sentence the live site added later on.</p>").encode()),
        f"{OLD}/two.htm": (404, b""),
    }


def _findings_with(config, state, target: Path, workers: int) -> tuple[list[tuple[str, str, str]], SlowFetcher]:
    fetcher = SlowFetcher(_staged_site(), workers)
    product = make_product(SLUG, bu="ibi", family="webfocus")
    product.versions = {NUMBER: make_version(SLUG, NUMBER, engine=SourceEngine.FLARE)}
    findings = FindingsRun("verify")
    verifier = Verifier(config, Catalog(products={SLUG: product}), state, target, findings, fetcher=fetcher,
                        base_url=BASE, live_sample=5, redirect_sample=10, seed=7)
    rows = []
    for folder in verifier.selection(SLUG, None):
        result = verifier.version(folder)
        rows += [(r["new_path"], r["findings"], r["published_status"]) for r in result.rows]
    findings.flush()
    return [(f.code, f.path, f.message) for f in findings.recorded] + [("row", *r) for r in rows], fetcher


def test_many_workers_find_the_same_things_in_the_same_order_as_one(config, state) -> None:
    target = _fixture(config, state, drop_paragraph=True)

    one, serial = _findings_with(config, state, target, workers=1)
    many, parallel = _findings_with(config, state, target, workers=6)

    codes = {code for code, *_ in one}
    assert {"VERIFY_PUBLISHED_TEXT_DIFF", "VERIFY_PUBLISHED_IMAGE_BROKEN", "VERIFY_LIVE_DRIFT"} <= codes
    assert many == one
    assert sorted(parallel.asked) == sorted(serial.asked)
    assert serial.most == 1 and parallel.most > 1


def test_fan_out_keeps_the_order_it_was_given() -> None:
    fetcher = SlowFetcher({}, workers=4)

    assert fetch.fan_out(fetcher, lambda n: fetcher.get(f"u{n}").url, range(20)) == [f"u{n}" for n in range(20)]
    assert fetcher.most > 1


class _Response:
    def __init__(self, url: str) -> None:
        self.status_code, self.content, self.headers = 200, f"body of {url}".encode() * 1000, {}


class _Session:
    def __init__(self) -> None:
        self.calls = 0

    def get(self, url: str, timeout: float) -> _Response:
        self.calls += 1
        time.sleep(0.001)
        return _Response(url)


def _offline(tmp_path: Path, monkeypatch, **kwargs) -> fetch.Fetcher:
    sessions: list[_Session] = []

    def build(crawl, accept=None):
        sessions.append(_Session())
        return sessions[-1]

    monkeypatch.setattr(fetch, "build_session", build)
    fetcher = fetch.Fetcher(tmp_path / "verify", {}, **kwargs)
    fetcher.sessions = sessions
    return fetcher


def test_the_page_cache_is_written_whole_from_many_threads(tmp_path: Path, monkeypatch) -> None:
    """Body then meta, each through a temporary file and a rename: no `.tmp` left, no
    torn entry, and a second run reads every page back without a request."""
    fetcher = _offline(tmp_path, monkeypatch, workers=8)
    urls = [f"https://stg.example.com/p{n % 10}.html" for n in range(40)]  # each URL asked four times

    got = fetch.fan_out(fetcher, fetcher.get, urls)

    assert [g.body for g in got] == [f"body of {u}".encode() * 1000 for u in urls]
    assert not list((tmp_path / "verify").rglob("*.tmp"))
    assert len(list((tmp_path / "verify").rglob("*.json"))) == 10
    again = _offline(tmp_path, monkeypatch, workers=8)
    assert [g.body for g in fetch.fan_out(again, again.get, urls)] == [g.body for g in got]
    assert again.requests == 0


def test_a_refresh_fetches_each_url_once_per_run(tmp_path: Path, monkeypatch) -> None:
    _offline(tmp_path, monkeypatch).get("https://stg.example.com/icon.png")
    fetcher = _offline(tmp_path, monkeypatch, refresh=True)

    for _ in range(3):
        fetcher.get("https://stg.example.com/icon.png")

    assert fetcher.requests == 1


def test_a_failed_write_leaves_the_old_entry_and_no_temp_file(tmp_path: Path, monkeypatch) -> None:
    fetcher = _offline(tmp_path, monkeypatch)
    url = "https://stg.example.com/p.html"
    fetcher.get(url)
    meta, body = fetcher._paths(url)
    before = body.read_bytes()

    def broken(staging: Path, target: Path) -> None:
        raise PermissionError("held open")

    monkeypatch.setattr(fetch, "replace_file", broken)
    refreshed = _offline(tmp_path, monkeypatch, refresh=True)
    with pytest.raises(PermissionError):
        refreshed.get(url)
    assert body.read_bytes() == before and meta.is_file()
    assert not list((tmp_path / "verify").rglob("*.tmp"))


def test_only_the_main_element_is_parsed_and_the_article_is_the_same() -> None:
    """The menu is most of a staging page's bytes (BusinessWorks: ~450 KB a page)."""
    menu = "".join(_item(f"Page {n}", f"/p{n}.html") for n in range(50))
    html = _served("/guide", "<p>Body text <b>here</b>.</p>", menu)

    soup = published._main_soup(html)

    assert soup.select_one(published.MENU) is None
    assert str(soup.select_one(published.ARTICLE)) == str(BeautifulSoup(html, "html.parser").select_one(
        published.ARTICLE))
    assert published._main_soup("<html><body><p>no main</p></body></html>").select_one("p") is not None


# ---- Phase 85 (DOCOPS-383): a refusal is waited out, never cached, never "missing" ----

class _Answers:
    """A session answering from a script of (status, headers) per call; then 200."""

    def __init__(self, script: list[tuple[int, dict]]) -> None:
        self.script, self.calls = list(script), 0

    def get(self, url: str, timeout: float) -> _Response:
        self.calls += 1
        out = _Response(url)
        if self.script:
            out.status_code, out.headers = self.script.pop(0)
        return out


def _scripted(tmp_path: Path, monkeypatch, script, crawl=None) -> tuple[fetch.Fetcher, list[float]]:
    session = _Answers(script)
    monkeypatch.setattr(fetch, "build_session", lambda crawl, accept=None: session)
    slept: list[float] = []
    fetcher = fetch.Fetcher(tmp_path / "verify", {"refusal_rounds": 3, "refusal_wait_seconds": 30,
                                                  **(crawl or {})}, sleep=slept.append)
    fetcher.session_ = session
    # The cool-down is measured on the monotonic clock: make each sleep advance it.
    clock = [1000.0]
    monkeypatch.setattr(fetch.time, "monotonic", lambda: clock[0])
    fetcher._sleep = lambda s: (slept.append(s), clock.__setitem__(0, clock[0] + s))
    return fetcher, slept


def test_a_429_is_waited_out_then_the_page_is_cached_once(tmp_path: Path, monkeypatch) -> None:
    fetcher, slept = _scripted(tmp_path, monkeypatch, [(429, {}), (429, {})])

    got = fetcher.get("https://stg.example.com/p.html")

    assert got.status == 200 and fetcher.cooldowns == 2
    assert slept == [30.0, 60.0]  # 30 s, doubling
    meta, _ = fetcher._paths("https://stg.example.com/p.html")
    assert json.loads(meta.read_text(encoding="utf-8"))["status"] == 200


def test_retry_after_is_honoured(tmp_path: Path, monkeypatch) -> None:
    fetcher, slept = _scripted(tmp_path, monkeypatch, [(429, {"Retry-After": "7"})])

    assert fetcher.get("https://stg.example.com/p.html").ok
    assert slept == [7.0]


def test_a_page_refused_every_round_is_not_cached(tmp_path: Path, monkeypatch) -> None:
    fetcher, _ = _scripted(tmp_path, monkeypatch, [(429, {})] * 3)

    got = fetcher.get("https://stg.example.com/p.html")

    assert got.refused and fetcher.refused == 1
    assert not list((tmp_path / "verify").rglob("*.json"))


def test_a_refusal_stored_before_phase_85_is_asked_again(tmp_path: Path, monkeypatch) -> None:
    fetcher, _ = _scripted(tmp_path, monkeypatch, [])
    url = "https://stg.example.com/p.html"
    meta, body = fetcher._paths(url)
    meta.parent.mkdir(parents=True)
    body.write_bytes(b"Too Many Requests")
    meta.write_text(json.dumps({"url": url, "status": 429}), encoding="utf-8")

    assert fetcher.get(url).ok and fetcher.requests == 1


def test_the_first_refusal_halves_the_rate(tmp_path: Path, monkeypatch) -> None:
    fetcher, _ = _scripted(tmp_path, monkeypatch, [(503, {}), (503, {})], {"rate_limit_per_second": 1})

    fetcher.get("https://stg.example.com/p.html")

    assert fetcher.throttle._min_interval == 2.0  # 1/s became 1 every 2 s, once


def test_a_refused_page_is_not_reported_missing(tmp_path: Path) -> None:
    folder = tmp_path / "online-help" / "1-0-0"
    folder.mkdir(parents=True)
    (folder / "guide.md").write_text("# Guide\n\nBody.\n", encoding="utf-8")
    menu = _item("Guide", "/us/en/prod/online-help/1-0-0/guide.html")
    url = f"{BASE}/us/en/prod/online-help/1-0-0/guide.html"
    fetcher = FakeFetcher({VERSION: (200, _served("", menu=menu).encode()), url: (429, b"")})

    checked = published.check(fetcher, VERSION, root([Node("Guide", "guide.md")]), folder)

    assert checked.pages["guide.md"].status == "refused"


def test_a_refused_menu_page_marks_the_version_refused_not_unserved(tmp_path: Path) -> None:
    fetcher = FakeFetcher({VERSION: (429, b"")})

    checked = published.check(fetcher, [VERSION], root([Node("Guide", "guide.md")]), tmp_path)

    assert not checked.reachable and checked.refused
    unserved = published.check(FakeFetcher({VERSION: (404, b"")}), [VERSION],
                               root([Node("Guide", "guide.md")]), tmp_path)
    assert not unserved.reachable and not unserved.refused


def test_the_refused_finding_is_a_warning() -> None:
    from docushift.reporting.findings import REGISTRY, Severity

    assert REGISTRY["VERIFY_PUBLISHED_PAGE_REFUSED"].severity is Severity.WARNING


# -- Phase 95: refetch only what staging rebuilt, or what changed ----------------


def test_fresh_overrides_the_runs_refresh_for_one_url(tmp_path: Path, monkeypatch) -> None:
    url = "https://stg.example.com/p.html"
    assert _offline(tmp_path, monkeypatch).cached_at(url) is None
    _offline(tmp_path, monkeypatch).get(url)
    assert _offline(tmp_path, monkeypatch).cached_at(url) is not None

    refreshing = _offline(tmp_path, monkeypatch, refresh=True)
    refreshing.get(url, fresh=False)
    assert refreshing.requests == 0
    plain = _offline(tmp_path, monkeypatch)
    plain.get(url, fresh=True)
    plain.get(url, fresh=True)  # once per run, as with --refresh
    assert plain.requests == 1


def test_a_url_not_cached_is_fetched_even_when_not_fresh(tmp_path: Path, monkeypatch) -> None:
    fetcher = _offline(tmp_path, monkeypatch)
    fetcher.get("https://stg.example.com/new.html", fresh=False)
    assert fetcher.requests == 1


def test_the_last_published_day_is_read_from_the_page() -> None:
    html = '<span class="label">Last published</span> <span class="v">Nov 20, 2026</span>'
    assert str(published.last_published(html)) == "2026-11-20"
    assert published.last_published("<p>no date here</p>") is None


def test_only_changed_pages_and_pictures_are_fetched_fresh(tmp_path: Path) -> None:
    folder = tmp_path / "online-help" / "1-0-0"
    _png(folder / "images/a.png", b"repo bytes")
    (folder / "one.md").write_text("# One\n\n![A](images/a.png)\n", encoding="utf-8")
    (folder / "two.md").write_text("# Two\n\nText.\n", encoding="utf-8")
    menu = (_item("One", "/us/en/prod/online-help/1-0-0/one.html")
            + _item("Two", "/us/en/prod/online-help/1-0-0/two.html"))
    one, two = (f"{BASE}/us/en/prod/online-help/1-0-0/{n}.html" for n in ("one", "two"))
    picture = f"{BASE}/content/dam/ibi/us/en/prod/online-help/1-0-0/images/a.png"
    fetcher = FakeFetcher({
        VERSION: (200, _served("", menu=menu).encode()),
        one: (200, _served("/one", f"<img src='{picture}'>", menu, title="One").encode()),
        two: (200, _served("/two", "<p>Text.</p>", menu, title="Two").encode()),
        picture: (200, b"repo bytes"),
    })

    published.check(fetcher, VERSION, root([Node("One", "one.md"), Node("Two", "two.md")]), folder,
                    changed={"two.md", "images/a.png"})

    asked = dict(fetcher.fresh_asked)
    assert (asked[VERSION], asked[one], asked[two], asked[picture]) == (None, False, True, True)


class _Dated:
    """A fetcher whose landing page says when it was published, and when the cache had it."""

    def __init__(self, published_on: str | None, cached: float | None) -> None:
        self.refresh, self.published_on, self.cached = False, published_on, cached

    def cached_at(self, url: str) -> float | None:
        return self.cached

    def get(self, url: str, fresh: bool | None = None) -> Fetched:
        date = f"<span>Last published</span><span>{self.published_on}</span>" if self.published_on else ""
        return Fetched(url, 200, _served("/home", date, _item("Guide", "/g.html")).encode())


def _choose(tmp_path: Path, fetcher, changed_only: bool = False, last: dict | None = None):
    from types import SimpleNamespace

    from docushift.verify.driver import VersionResult

    folder_path = tmp_path / "prod" / "online-help" / "1-0-0"
    folder_path.mkdir(parents=True, exist_ok=True)
    (folder_path / "toc.yml").write_text("docs:\n- title: Guide\n  url: home.md\n", encoding="utf-8")
    folder = SimpleNamespace(path=folder_path, locale="en-us", folder_name="prod", doc_class="online-help",
                             segment="1-0-0", slug="prod")
    state = SimpleNamespace(verify_latest=lambda: {("prod", "1.0.0"): last} if last else {})
    verifier = Verifier(None, None, state, tmp_path, FindingsRun("verify"), fetcher=fetcher,
                        refresh_rebuilt=True, changed_only=changed_only)
    result = VersionResult(folder)
    return verifier._choose_refresh(result, folder, "1.0.0", BASE), result


def test_a_version_not_rebuilt_since_the_cache_is_read_from_the_cache(tmp_path: Path) -> None:
    import datetime

    cached = datetime.datetime(2026, 11, 22, 10).timestamp()
    fetcher = _Dated("Nov 20, 2026", cached)
    _, result = _choose(tmp_path, fetcher)
    assert fetcher.refresh is False and result.fetch_note.startswith("from cache")

    fetcher = _Dated("Nov 22, 2026", cached)  # rebuilt the same day: fetched again, to be safe
    _choose(tmp_path, fetcher)
    assert fetcher.refresh is True

    for unknown in (_Dated(None, cached), _Dated("Nov 20, 2026", None)):
        _choose(tmp_path, unknown)
        assert unknown.refresh is True


def test_changed_only_falls_back_to_the_whole_version_without_a_recorded_commit(tmp_path: Path) -> None:
    fetcher = _Dated("Nov 25, 2026", None)
    changed, result = _choose(tmp_path, fetcher, changed_only=True)
    assert changed is None and fetcher.refresh is True and result.fetch_note.startswith("fetched again")


def test_a_commit_since_the_cache_means_fetch_again_though_the_landing_day_is_old(tmp_path: Path,
                                                                                    monkeypatch) -> None:
    import datetime

    from docushift.verify import driver

    cached = datetime.datetime(2026, 11, 22, 10).timestamp()
    monkeypatch.setattr(driver, "_last_commit_time", lambda path: cached - 3600)  # within the build lag
    fetcher = _Dated("Nov 13, 2026", cached)
    _, result = _choose(tmp_path, fetcher)
    assert fetcher.refresh is True and "committed" in result.fetch_note

    monkeypatch.setattr(driver, "_last_commit_time", lambda path: cached - 5 * 24 * 3600)
    fetcher = _Dated("Nov 13, 2026", cached)
    _choose(tmp_path, fetcher)
    assert fetcher.refresh is False
