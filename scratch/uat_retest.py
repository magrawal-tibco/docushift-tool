"""Retest the UAT rows Digital Platform marked Completed, in a headless browser (read-only).

    .venv/Scripts/python.exe scratch/uat_retest.py      # prints one block of facts per row

Each check opens the row's staging page after its scripts ran and reports what the row is
about; the verdict is written by hand into reports/uat-retest-<date>.csv.
"""
import sys
import time

from playwright.sync_api import sync_playwright

T, I = "https://stg-docs.tibco.com", "https://stg-docs.ibi.com"
EMS = f"{T}/us/en/tibco-enterprise-message-service/online-help/10-5-1"
WFC = f"{I}/us/en/ibi-webfocus-client/online-help/{{v}}/installation-and-configuration-for-windows/ibi-webfocus-installation-requirements.html"
INST = f"{I}/us/en/ibi-webfocus-installer/online-help/9-3-5"

ARTICLE = """() => { const a = document.querySelector('.topic-renderer__content, article, main');
  return a ? a.innerText.trim().length : -1 }"""
ANCHOR = """f => { const e = document.getElementById(f) || document.getElementsByName(f)[0];
  if (!e) return 'no element';
  const h = e.matches('h1,h2,h3,h4,h5,h6') ? e : (e.querySelector('h1,h2,h3,h4,h5,h6') || e);
  const top = Math.round(e.getBoundingClientRect().top);
  return 'found: ' + h.innerText.trim().slice(0, 80) + ' (top ' + top + 'px, scrollY ' + Math.round(scrollY) + ')' }"""

ANCHORS = {
    "T14": (f"{EMS}/user-guide/jaas-authentication-modules/using-multiple-jaas-modules.html",
            "example-one-authentication-is-sufficient"),
    "T15": (f"{EMS}/user-guide/rest-proxy/configuration-reference/options/ems-options/ems-server-group-options.html",
            "emsserver_groupsserverstlsmonitor_tlscertificate_authoritycertificate"),
    "T16": (f"{EMS}/c-and-cobol-reference/ibm-z-os-and-ibm-i/ibm-ebcdic-platform-calls.html", "ibm-zos-functions"),
    "T17": (f"{T}/us/en/tibco-adapter-for-files-ibm-i/online-help/5-0-1/appx02-6-1/appx02-6-4.html", "sxf9000--sxf9999"),
    "T18": (f"{T}/us/en/tibco-foresight-connect-with-fhir/online-help/1-0-1/installation.html", "installation-1"),
    "T19": (f"{T}/us/en/tibco-ftl-enterprise-edition/online-help/7-3-0/administration/ftl-server-web-api/"
            "status-objects/persistence-status-objects.html", "get-persistenceclustersclus_nameservers"),
}


