"""B: what stg-docs.ibi.com serves, against the published repo (Phase 55).

The probe (2026-10-22) settled the shape this module reads:

- The version's own page is `{base}/{country}/{lang}/{slug}/{doc-class}/{segment}.html`
  (`en-us` -> `us/en`), and every page carries the **whole menu** in its HTML,
  fully expanded: `nav.cmp-navigation` -> `ul.cmp-navigation__group` ->
  `li.cmp-navigation__item` -> `a.cmp-navigation__item-link`. So the menu is read
  once, matched to `toc.yml` by title (`toc.by_title`), and each page's URL comes
  from the menu. No URL is derived by rule: below the version, AEM paths follow the
  menu, not the repo (`installation/overview.md` is `installation_guide/overview.html`).
- **An unknown path is served the docs home page with HTTP 200** (ibi; stg-docs.tibco.com
  answers 404, probe 2026-11-09). A page counts as found only when its
  `main[data-page-path]` names the path that was asked for.
- The article is `main#section-topic div.topic-renderer__content`; everything else
  on the page is chrome.
- Images are served from `/content/dam/.../{slug}/{doc-class}/{segment}/<repo path>`
  with the repo's own bytes, so they are compared by hash.
- A GitHub alert renders as `<a ... data-attr-keyref="!NOTE">` with no label
  (Phase 56); each one left is counted.
- **The menu lists pages only** (TIBCO, 2026-11-09). A merged page's section rows
  (`page.md#anchor`) are not in it; the page's "In this article" panel links them by
  the heading's `id`. So the menu is compared with `toc.pages_only`; the section rows
  are checked as link targets (`verify/anchors.py`).
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup, Tag

from docushift.verify import images as pictures
from docushift.verify import text as texts
from docushift.verify.fetch import Fetcher, fan_out
from docushift.verify.toc import Comparison, Node, by_title, pages_only

MENU = "nav.cmp-navigation"
ARTICLE = "main#section-topic div.topic-renderer__content"
PAGE_PATH = "main[data-page-path]"
TITLE = "main#section-topic h1#topic-title"
_HEADINGS = ["h1", "h2", "h3", "h4", "h5", "h6"]


def version_url(base: str, locale: str, slug: str, doc_class: str, segment: str) -> str:
    """`https://host/us/en/{slug}/{doc-class}/{segment}.html` for `en-us`."""
    lang, _, country = locale.lower().partition("-")
    region = f"{country}/{lang}" if country else lang
    return f"{base.rstrip('/')}/{region}/{slug}/{doc_class}/{segment}.html"


def entry_urls(base: str, locale: str, slug: str, doc_class: str, segment: str, toc: Node) -> list[str]:
    """Where to read the version's menu from, best first.

    The version's own URL (`.../9-3-8.html`) is a landing stub with no menu and no
    article (2026-10-23). A **top-level** `toc.yml` row is served as its page stem,
    lowercased, under the version (`_templates/Home.md` -> `.../9-3-8/home.html`,
    the probe), so the first row's page is where the menu is read. The stub is the
    fallback.
    """
    version = version_url(base, locale, slug, doc_class, segment)
    first = next((row.key for row in toc.children if row.key), None)
    urls = []
    if first:
        stem = PurePosixPath(first.partition("#")[0]).stem.lower()
        urls.append(f"{version[: -len('.html')]}/{stem}.html")
    return [*urls, version]


def read_menu(html: str, page_url: str) -> Node | None:
    """The served menu as a tree of `Node(title, ref=absolute URL)`, or None."""
    soup = BeautifulSoup(html, "html.parser")
    nav = soup.select_one(MENU)
    if nav is None:
        return None
    group = nav.find("ul", class_="cmp-navigation__group")
    return Node("", None, _items(group, page_url)) if isinstance(group, Tag) else Node("")


def _items(group: Tag, page_url: str) -> list[Node]:
    out: list[Node] = []
    for li in group.find_all("li", class_="cmp-navigation__item", recursive=False):
        link = li.find("a", class_="cmp-navigation__item-link")
        title = " ".join(link.get_text(" ").split()) if isinstance(link, Tag) else ""
        if not title:
            span = li.find("span")
            title = " ".join(span.get_text(" ").split()) if isinstance(span, Tag) else ""
        href = urljoin(page_url, str(link.get("href"))) if isinstance(link, Tag) and link.get("href") else ""
        child = li.find("ul", class_="cmp-navigation__group")
        out.append(Node(title, None, _items(child, page_url) if isinstance(child, Tag) else [], ref=href))
    return out


def _main_soup(html: str) -> BeautifulSoup:
    """The page's `<main>` alone, parsed; the whole page when that finds no page path.

    Everything a page check reads -- the page path, the title, the article -- is
    inside `<main>`, and the menu around it is most of the bytes: a BusinessWorks
    6.13.0 page is ~450 KB, and parsing it whole took 0.36 s against 0.03 s for its
    `<main>`, with the same article (all 519 pages compared, 2026-11-14).
    """
    start, end = html.find("<main"), html.rfind("</main>")
    if 0 <= start < end:
        soup = BeautifulSoup(html[start:end + len("</main>")], "html.parser")
        if soup.select_one(PAGE_PATH) is not None:
            return soup
    return BeautifulSoup(html, "html.parser")


def _is_served(soup: BeautifulSoup, url: str) -> bool:
    wanted = unquote(urlsplit(url).path)
    wanted = wanted[: -len(".html")] if wanted.endswith(".html") else wanted
    main = soup.select_one(PAGE_PATH)
    served = str(main.get("data-page-path") or "") if main is not None else ""
    return bool(served) and served.endswith(wanted)


_LAST_PUBLISHED = re.compile(r"[Pp]ublished(?:\s|:|<[^>]{0,80}>){0,8}([A-Z][a-z]{2}) (\d{1,2}), (\d{4})")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def last_published(fetched_html: str) -> date | None:
    """The page's "Last published" day ("Nov 20, 2026"), or None (Phase 95)."""
    found = _LAST_PUBLISHED.search(fetched_html)
    if not found or found.group(1) not in _MONTHS:
        return None
    try:
        return date(int(found.group(3)), _MONTHS.index(found.group(1)) + 1, int(found.group(2)))
    except ValueError:
        return None


