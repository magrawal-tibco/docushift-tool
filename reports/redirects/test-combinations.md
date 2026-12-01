# Redirect test: combinations and expected results

Taken from the test script (`scratch/redirect_check.py`) as run on 20–21 Nov 2026.

## Placeholders

| Placeholder | Meaning | Example |
|---|---|---|
| `OLD` | Old site | `https://docs.tibco.com` |
| `NEW` | New site; staging during testing | `https://stg-docs.tibco.com`, `https://stg-docs.ibi.com` |
| `<p>` | Old product code | `bwsp`, `wf-wf`, `rendezvous` |
| `<v>` | Version, dotted | `6.2.0` |
| `<slug>` | New product folder | `tibco-bw-plugin-sftp` |
| `<cc>/<ll>` | Country/language | `us/en`, `de/de`, `jp/ja`, `es/es` |
| `<class>` | Document class | `online-help` |
| `<seg>` | Version, dashed | `6-2-0` |
| `<bu>` | Business unit | `tibco`, `ibi` |
| `<topic>` | Old page path | `admin-guide/Logging.htm` |
| `<page>` | New page path from the redirect map | `administration-guide/.../general-information.html#logging` |
| `<id>` | Help-button ID | `bw_sftp_bw_sftp_get` |

## Landing points

| Name | Address |
|---|---|
| Mapped page | `NEW/<cc>/<ll>/<slug>/<class>/<seg>/<page>` (with `#anchor` if the map has one) |
| Version home | `NEW/<cc>/<ll>/<slug>/<class>/<seg>.html` |
| Product page | `NEW/<cc>/<ll>/<slug>.html` |
| Service page (no match) | `NEW/bin/tibco-legacy-url?oldpath=…`; scored as "not found" |
| PDF | `NEW/content/dam/<bu>/<cc>/<ll>/<slug>/user-guides/<seg>/<file>.pdf` |

## Combinations

| ID | Combination | Address tried | Expected |
|---|---|---|---|
| S1 | Version landing page | `OLD/pub/<p>/<v>/doc/html/<landing>`, where `<landing>` is `Default.htm`, `index.htm` or `index.html` as in the downloaded bundle (`landing-files-2026-11-24.csv`) | Version home |
| S1b | Version landing page, product subfolder (older BW plug-ins, BusinessConnect; 49 versions, `subfolder-form-2026-11-24.csv`) | `OLD/pub/<p>/<v>/doc/<sub>/html/<landing>` | Version home |
| S2b | Topic, product subfolder | `OLD/pub/<p>/<v>/doc/<sub>/html/<topic>.htm` | Mapped page |
| S2 | Topic, plain path | `OLD/pub/<p>/<v>/doc/html/<topic>.htm` | Mapped page |
| S3 | Topic inside a # link | `OLD/pub/<p>/<v>/doc/html/Default.htm#<topic>.htm?TocPath=_____1` | Mapped page |
| S4 | Topic from each source tool (Flare, WebWorks, DITA, DocBook, other) | Same as S2 | Mapped page |
| S5 | PDF or text file | `OLD/pub/<p>/<v>/doc/pdf/<file>.pdf`, `…_readme.txt` | Same file on the new site |
| S5 | PDF with `?id=` | `…/<file>.pdf?id=4` | Same file |
| S6 | `/emp/` instead of `/pub/` | `OLD/emp/<p>/<v>/doc/html/<topic>.htm` | Mapped page |
| S6 | `/dyno/` instead of `/pub/` | `OLD/dyno/<p>/<v>/doc/html/<topic>.htm` | Mapped page |
| S7 | Product with a shortened folder name | `OLD/pub/<p>/<v>/doc/html/<topic>.htm` | Mapped page under the short folder |
| S8 | Old product code with `_` | `OLD/pub/activematrix_businessworks/<v>/doc/html/<topic>.htm` | Mapped page |
| S9 | Real old page with no redirect row | `OLD/pub/<p>/<v>/doc/html/<unmapped-topic>.htm` | Version home |
| S10 | API reference | `OLD/pub/<p>/<v>/doc/api/index.html` | Any working page |
| S11 | Old product page | `OLD/products/<slug>` and `OLD/products/<p>` | Product page |
| S12 | ibi help | `OLD/pub/wf-*/<v>/doc/html/en-us/<topic>.htm` on the ibi site | Mapped page on the ibi site |
| S12 | Translated help | `OLD/pub/<p>/<v>/doc/html/<ll>-<cc>/<topic>.htm` | Mapped page under `/<cc>/<ll>/` |
| S13 | Version not on the new site | `OLD/pub/<p>/<old-v>/doc/html/Default.htm` | Product page |
| S14 | Upper case | `OLD/pub/<p>/<v>/DOC/HTML/<topic>.htm` | Mapped page |
| S14 | Trailing `/` | `OLD/pub/<p>/<v>/doc/html/<topic>.htm/` | Mapped page |
| S14 | Extra parameters | `…/<topic>.htm?utm_source=x&b=1` | Mapped page |
| S15 | Go URL | `OLD/go/<p>/<v>/doc/html` | What the Go URL used to point at (version home or mapped page) |
| S15 | Go URL, latest | `OLD/go/<p>/latest/doc/html` | Newest version of the product |
| SHEET | UAT sheet rows | As written in the UAT sheet | As written in the sheet |