def main() -> None:
    with sync_playwright() as p:
        chrome = None
        for channel in ("chrome", "msedge"):
            try:
                chrome = p.chromium.launch(channel=channel, headless=True)
                break
            except Exception:  # noqa: BLE001
                continue
        if chrome is None:
            sys.exit("no browser")

        def open_(url: str):
            ctx = chrome.new_context(viewport={"width": 1400, "height": 900})
            page = ctx.new_page()
            resp = page.goto(url, wait_until="load", timeout=60000)
            try:
                page.wait_for_load_state("networkidle", timeout=15000)
            except Exception:  # noqa: BLE001
                pass
            page.wait_for_timeout(2500)
            time.sleep(1)
            return ctx, page, (resp.status if resp else 0)

        def say(row: str, *facts) -> None:
            print(f"== {row}")
            for f in facts:
                print("   ", f)

        # Landing pages: cards, trademarks, Platform text, licences.
        ctx, page, st = open_(f"{T}/")
        links = page.eval_on_selector_all("a", "as => as.map(a => [a.innerText.trim().slice(0,60), a.href])")
        text = page.inner_text("body")
        say("T11 cards", f"HTTP {st}", *[f"{t!r} -> {h}" for t, h in links if any(
            k in (t + h).lower() for k in ("ibi", "spotfire"))][:12])
        import re
        say("T46 trademark", "no space after ®: " + (", ".join(sorted(set(re.findall(r"\S*®[A-Za-z]\S*", text)))[:10]) or "none"))
        i = text.find("Platform")
        say("T43 Platform text", repr(text[max(0, i - 300):i + 700]))
        az = [h for t, h in links if "a-z" in (t + h).lower() or "products" in t.lower()][:3]
        say("T44 A-Z links", *az)
        ctx.close()
        for url in az[:1]:
            ctx, page, st = open_(url)
            items = page.eval_on_selector_all("a", "as => as.map(a => a.innerText.trim()).filter(t => t)")
            tib = [t for t in items if t.upper().startswith("TIBCO")]
            say("T44 A-Z", f"HTTP {st} {url}", f"{len(items)} links, {len(tib)} starting with TIBCO",
                "first 15: " + " | ".join(items[:15]))
            ctx.close()

        ctx, page, st = open_(f"{I}/")
        text = page.inner_text("body")
        say("I16 trademark", "no space after ®: " + (", ".join(sorted(set(re.findall(r"\S*®[A-Za-z]\S*", text)))[:10]) or "none"))
        say("I17/I18/I19 ibi landing", f"HTTP {st}", f"'TIBCO Platform' on page: {'TIBCO Platform' in text}",
            f"'License' mentions: {[text[max(0, m.start() - 80):m.start() + 160] for m in re.finditer('Licens', text)][:4]}")
        ctx.close()

        # Breadcrumb.
        ctx, page, st = open_(f"{EMS}/user-guide/overview/jakarta-messaging-overview.html")
        crumb = page.eval_on_selector_all("[class*=breadcrumb] a, [class*=breadcrumb] li",
                                          "es => es.map(e => e.innerText.trim()).filter(t => t)")
        say("T8 breadcrumb", f"HTTP {st}", " > ".join(dict.fromkeys(crumb)))
        ctx.close()

        # Anchors, after the page script.
        for row, (url, frag) in ANCHORS.items():
            ctx, page, st = open_(f"{url}#{frag}")
            say(f"{row} anchor #{frag}", f"HTTP {st}", page.evaluate(ANCHOR, frag), f"final {page.url}")
            ctx.close()

        # Cross-reference links to the author site.
        ctx, page, st = open_(f"{T}/us/en/tibco-activematrix-businessworks/online-help/6-13-0/tibco-activematrix-businessworks.html")
        hrefs = page.eval_on_selector_all("a", "as => as.map(a => a.href)")
        bad = [h for h in hrefs if "author" in h or "/editor.html" in h or "/content/tibco" in h]
        say("T33/I9 xref", f"HTTP {st}", f"{len(hrefs)} links, {len(bad)} to author or /content/", *bad[:5])
        ctx.close()

        # Empty pages.
        for row, url in [("T47 EDISIM", f"{T}/us/en/tibco-foresight-edisim/online-help/6-21-0/installation.html"),
                         ("I11 Installer 9.3.5", f"{INST}/ibi-webfocus-installer.html"),
                         ("I11 Installer 9.3.5", f"{INST}/ibi-webfocus-integrated-installation/configuring-webfocus-help.html"),
                         ("I11 Installer 9.3.5", f"{INST}/ibi-webfocus-integrated-installation/ibi-webfocus-integrated-installation/installing-ibi-webfocus-integrated-installation.html"),
                         ("I11 Client 9.3.0", WFC.format(v="9-3-0")),
                         ("I11 Client 9.3.1", WFC.format(v="9-3-1")),
                         ("I11 Client 9.3.8", WFC.format(v="9-3-8"))]:
            ctx, page, st = open_(url)
            say(row, f"HTTP {st} {url}", f"article text: {page.evaluate(ARTICLE)} characters")
            ctx.close()

        # Pictures.
        ctx, page, st = open_(f"{I}/us/en/ibi-webfocus-app-studio/online-help/9-3-8/ibi-webfocus-app-studio/"
                              "installation-and-configuration/app-studio-installation/configuring-ibi-webfocus-app-studio-help.html")
        imgs = page.eval_on_selector_all(".topic-renderer__content img, main img",
                                         "is => is.map(i => [i.getAttribute('src'), i.naturalWidth])")
        say("I13 pictures", f"HTTP {st}", f"{len(imgs)} pictures, {sum(1 for _, w in imgs if w > 0)} loaded",
            f"DAM paths: {sum(1 for s, _ in imgs if s and '/content/dam/' in s)}", *[f"{s} ({w}px)" for s, w in imgs[:4]])
        ctx.close()

        # GitHub edit / commit tool.
        ctx, page, st = open_(f"{EMS}/user-guide/interoperation-with-apache-pulsar.html")
        tool = page.eval_on_selector_all("a, button", "es => es.map(e => (e.innerText || e.title || '').trim() + ' ' + (e.href || '')).filter(t => /edit|github|commit/i.test(t))")
        say("T2/T3 edit tool", f"HTTP {st}", *tool[:6] or ["no edit/GitHub control on the public page"])
        ctx.close()
        chrome.close()


if __name__ == "__main__":
    main()