def is_page(fetched_html: str, url: str) -> bool:
    """Did the server send *this* page, not its home-page fallback?"""
    return _is_served(_main_soup(fetched_html), url)


@dataclass
class PageCheck:
    """What one published page looks like on staging."""

    key: str
    url: str
    status: str = "ok"            # ok | missing | unmatched | mismatched (another page's title) | refused
    #: Pictures staging turned away (Phase 85): not checked, not counted as broken.
    refused_images: list[str] = field(default_factory=list)
    text_percent: float = 100.0
    missing: list[str] = field(default_factory=list)
    callouts: int = 0
    broken_images: list[str] = field(default_factory=list)
    alt_dropped: list[str] = field(default_factory=list)
    #: Every `id` in the served article: where a link target must land.
    anchors: set[str] = field(default_factory=set)
    #: The served headings in order, the title first, as (text, id of the heading or
    #: of the `div.topic` holding it).
    headings: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class VersionCheck:
    url: str
    reachable: bool = False
    #: Every menu entry point was refused (Phase 85): the version was not compared.
    refused: bool = False
    menu: Comparison | None = None
    pages: dict[str, PageCheck] = field(default_factory=dict)


def check(fetcher: Fetcher, urls: list[str] | str, toc: Node, folder: Path,
          changed: set[str] | None = None) -> VersionCheck:
    """B1-B4 for one published version folder. `toc` is its `toc.yml`, keyed by repo path.

    `urls` are the entry points to try for the menu (`entry_urls`); the first one
    that is really served and carries a menu is used. `changed` (Phase 95): the
    folder-relative files changed since the last check; only those pages and
    pictures are fetched again, the rest read from the cache. None: the run's rule.
    """
    candidates = [urls] if isinstance(urls, str) else list(urls)
    result = VersionCheck(candidates[0] if candidates else "")
    menu = None
    refusals = 0
    for url in candidates:
        landing = fetcher.get(url)
        refusals += landing.refused
        if landing.ok and is_page(landing.text, url):
            menu = read_menu(landing.text, url)
            if menu is not None and menu.children:
                result.url = url
                break
            menu = None
    if menu is None:
        result.refused = bool(candidates) and refusals == len(candidates)
        return result
    result.reachable = True
    pages = pages_only(toc)
    result.menu = by_title(pages, menu)

    # A title two pages share pairs by position, and can swap them: FTL keeps "Key-Value
    # Maps" in both Administration and Development (DOCOPS-352).
    shared = Counter(" ".join(texts.words(row.title)) for row, _ in pages.walk()
                     if row.key is not None and "#" not in row.key)
    matched = result.menu.matched
    # Each page once, by its first row; checked on the fetcher's threads and kept in
    # menu order, so the findings read as a one-thread run's.
    todo: dict[str, Node] = {}
    for row, _ in pages.walk():
        if row.key is not None:
            todo.setdefault(row.key.partition("#")[0], row)

    def one(item: tuple[str, Node]) -> PageCheck:
        page, row = item
        twin = matched.get(id(row))
        href = twin.ref.partition("#")[0] if twin is not None else ""
        if not href:
            return PageCheck(page, "", status="unmatched")
        own = own_url(href, folder.name, page)
        if own and own != href and shared[" ".join(texts.words(row.title))] > 1:
            first = _page(fetcher, page, own, folder, check_title=False, changed=changed)
            if first.status == "ok":
                return first
        # At its own address the page is the right one, whatever its served title.
        checked = _page(fetcher, page, href, folder, check_title=href != own, changed=changed)
        if checked.status == "mismatched":
            retry = _page(fetcher, page, own, folder, check_title=False, changed=changed) if own else None
            checked = retry if retry is not None and retry.status == "ok" else PageCheck(page, "", status="unmatched")
        return checked

    for page, checked in zip(todo, fan_out(fetcher, one, todo.items()), strict=True):
        result.pages[page] = checked
    return result