## Help buttons (only Flare built so far)

| ID | Form | Address tried | Expected |
|---|---|---|---|
| CSH | New form, `/content/` | `NEW/content/<bu>/<cc>/<ll>/<slug>/<class>/<seg>/csh#cshid=<id>` | Mapped page for `<id>` |
| CSH | New form, short | `NEW/<bu>/<cc>/<ll>/<slug>/<class>/<seg>/csh#cshid=<id>` | Mapped page for `<id>` |
| CSH | Old Flare form | `OLD/pub/<p>/<v>/doc/html/Default.htm#cshid=<id>` | Mapped page for `<id>` |
| CSH | Go URL with ID | `OLD/go/<p>/<v>/doc/html#cshid=<id>` | Mapped page for `<id>` |
| CSH-N | Unknown ID | `NEW/<bu>/…/<seg>/csh#cshid=no-such-id-x` | Version home |
| CSH-N | Empty ID | `NEW/<bu>/…/<seg>/csh#cshid=` | Version home |

### Not tested yet: FrameMaker (WebWorks) and SDL DITA

The list of products is in `reports/csh-dita-webworks-2026-11-24.csv`.

| Form | Address to try | Expected |
|---|---|---|
| New form (both variants) | As above, `…/csh#cshid=<id>` | Mapped page for `<id>` |
| Old WebWorks help call | `OLD/pub/<p>/<v>/doc/html/wwhelp/wwhimpl/js/html/wwhelp.htm#context=<book>&topic=<id>` | Mapped page for `<id>` (the ID can repeat across books) |
| Old WebWorks topic link | `OLD/pub/<p>/<v>/doc/html/wwhelp/wwhimpl/js/html/wwhelp.htm#href=<book>/<topic>.html` | Mapped page for `<topic>` |
| WebWorks without a topic | `…/wwhelp.htm` | Version home |
| Old DITA help call | Form still to be read from the old site (DITA help-file entries) | Mapped page for `<id>` |

## Error cases

| ID | Combination | Address tried | Expected |
|---|---|---|---|
| N1 | Product that never existed | `OLD/pub/no-such-product-x/1.0.0/doc/html/Default.htm` | Not found (404)* |
| N1 | Same, product page | `OLD/products/no-such-product-x` | Not found (404) |
| N2 | Version that never existed | `OLD/pub/<p>/9.9.9/doc/html/Default.htm` | Product page |
| N3 | Page that never existed | `OLD/pub/<p>/<v>/doc/html/no-such-page-x.htm` | Version home |
| N4 | Real page under another version | `OLD/pub/<p>/<other-v>/doc/html/<topic>.htm` | Version home of `<other-v>` |
| N5 | ibi address on the TIBCO site | `stg-docs.tibco.com/pub/wf-*/…` | Mapped page, version home or not found; never a wrong page |
| N5 | TIBCO address on the ibi site | `stg-docs.ibi.com/pub/<tibco-p>/…` | Same |
| N6 | Leaving the site | `…?url=https://example.com`, `…?redirect=…`, `NEW//example.com/`, `NEW/%2F%2Fexample.com`, `NEW/pub/%2F%2Fexample.com` | Stays on the docs site |
| N7 | Malformed address | `../` in path, `%2e%2e`, double `//`, 3000-character name, `<script>` in name, empty product | Error (400/404/414) or a safe redirect on the site; never a server error or another site |

\* Staging sends a made-up product to the service page (answer 200). The test scores that as "wrong page", but it scores a made-up version on the same page as "not found". One of these needs to change so they match.
