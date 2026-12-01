"""Write the redirect test combinations as a sheet-ready CSV (one row per combination).

    python scratch/redirect_combinations_sheet.py
Reads reports/redirects/redirect-check-2026-11-20.csv for results and one example address per row.
"""
import collections
import csv
from pathlib import Path

RES = Path("reports/redirects/redirect-check-2026-11-20.csv")
OUT = Path("reports/redirects/test-combinations-2026-11-24-v2.csv")

MAP = "NEW/<cc>/<ll>/<slug>/online-help/<seg>/<page>.html#anchor"
HOME = "NEW/<cc>/<ll>/<slug>/online-help/<seg>.html"
PROD = "NEW/<cc>/<ll>/<slug>.html"
EXACT = {"S11", "N1", "N5"}  # case names that prefix each other: match exactly

# id, group, combination, (scenario, case) in the run or None, address syntax, expected, expected syntax,
# main reason for failures, retest after, notes
ROWS = [
    ("P01", "Pages", "Version landing page", ("S1", "version landing page"),
     "OLD/pub/<p>/<v>/doc/html/<landing>  (<landing> = Default.htm, index.htm or index.html, as in the downloaded bundle: reports/redirects/landing-files-2026-11-24.csv)", "Version home", HOME,
     "Shortened plug-in folders not on staging yet", "Release 2 merge",
     "Patterns 6.1.0 and SWIFT 5.25.0 were tried as /doc/html/Default.htm, but their old site uses "
     "/doc/<sub>/html/ (see P01b): retest with the right form"),
    ("P01b", "Pages", "Version landing page, product subfolder (older BW plug-ins, BusinessConnect)", None,
     "OLD/pub/<p>/<v>/doc/<sub>/html/<landing>  (<sub> usually = <p>; exceptions: bc->bcis/bcgs, bcedi->tibedi, "
     "bcedihed->tibhipaa, bwpluginsiebel->adsbl, bwmi 1.4.0->mi, bwpluginb2b->bwpluginedi, bctcm 6.1.0 also webclient)",
     "Version home", HOME, "", "",
     "49 TIBCO versions use this form; none of their maps has a landing row, so it relies on the site fallback. "
     "List: reports/redirects/subfolder-form-2026-11-24.csv"),
    ("P02b", "Pages", "Topic, product subfolder form", None,
     "OLD/pub/<p>/<v>/doc/<sub>/html/<topic>.htm", "Mapped page", MAP, "", "",
     "Map rows exist in this form (e.g. Patterns 6.1.0: 64 rows)"),
    ("P02", "Pages", "Topic, plain path", ("S2", "topic, plain path"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm", "Mapped page", MAP,
     "ibi not redirected; translated help wrong page; shortened folder", "Site fix",
     "EMS tibemsmsgtype landed on tibemsmsgenum#tibemsmsgtype: expectation likely out of date"),
    ("P03", "Pages", "Topic inside a # link", ("S3", "topic in a # link (browser)"),
     "OLD/pub/<p>/<v>/doc/html/Default.htm#<topic>.htm?TocPath=_____1", "Mapped page", MAP,
     "Shortened folders; ibi FOCUS not redirected; ja-jp wrong page", "Release 2 merge + site fix", ""),
    ("P04", "Pages", "Topic, Flare source", ("S4", "help format: flare"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm", "Mapped page", MAP, "Streaming map in old list format", "Release 2 merge", ""),
    ("P05", "Pages", "Topic, FrameMaker (WebWorks) source", ("S4", "help format: webworks"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm", "Mapped page", MAP, "BW 5.15.x pages stop on service page", "Site fix", ""),
    ("P06", "Pages", "Topic, SDL DITA source", ("S4", "help format: dita"),
     "OLD/pub/<p>/<v>/doc/html/GUID-<guid>.html", "Mapped page", MAP, "DITA GUID pages stop on service page", "Site fix", ""),
    ("P07", "Pages", "Topic, DocBook / other source", ("S4", "help format: docbook"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.html", "Mapped page", MAP, "Streaming map in old list format", "Release 2 merge", ""),
    ("P08", "Files", "PDF or text file", ("S5", "PDF or text file"),
     "OLD/pub/<p>/<v>/doc/pdf/<file>.pdf or .../<name>_readme.txt", "Same file on the new site",
     "NEW/content/dam/<bu>/<cc>/<ll>/<slug>/user-guides/<seg>/<file>.pdf", "ibi PDF not redirected", "Site fix", ""),
    ("P09", "Files", "PDF with ?id=", ("S5", "PDF with ?id="),
     "OLD/pub/<p>/<v>/doc/pdf/<file>.pdf?id=4", "Same file", "NEW/content/dam/.../<file>.pdf", "", "", ""),
    ("P10", "Variants", "/emp/ instead of /pub/", ("S6", "/emp/ instead of /pub/"),
     "OLD/emp/<p>/<v>/doc/html/<topic>.htm", "Mapped page", MAP,
     "Version home (TIBCO) or not redirected (ibi)", "Site fix", ""),
    ("P11", "Variants", "/dyno/ instead of /pub/", ("S6", "/dyno/ instead of /pub/"),
     "OLD/dyno/<p>/<v>/doc/html/<topic>.htm", "Mapped page", MAP, "Goes to version home", "Site fix", ""),
    ("P12", "Variants", "Upper case DOC/HTML", ("S14", "upper case"),
     "OLD/pub/<p>/<v>/DOC/HTML/<topic>.htm", "Mapped page", MAP, "Goes to version home", "Site fix", ""),
    ("P13", "Variants", "Trailing /", ("S14", "trailing /"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm/", "Mapped page", MAP, "Goes to version home", "Site fix", ""),
    ("P14", "Variants", "Extra ?parameters", ("S14", "extra ? parameters"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm?utm_source=x&b=1", "Mapped page", MAP, "Not redirected on ibi site", "Site fix", ""),
    ("P15", "Names", "Product folder shortened to 50 characters", ("S7", "product folder shortened to 50 characters"),
     "OLD/pub/<p>/<v>/doc/html/<topic>.htm", "Mapped page under the short folder", MAP,
     "Short names only on content-fix", "Release 2 merge", ""),
    ("P16", "Names", "Old product code with _", ("S8", "old product name with _"),
     "OLD/pub/activematrix_businessworks/<v>/doc/html/<topic>.htm", "Mapped page", MAP,
     "BW 5.15.0 page stops on service page", "Site fix", ""),
    ("P17", "Pages", "Real old page with no redirect row", ("S9", "old page with no map row"),
     "OLD/pub/<p>/<v>/doc/html/<unmapped-topic>.htm", "Version home", HOME,
     "Stops on service page (renamed plug-ins)", "Release 2 merge", ""),
    ("P18", "Pages", "API reference", ("S10", "API reference (doc/api)"),
     "OLD/pub/<p>/<v>/doc/api/index.html", "Any working page", "(any page on the new site)",
     "Service page or not redirected", "Decide expected target", ""),
    ("P19", "Products", "Old product page, new name", ("S11", "old product page"),
     "OLD/products/<slug>", "Product page", PROD, "Rule not built (404)", "Site rule", ""),
    ("P20", "Products", "Old product page, old short name", ("S11", "old product page, old short name"),
     "OLD/products/<p>", "Product page", PROD, "Rule not built (404)", "Site rule", ""),
    ("P21", "ibi", "ibi help on the ibi site", ("S12", "ibi help on stg-docs.ibi.com"),
     "OLD/pub/wf-*/<v>/doc/html/en-us/<topic>.htm", "Mapped page on the ibi site", MAP,
     "Some ibi pages not redirected", "Site fix", ""),
    ("P22", "ibi", "Translated help (de-de, es-es, fr-fr, ja-jp)", ("S12", "translated help"),
     "OLD/pub/<p>/<v>/doc/html/<ll>-<cc>/<topic>.htm", "Mapped page under /<cc>/<ll>/",
     "NEW/<cc>/<ll>/<slug>/online-help/<seg>/<page>.html", "Wrong page (installation-win) or not redirected", "Site fix", ""),
    ("P23", "Products", "Version not on the new site", ("S13", "version not on the new site"),
     "OLD/pub/<p>/<old-v>/doc/html/Default.htm", "Product page", PROD, "Rule not built (service page)", "Site rule", ""),
    ("P24", "Go", "Go URL", ("S15", "Go URL"),
     "OLD/go/<p>/<v>/doc/html", "Where it used to point (version home or mapped page)", HOME,
     "6 of 8 stop on service page", "Release 2 merge + site rule", "Includes 2 'latest' Go URLs"),
    ("P25", "Go", "Go URL, latest", None,
     "OLD/go/<p>/latest/doc/html", "Newest version of the product", HOME + " (newest <seg>)", "", "", "Counted under P24"),
    ("P26", "UAT", "UAT sheet rows", ("SHEET", "sheet row"),
     "As written in the UAT sheet", "As written in the sheet", "",
     "Control Plane 1.22.0, Streaming, /products/ pages", "Release 2 merge + site rule",
     "Row 19 landed on the exact topic: should be pass"),
    ("H01", "Help (Flare)", "New form with /content/", ("CSH", "new form /content/<bu>/..."),
     "NEW/content/<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=<id>", "Mapped page for the ID", MAP,
     "Works only for Flogo and WebFOCUS 9.3.1 en; others go to site home", "Release 2 merge + site fix",
     "Control Plane 1.17.0 and BCCE 1.7.0 unexplained"),
    ("H02", "Help (Flare)", "New form, short", ("CSH", "new form /<bu>/..."),
     "NEW/<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=<id>", "Mapped page for the ID", MAP,
     "Same as H01", "Release 2 merge + site fix", ""),
    ("H03", "Help (Flare)", "Old form Default.htm#cshid=", ("CSH", "old address Default.htm#cshid="),
     "OLD/pub/<p>/<v>/doc/html/Default.htm#cshid=<id>", "Mapped page for the ID", MAP,
     "Plug-ins stop on service page; BCCE to version home", "Release 2 merge + site fix", ""),
    ("H05", "Help (Flare)", "Go URL with ID", ("CSH", "Go URL #cshid="),
     "OLD/go/<p>/<v>/doc/html#cshid=<id>", "Mapped page for the ID", MAP,
     "Plug-ins stop on service page", "Release 2 merge + site fix", ""),
    ("H06", "Help (Flare)", "Unknown ID", ("CSH-N", "unknown identifier"),
     "NEW/<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=no-such-id-x", "Version home", HOME,
     "Goes to site home", "Site fix", ""),
    ("H07", "Help (Flare)", "Empty ID", ("CSH-N", "empty cshid"),
     "NEW/<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=", "Version home", HOME, "Goes to site home", "Site fix", ""),
    ("H08", "Help (FrameMaker)", "New forms (both)", None,
     "NEW/[content/]<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=<id>", "Mapped page for the ID", MAP, "", "",
     "Products: reports/csh-dita-webworks-2026-11-24.csv. BC Services Plug-in 6.3.0 tried under H01/H02 (0 of 6)"),
    ("H09", "Help (FrameMaker)", "Old WebWorks help call", None,
     "OLD/pub/<p>/<v>/doc/html/wwhelp/wwhimpl/js/html/wwhelp.htm#context=<book>&topic=<id>",
     "Mapped page for the ID", MAP, "", "", "Same ID can repeat across books; confirm form on old site"),
    ("H10", "Help (FrameMaker)", "Old WebWorks topic link", None,
     "OLD/pub/<p>/<v>/doc/html/wwhelp/wwhimpl/js/html/wwhelp.htm#href=<book>/<topic>.html",
     "Mapped page for the topic", MAP, "", "", ""),
    ("H11", "Help (FrameMaker)", "WebWorks with no topic", None,
     "OLD/pub/<p>/<v>/doc/html/wwhelp/wwhimpl/js/html/wwhelp.htm", "Version home", HOME, "", "", ""),
    ("H12", "Help (SDL DITA)", "New forms (both)", None,
     "NEW/[content/]<bu>/<cc>/<ll>/<slug>/online-help/<seg>/csh#cshid=<id>", "Mapped page for the ID", MAP, "", "", ""),
    ("H13", "Help (SDL DITA)", "Old DITA help call", None,
     "(to confirm on the old site)", "Mapped page for the ID", MAP, "", "", "Old form still to be read"),
    ("N01", "Errors", "Product that never existed", ("N1", "product that never existed"),
     "OLD/pub/no-such-product-x/1.0.0/doc/html/Default.htm", "Not found (404)", "404",
     "Service page answers 200", "Decide scoring", "Scored wrong page; the same page is scored not found for N03"),
    ("N02", "Errors", "Product page that never existed", ("N1", "product that never existed, /products/"),
     "OLD/products/no-such-product-x", "Not found (404)", "404", "", "", ""),
    ("N03", "Errors", "Version that never existed", ("N2", "version that never existed"),
     "OLD/pub/<p>/9.9.9/doc/html/Default.htm", "Product page", PROD, "Rule not built (service page)", "Site rule", ""),
    ("N04", "Errors", "Page that never existed", ("N3", "page that never existed"),
     "OLD/pub/<p>/<v>/doc/html/no-such-page-x.htm", "Version home", HOME, "", "", ""),
    ("N05", "Errors", "Real page under another version", ("N4", "real page under another version's folder"),
     "OLD/pub/<p>/<other-v>/doc/html/<topic>.htm", "That version's home", HOME, "", "Check expectation",
     "wf-as 9.3.0 expected jp/ja home: likely wrong expectation"),
    ("N06", "Errors", "ibi address on the TIBCO site", ("N5", "ibi address on the TIBCO site"),
     "stg-docs.tibco.com/pub/wf-*/<v>/doc/html/...", "Right page, version home or not found", MAP,
     "Not redirected (stays on TIBCO site)", "Site fix", ""),
    ("N07", "Errors", "TIBCO address on the ibi site", ("N5", "TIBCO address on the ibi site"),
     "stg-docs.ibi.com/pub/<tibco-p>/<v>/doc/html/...", "Right page, version home or not found", MAP, "", "", ""),
    ("N08", "Security", "Leaving the site: ?url=", ("N6", "?url= to another site"),
     "OLD/pub/<p>/<v>/doc/html/Default.htm?url=https://example.com", "Stays on the docs site", "(docs site)", "", "", ""),
    ("N09", "Security", "Leaving the site: ?redirect=", ("N6", "?redirect= to another site"),
     ".../Default.htm?redirect=https://example.com/x", "Stays on the docs site", "(docs site)", "", "", ""),
    ("N10", "Security", "Leaving the site: // at start", ("N6", "// at the start of the path"),
     "NEW//example.com/", "Stays on the docs site", "(docs site)", "", "", ""),
    ("N11", "Security", "Leaving the site: encoded //", ("N6", "encoded // at the start"),
     "NEW/%2F%2Fexample.com", "Stays on the docs site", "(docs site)", "", "", ""),
    ("N12", "Security", "Leaving the site: encoded // in /pub/", ("N6", "encoded // in /pub/"),
     "NEW/pub/%2F%2Fexample.com", "Stays on the docs site", "(docs site)", "", "", ""),
    ("N13", "Security", "Malformed: ../ in path", ("N7", "../ in the path"),
     "OLD/pub/<p>/<v>/doc/html/../../../../etc/passwd", "Error (400/404/414) or safe redirect", "(error or docs site)", "", "", ""),
    ("N14", "Security", "Malformed: encoded %2e%2e", ("N7", "encoded %2e%2e"),
     ".../doc/html/%2e%2e/%2e%2e/%2e%2e/etc/passwd", "Error or safe redirect", "(error or docs site)", "", "", ""),
    ("N15", "Security", "Malformed: double //", ("N7", "double //"),
     "OLD/pub/<p>/<v>/doc//html//Default.htm", "Error or safe redirect", "(error or docs site)", "", "", ""),
    ("N16", "Security", "Malformed: very long address", ("N7", "very long address"),
     ".../doc/html/<3000 characters>.htm", "Error or safe redirect", "(error or docs site)", "", "", ""),
    ("N17", "Security", "Malformed: odd characters", ("N7", "odd characters"),
     ".../doc/html/<script>x</script>.htm", "Error or safe redirect", "(error or docs site)", "", "", ""),
    ("N18", "Security", "Malformed: empty product", ("N7", "empty product"),
     "OLD/pub//1.0.0/doc/html/Default.htm", "Error or safe redirect", "(error or docs site)", "", "", ""),
]


def matches(x: dict, key: tuple[str, str]) -> bool:
    scen, case = key
    if x["scenario"] != scen:
        return False
    return x["case"] == case if scen in EXACT else x["case"].startswith(case)


def main() -> None:
    res = list(csv.DictReader(RES.open(encoding="utf-8")))
    with OUT.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["ID", "Group", "Combination", "Address syntax", "Example tried (20-21 Nov)", "Expected result",
                    "Expected address syntax", "Passed", "Tried", "Results (20-21 Nov)", "Main reason for failures",
                    "Retest after", "Status", "Owner", "Notes"])
        for rid, grp, comb, key, syn, exp, esyn, why, retest, note in ROWS:
            hits = [x for x in res if key and matches(x, key)]
            cnt = collections.Counter(x["result"] for x in hits)
            passed = cnt.get("pass", 0)
            status = "Not tested" if not hits else ("Pass" if passed == len(hits) else ("Partly" if passed else "Fail"))
            w.writerow([rid, grp, comb, syn, hits[0]["try_url"] if hits else "", exp, esyn,
                        passed if hits else "", len(hits) or "",
                        ", ".join(f"{k} {v}" for k, v in cnt.most_common()), why if passed < len(hits) else "",
                        retest if passed < len(hits) else "", status, "", note])
    print(OUT, len(ROWS), "rows")


if __name__ == "__main__":
    main()