def own_url(menu_url: str, segment: str, page: str) -> str:
    """`page` at its repo path under the version, where TIBCO serves most pages.

    Tried only when the menu's pairing led to another page (DOCOPS-352).
    """
    marker = f"/{segment}/"
    if marker not in menu_url or not page.endswith(".md"):
        return ""
    return menu_url.split(marker, 1)[0] + marker + page[: -len(".md")].lower() + ".html"


_FRONT = re.compile(r"\A---\r?\n(.*?)\r?\n---", re.DOTALL)
_FRONT_TITLE = re.compile(r"^title:[ \t]*(.+?)[ \t]*$", re.MULTILINE)
_H1 = re.compile(r"^# (.+)$", re.MULTILINE)


def page_title(markdown: str) -> str:
    """The page's title: its front matter `title:`, else its first `# ` heading."""
    front = _FRONT.match(markdown)
    found = _FRONT_TITLE.search(front.group(1)) if front else None
    if found:
        return found.group(1).strip("'\"")
    heading = _H1.search(markdown)
    return heading.group(1) if heading else ""


def same_title(served: str, expected: str) -> bool:
    """One title's words run inside the other's: "Error Messages" is served as
    "Appendix B Error Messages" (WebWorks), "Docker" as "Docker Containerization for eFTL"."""
    a, b = " ".join(texts.words(served)), " ".join(texts.words(expected))
    return not a or not b or f" {a} " in f" {b} " or f" {b} " in f" {a} "


def _page(fetcher: Fetcher, page: str, url: str, folder: Path, check_title: bool = True,
          changed: set[str] | None = None) -> PageCheck:
    out = PageCheck(page, url)
    fetched = fetcher.get(url, fresh=None if changed is None else page in changed)
    if fetched.refused:  # Phase 85: turned away, so not checked -- not "not served"
        out.status = "refused"
        return out
    if not fetched.ok:
        out.status = "missing"
        return out
    soup = _main_soup(fetched.text)  # parsed once, for the check and the article
    if not _is_served(soup, url):
        out.status = "missing"
        return out
    article = soup.select_one(ARTICLE)
    local_path = folder / PurePosixPath(page)
    try:
        local_md = local_path.read_text(encoding="utf-8")
    except OSError:
        local_md = ""
    if article is None:
        out.status = "missing"
        return out
    title = soup.select_one(TITLE)
    # The menu is matched by title; where staging leaves pages out of it the pairing
    # can slip and land on another page (DOCOPS-352, FTL 7.1.0). Not compared then.
    expected = page_title(local_md)
    if check_title and title is not None and not same_title(title.get_text(" "), expected):
        out.status = "mismatched"
        return out

    out.callouts = len(article.select('[data-attr-keyref^="!"]'))
    out.anchors = {str(tag.get("id")) for tag in article.find_all(id=True)}
    # The page title is rendered above the article, outside it; the Markdown's
    # `# Title` is page text all the same.
    heading = [" ".join(title.get_text(" ").split())] if title is not None else []
    out.headings = [(heading[0], "")] if heading else []
    for tag in article.find_all(_HEADINGS):
        holder = tag if tag.get("id") else tag.find_parent("div", class_="topic", id=True)
        out.headings.append((" ".join(tag.get_text(" ").split()), str(holder.get("id")) if holder else ""))
    served = texts.Text([*heading, *texts.html_blocks(BeautifulSoup(str(article), "html.parser"))])
    cover = texts.coverage(texts.markdown_text(local_md), served)
    out.text_percent, out.missing = cover.percent, cover.missing

    local = pictures.markdown_images(local_md, local_path)
    marker = f"/{folder.parent.name}/{folder.name}/"  # .../{doc-class}/{segment}/
    served_by_rel: dict[str, Tag] = {}
    for img in article.find_all("img"):
        path = unquote(urlsplit(str(img.get("src") or "")).path)
        if marker in path:
            served_by_rel[path.split(marker, 1)[1]] = img
    for picture in local.pictures:
        if picture.path is None:
            continue
        try:
            rel = picture.path.relative_to(folder.resolve()).as_posix()
        except ValueError:
            continue
        img = served_by_rel.get(rel)
        if img is None:
            out.broken_images.append(f"{rel}: not on the served page")
            continue
        got = fetcher.get(urljoin(url, str(img.get("src"))),
                          fresh=None if changed is None else rel in changed)
        if got.refused:
            out.refused_images.append(f"{rel}: HTTP {got.status}")
        elif not got.ok:
            out.broken_images.append(f"{rel}: HTTP {got.status}")
        elif picture.sha and hashlib.sha256(got.body).hexdigest() != picture.sha:
            out.broken_images.append(f"{rel}: served bytes differ from the repo")
        if picture.alt.strip() and not str(img.get("alt") or "").strip():
            out.alt_dropped.append(rel)
    return out
