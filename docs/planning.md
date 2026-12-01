# DocuShift Master Planning & Roadmap

> **Document Status:** Active Roadmap
> **Last Updated:** 2026-10-06
> **Target:** Multi-Stage Documentation Migration Pipeline (TIBCO & IBI -> AEM)

**This file holds open work only.** A phase is written here in full while it is planned
or being built. When it is done, its whole section moves verbatim to
`docs/history/phases/phase-NN.md` and leaves one row in the [index](#finished-phases).
A reference such as "planning.md Phase 22" or "planning.md §7.4" (a Phase 7 subsection)
resolves through that index. The one exception is **§7.5, the findings register**, which is a living
table and stays [here](#75-the-findings-register-living).

---

## 1. Active Phases

### Phase 40: The Download Is Named for the Version, Not the Product — **Built, 2026-10-05; network steps pending**

**Why.** Converting FOCUS on 2026-10-05, 9.1.0 and 9.1.1 failed to download: the docsite
publishes them as `tibco-focus-9-1-0_documentation.zip`, from before the ibi rebrand, while
`download` builds `ibi-focus-9-1-0` from the catalog slug. `architecture.md` §2.2 says the
package name "in every case measured" equals the slug plus the dashed version. The cases
measured were current versions only.

Measured 2026-10-05 (`C:\tmp\an_zip_names.py`, `an_sitemap_resolve.py`) against the 582
real package names in the html-to-md ZIP cache, 496 of which match a catalog row:

- **455 match** the template. **41 do not**: 18 are a brand swap (`ibi-`↔`tibco-`, e.g.
  Web Query for IBM i 9.0.x, MDM 10/11), and 23 are an older product name
  (`…-adapter-for-sap-7-3-1` for today's `…-plug-in-for-sap-solutions`). A prefix swap
  would fix fewer than half.
- **The Coveo sitemap names every version correctly.** Each product's index file lists one
  leaf per version, and the leaf's stem *is* the package name: `ibi-focus.xml` lists
  `tibco-focus-9-1-0`. Matched with the existing `sitemap.match_leaf`, the leaf equals the
  real name in **449 of 449** cases where one exists, and is never wrong. It fixes 37 of the
  41. It also explains the 4 `tibco-streambase-high-performance-fix-engine` versions
  already in `download-failed`: they are published as `spotfire-streambase-…`.
- **Ahead of us:** of the 1,435 active versions not yet downloaded, the sitemap gives a
  name different from the template for **96** (82 `tibco-`, 7 `ibi-`, 7 `spotfire-`).
  **615 have no leaf**, because `cache/coveo/` holds 288 products, not the whole scope.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Where the name comes from** | For an active version, `download` tries the sitemap leaf's stem first, then the template, and takes the first that returns a readable ZIP. Archived rows and `zip_source=manual` are unchanged | The leaf was never wrong, but the template is the tested path for the 92% it covers, so it stays as the fallback. A second request happens only when the first fails |
| **No network for the sitemap** | `download` reads `cache/coveo/manifest.json` only. A product the cache does not hold gets today's behaviour | The sitemap already has a command with its own caching (`catalog sitemap`); `download` fetching it too would be two ways to fill one cache |
| **What the user sees** | `download --dry-run` prints which source each URL came from (`sitemap` or `template`). A failure lists every URL it tried | A failed fetch that names one URL hides that another was tried |
| **The stored `zip_url` column** | Unchanged. It stays the template's answer, as §2.2 already says for active rows | Writing the resolved URL back is a catalog-wide rewrite for a column `download` does not read |
| **No new finding code** | The existing failure line and `ZIP_URL_UNRESOLVED` cover it | The success case needs no report row; the dry-run is where to look |
| **FOCUS 9.1.0 / 9.1.1** | Stay `zip_source=manual`. The files on disk are the ones the sitemap name would fetch | Unpinning would re-download identical bytes |

#### Steps

1. `downloader/fetcher.py`: `resolve_urls()` returns the ordered candidates with their source; `download_one` tries each and records every failure in the message. `discovery/client.py`: `active_zip_url` takes the filename stem as an optional argument, so both sources share one template.
2. `--dry-run` output gains the source column.
3. Tests: sitemap name preferred; template used when the cache has no leaf; template tried after a sitemap URL fails; archived and manual rows unaffected; dry-run labels.
4. Measure: `download --all --dry-run` shows 96 rows sourced `sitemap`. Re-run `download` for the 4 StreamBase FIX Engine versions; they should land.
5. The user runs `catalog sitemap` over the whole scope (network, ~20 min) to fill the 615, then the dry-run is repeated.
6. Docs: `architecture.md` §2.2 (correct the "in every case" claim), `user-guide.md` download section, `CONTEXT.md`.

*Exit: the 4 StreamBase versions download; the dry-run counts match the measurement; tests and lint clean.*

**As built (2026-10-05).** The user approved the plan as written. Steps 1–3 and 6 done; 4 half done; 5 is the user's.

- **Only a "not a package" answer moves on.** `fetch_to` raises `NotAPackage` (an `OSError`) for a non-success status or a body that is not a ZIP. Any other failure ends the version as before, so a dropped connection keeps its resumable `.part` instead of losing it to the second URL.
- **`resolve_url` is now `resolve_urls`**, returning `(source, url)` pairs. The one test that patched the old name was updated. A sitemap name equal to the template's gives one candidate, labelled `sitemap`.
- **Dry run, measured.** `download --all --dry-run`: 1,665 versions, 930 `sitemap`, 627 `template`, 88 `archive`, 20 `manual`. Of the `sitemap` rows, **96 carry a name different from the template**, exactly the 96 predicted, including all 4 StreamBase FIX Engine failures (`spotfire-streambase-…`).
- **Tests:** 8 new in `test_downloader.py`, 1 in `test_cli.py`. Full suite 2,149 passed, lint clean.
- **StreamBase, done 2026-10-21:** the 4 versions downloaded under the sitemap name. Each is PDF-only (readme, licence, VPAT) like its siblings, and is published.
- **Pending (network):** `catalog sitemap` over the whole scope, then repeat the dry run.

---

### Phase 42: Merged Pages Are the TIBCO Default, for Flare and DITA — **Built, 2026-10-06; runs in progress**

**Why.** The user's decision, 2026-10-06: reframe applies to every TIBCO product except the
Streaming family, for **Flare and DITA** versions; WebWorks stays unmerged. Today `publish`
in `config/reframe.yaml` is set per product (EMS and ActiveSpaces only), the only wider
switch is `defaults`, which would also cover IBI, and the stage merges Flare only
(requirement C1). Three things stand in the way:

- **A version reframe does not merge would not publish at all.** With `publish: true`,
  `sync` (`distributor.py`, the merged-tree branch) refuses a version with no merged tree
  (`SYNC_MERGE_UNAVAILABLE`) and does not fall back. Engines are per version, and mixed:
  of the BusinessWorks plug-in versions detected so far, 145 are Flare, 64 DITA, 42
  WebWorks; TRA has 2 Flare and 13 WebWorks.
- **A multi-version product needs a hand-written pin** (`pin_layout_to`, R1.4), or each
  version is laid out on its own and raises `REFRAME_LAYOUT_UNPINNED`. With 85 plug-ins
  alone, writing those by hand does not scale.
- **DITA output repeats its support and legal pages in the TOC**, which reframe's
  acceptance check refuses.

**DITA, measured 2026-10-06** over the converted plug-ins (scratch root `C:\tmp\rf-dita`, the
engine gate opened in-process, the real workspace untouched):

- **The benefit equals Flare's.** Median words per converted topic: DITA 177, Flare 180,
  WebWorks 234; topics under 300 words: 71%, 70%, 57%. This is why WebWorks stays out.
- **The merge itself needs no change.** `plug-in-for-database` 8.5.0 merged as it stands,
  185 pages to 34 (81.6% fewer), with the TOC dialect detected and no error. The Flare
  control (`plug-in-for-snowflake` 6.3.1) merged 65 to 18.
- **Three of four failed for one reason.** `smartmapper` 7.1.2, `mongodb` 6.4.2 and `mdm`
  6.3.1 each fail `REFRAME_SELF_CHECK_FAILED` with exactly two more anchors than topics,
  and those two pages "not reachable from the TOC". In `mdm` 6.3.1's converted `toc.yml`,
  `important-information.md` and `tibco-documentation-and-support-services.md` are listed
  inside the Installation guide *and* again at the tail. `converter/navigation.py:_tail`
  is meant to move those pages ("Moved, never appended"); for DITA it does not find the
  existing entry and appends a second one. A conversion defect, visible in the unmerged
  TOC too.
- **Scale.** 64 DITA versions are known (all plug-ins). 1,115 TIBCO versions are not yet
  unpacked, so their engine is unknown; at the plug-in ratio that is roughly 200–300 DITA
  versions in all. Corpus-wide, DITA is the second engine: 371 versions to Flare's 595
  (`design.md` §7).

#### Decisions

| decision | choice | why |
|---|---|---|
| **Which engines merge** | Flare and DITA (`REFRAMABLE_ENGINES`). WebWorks, DocBook and the rest pass through, as today | Measured above. Requirement C1 is rewritten to say so |
| **Where the switch lives** | Two new optional blocks in `reframe.yaml`, between `defaults` and `products`: `bus: {tibco: {publish: true}}` and `families: {streaming: {publish: false}}`. Resolution order: defaults, BU, family, product, each key overriding the one before | Keeps the decision a reviewable line in the policy file, as the file's own comment requires. A per-product line still wins, so one product can be held back |
| **`publish` for a version reframe does not merge** | Publish the converted tree, as if `publish` were off, and record nothing. Only a Flare or DITA version is held to the merged tree | Nothing will ever merge it, so refusing it blocks the version for good. A Flare or DITA version keeps today's refusal when its merge is missing or stale, which is what protects live merged URLs |
| **Pinning** | When no `pin_layout_to` is written, the layout pins to the newest eligible Flare or DITA version, chosen by the same order `iter_versions` yields. A written pin still wins. `REFRAME_LAYOUT_UNPINNED` becomes a note naming the chosen version | This is the rule all four hand-written pins already follow. The cost: a newer version arriving later re-cuts the older ones. That is free until merged URLs go live, and writing the pin freezes it |
| **Mixed Flare/DITA products** | The pin is chosen among Flare and DITA versions together; a version whose layout cannot be projected from the pin falls back to its own layout, as a pin naming an unlayable version already does (`driver.py`, the pin check) | No special case. Whether any product mixes the two is not known until its packages are unpacked |
| **The DITA tail fix** | In conversion, not in reframe: `_tail` moves the DITA entry as it moves Flare's. `_CONVERTER_VERSION` is bumped, as every converter-output change is | Fixes the unmerged TOC as well. Working around it in reframe would leave every unmerged DITA TOC with duplicate entries |
| **The sign-off gate** | The user's decision stands in for each product's review-queue sign-off. Review queues are still written, for writers to work later | The file currently says publishing waits for a writer's review. This changes that policy, so the comment in the file is rewritten to say so |
| **IBI** | Unchanged: no BU block, so `publish: false` | Out of the decision |

**Side effect of the converter bump.** Every converted tree is stale to `convert` afterwards,
but `convert` only rebuilds what is unpacked, so families whose unpacked files were deleted
after publishing (wf-reporting-server, bw-plugin) are not touched. The fix changes DITA
TOCs only, so nothing else needs rebuilding. The 64 DITA plug-in versions must be
re-downloaded and unpacked (about 0.5 GB) to be re-converted.

#### Steps

1. `converter/navigation.py` (and `engines/dita.py` if the path it reports is the cause): the DITA support/legal entry is moved, not duplicated. Bump `_CONVERTER_VERSION`.
2. `reframe/driver.py`: `REFRAMABLE_ENGINES` gains DITA; the automatic pin and its note.
3. `reframe/policy.py`: `policy_for` takes the product's BU and family and applies the two new blocks. Callers in `reframe/driver.py` and `sync/distributor.py` pass them.
4. `sync/distributor.py`: a version whose engine is not reframable publishes its converted tree under any `publish` value.
5. `config/reframe.yaml`: the `bus` and `families` blocks; rewrite the sign-off comment.
6. Tests: a DITA TOC whose support/legal pages sit inside a guide comes out with each listed once, at the tail; resolution order (BU, family, product override); a WebWorks version under `publish: true` syncs its converted tree; a Flare or DITA version with no merge is still refused; the automatic pin picks the newest eligible version, and a written pin overrides it; a DITA tree merges end to end.
7. Measure before switching on: re-download, unpack and re-convert the 64 DITA plug-in versions (batch label `bwp-dita`), then `reframe` them. Exit for this step: no `REFRAME_SELF_CHECK_FAILED`, the merge ratio reported beside Flare's, and `csh.yml` entries surviving the merge on the DITA versions that carry context-sensitive help.
8. Run: `reframe --bu tibco` over everything converted (BusinessWorks plug-ins, TRA; EMS and ActiveSpaces are already current), then `sync --bu tibco --target-dir C:\github\tibco-docs-aem`, then `validate`. Streaming is left out by the family block.
9. Docs: `REFRAME-REQUIREMENTS.md` C1, `architecture.md` §6.6 (sync tree choice), `user-guide.md` reframe section, `CONTEXT.md`.

*Exit: every converted TIBCO Flare and DITA version except Streaming publishes merged pages; every other engine publishes converted pages; no `SYNC_MERGE_UNAVAILABLE` for a version reframe does not merge; tests and lint clean.*

#### As built (2026-10-06)

- **Steps 1–6 and 9 done.** `navigation._tail` now removes every further copy of the moved support or legal page (`NAV_NODE_DROPPED` counts them); `_CONVERTER_VERSION` is 2. MDM 6.3.1 re-converted lists each back page once and merges 67 topics into 11 pages with no self-check failure.
- **Two additions to the decisions.** The automatic pin prefers the newest eligible version that is *converted*, because an unconverted reference would fail every sibling. An automatic pin that cannot be laid out falls back to each version's own layout and still reports `REFRAME_PIN_UNAVAILABLE`; a written pin keeps today's refusal.
- **`REFRAME_LAYOUT_UNPINNED` is a note**, naming the chosen version. `reframe --dry-run` shows automatic pins in its Pinned column.
- **Step 7 scope.** 55 of the 64 DITA plug-in versions are in `bwp-dita`. MDM 6.3.1 was done by hand. The 8 that never converted are blocked by the Windows path-length defect in root finding and engine detection, and wait for that fix.
- **Step 8, first run (2026-10-06).** `reframe --bu tibco`: 138 reframed, 70 already current, 6 failed `REFRAME_SELF_CHECK_FAILED` (Kafka 5.0.0, Database 7.2.1/7.3.1/7.3.2, SAP 7.3.2, FTL 5.0.0). All six are orphan topics merged into an Unfiled page with blank titles, so two topics anchor to `""`. Phase 43 removes the cause. Sync waits for it.

### Phase 43: Orphan Topics Stay Out of the TOC and Unmerged — **Built 2026-10-07; runs pending**

**Why.** The user's decision, 2026-10-06: a topic that is in no source TOC entry may be an
orphan the authors meant to hide, so the tool must not add it to the navigation or merge it
into other pages, because both change the content of the docset. Orphans are kept as their
own files in an `unfiled/` folder and left out of `toc.yml`. This reverses
`architecture.md` §5.2.3, which appends them under an explicit "Unfiled" node.

**Measured 2026-10-06** over the converted output (`scratch/orphan_survey.py`):

| engine | versions with orphans | orphan topics | share of topics | linked from a TOC page | CSH targets | in `301.yml` |
|---|---|---|---|---|---|---|
| Flare | 224 of 253 | 5,950 | 5.9% | 588 | 359 | 4,451 |
| WebWorks | 11 of 53 | 141 | 1.5% | 0 | 0 | 113 |
| DITA | 9 of 56 | 19 | 0.4% | 1 | 0 | 17 |
| DocBook | 0 of 8 | 0 | — | — | — | — |

- **The Unfiled node does harm today.** 461 of its entries in 49 Flare versions have a blank
  title, because the topic has no `h1` and the node takes the label from the topic. 6 TIBCO
  merges fail on it (Phase 42, step 8). Merged ActiveSpaces 4.10.0 lists a topic named
  `temp_tibDateTime_ExcludeFromTOC`.
- **Orphans are still reached.** 588 are linked from a page the TOC lists, 359 open from
  product help (CSH), and 4,451 are where an old docsite URL redirects. The user checked the
  39 samples in `reports/orphan-link-examples.csv` (2026-10-07): all were links made by
  mistake.
- **244 converted versions carry an Unfiled node**: bw-plugin 152, webfocus 39,
  container-editions 18, wf-reporting-server 9, focus 9, di-ism 8, activespaces 6, ems 2,
  tra 1. About 160 of them (most of bw-plugin, all of wf-reporting-server) are no longer
  unpacked, so `convert` cannot rebuild them.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Navigation** | No "Unfiled" node and no generated `unfiled.md` in any published `toc.yml`. The engines still build the node, and the pass removes it, so one mechanism serves new and old trees. `TOC_ORPHAN` still counts orphans, as a note | The user's rule |
| **Where orphans go** | `unfiled/` at the version root, keeping the topic's path below it: `users-guide/Smart_Engine.md` becomes `unfiled/users-guide/Smart_Engine.md` | One folder holds every page a reader cannot navigate to. Keeping the path avoids name clashes and keeps the file easy to trace to its source |
| **Links, CSH, redirects** | Links re-pathed so the tree stays consistent; AEM does not publish `unfiled/`, so links from listed pages break there. `csh.yml` retargeted. `301.yml` rows into orphans dropped, in `convert` and `reframe` (`origins.build`) | The user, 2026-10-07: "let the link break, AEM doesn't automatically publish unfiled topics". A redirect to an unpublished page only trades one 404 for another |
| **Merging** | Reframe copies each orphan through as one page at the same `unfiled/` path. It never merges it. The self-check skips the TOC-reachability test for `unfiled/` and checks the rest | Same URL in both trees. An orphan's content is unchanged |
| **How the move is done** | A pass over a written version tree (move the files, rewrite links in every page, rewrite `csh.yml` and `301.yml`, drop the node). `convert` runs it on its staging tree before the swap, and a new `docushift convert --reshelve-orphans` runs it on output already written | The pass needs no source files, so the ~160 versions that are no longer unpacked are fixed without a re-download |
| **Converter version** | `_CONVERTER_VERSION` 3 | Every converter-output change bumps it. A reshelved tree whose key matched version 2 is restamped current, so it is not rebuilt for this change alone |
| **TOC lost** | A version whose `toc.yml` lists nothing but the Unfiled node is left as converted | Its topics are orphans only because the TOC did not read (`TOC_UNREADABLE`); shelving all of them would publish an empty version |
| **Inbound links recorded** | Every link from a listed page into `unfiled/` is written to `unfiled/inbound-links.csv` in that version (linking page, line, link text, orphan, orphan title), and `validate` reports each one as `LINK_TO_UNFILED`, a note | The user, 2026-10-07: these links break on AEM, so they must be on record. The file is written where the tree is built, `convert` (and `--reshelve-orphans`) and `reframe`, in the staging tree before the swap, because `validate` never writes. It ships with the tree; AEM does not publish `unfiled/`. `validate` reads the tree itself, not the file |
| **Published trees** | Re-synced. The old `unfiled.md` and the orphan files at their old paths are removed from `tibco-docs-aem` and `ibi-docs-aem`. Their `301.yml` points at the new paths | Sync already removes files a version no longer ships |

#### Steps

1. `converter/orphans.py` (new): the reshelve pass over a written version tree. Called from `converter/driver.py` before the swap. Remove the Unfiled node from `engines/flare.py`, `dita.py`, `webworks.py`, `docbook.py`. Bump `_CONVERTER_VERSION`.
2. `cli.py`: `convert --reshelve-orphans` over a selection, for output already written; it stamps the converter version.
3. `reframe/`: topics under `unfiled/` are copied through unmerged; the self-check skips the reachability test for them; links and CSH resolve to them; no redirect targets them.
4. Tests: an orphan moves to `unfiled/` with a link into it and a CSH id rewritten and its `301.yml` row dropped; no Unfiled node in any engine's TOC; a reframed tree copies an orphan unmerged; reshelving twice changes nothing.
5. Run: `convert --reshelve-orphans` over the 244 versions; `reframe --bu tibco`; `sync` to `tibco-docs-aem` and `ibi-docs-aem`; `validate`. Exit for this step: no `REFRAME_SELF_CHECK_FAILED` from orphans, no blank TOC title, no new `LINK_BROKEN`.
6. Docs: `architecture.md` §5.2.3 and the WebWorks and DocBook orphan paragraphs, `user-guide.md`, findings register (`TOC_ORPHAN` text), `CONTEXT.md`.

*Exit: no converted or merged `toc.yml` lists an orphan; every orphan is one page under `unfiled/`, every link and CSH entry to it resolves in the tree, and no redirect targets it; Phase 42 step 8 completes.*

#### As built (2026-10-07)

- `converter/orphans.py` is the pass; `transforms/fragments.repath` is the link rewrite it shares with the fragment pass. `utils/naming.UNFILED` names the folder for `convert`, `reframe` and `origins`.
- Steps 1–4 and 6 done. Step 1 differs from the plan: the engines are unchanged and keep building the Unfiled node, which the pass removes.
- Checked on copies of EMS 10.4.0 (24 orphans) and FOCUS 9.3.4 (99 orphans, two Unfiled nodes): no Unfiled left, `toc.yml` parses, unresolved references unchanged (90 and 0). A second run changes nothing.
- **Inbound links recorded** (the user, 2026-10-07). `orphans.write_inbound` writes `unfiled/inbound-links.csv` at the end of the pass and again in `reframe`'s staging tree; it is removed when no link remains. `validate` reports each link as `LINK_TO_UNFILED`, from the tree, not the file. `fragments.labelled` gives each link's text.
- Step 5 (the runs) is next.
- **Step 5, first run (2026-10-07).** `convert --bu tibco --reshelve-orphans`: 161 reshelved, 114 nothing to move, 1,149 no tree. A read-only check of all 161 (`C:\tmp\reshelve-check\check.py`) passed TOC, links into orphans, CSH, `301.yml` and `inbound-links.csv` in 136; 25 had 98 broken links in moved pages, all one shape (Phase 44).

### Phase 44: A Link Around an Image Is a Link — **Done 2026-10-07**

**Why.** `[![thumb](images/a_thumb.png)](images/a.png)` is a thumbnail that opens the full
picture. The three inline-link patterns (`transforms/fragments.py`, `reframe/pages.py`,
`validation/references.py`) cannot hold a `]` in the link text, so each reads only the inner
image and never sees the outer destination. Whatever moves a page re-paths the thumbnail and
leaves the click-through pointing at nothing, and `validate` never reports it.

**Measured 2026-10-07:**

- Reshelved output: 98 broken click-through links in moved pages, in 25 versions, all
  BusinessWorks plug-ins. Every image is still at its original path.
- Merged tree (`reframed/`): 643 of 788 linked images have a broken click-through, in 34
  versions. These are published pages.

#### Decisions

| decision | choice | why |
|---|---|---|
| **One pattern** | `utils/mdlinks.MD_LINKED_IMAGE` reads the outer destination of a linked image; the three readers use it beside their inline pattern | The three copies drifted together once; one definition keeps them agreeing |
| **Repair written trees** | `reshelve` also re-paths a link in an `unfiled/` page that no longer resolves but resolves from the page's old path. `convert --reshelve-orphans` reports such a version as reshelved, with a new build id | Re-running the pass finds no Unfiled node, so without this the 25 trees stay broken. It needs no source, like the pass itself |
| **Re-merge** | `reframe/policy._ALGORITHM` 6 | The merged trees were written by the faulty pattern; a bump is how a merge-rule change re-merges every version |

#### Steps

1. `MD_LINKED_IMAGE` in `utils/mdlinks.py`; used by `references()`, `fragments._destinations` and `labelled`, and `reframe/pages.py`.
2. `converter/orphans.py`: the repair; `reshelve_one` counts it.
3. `_ALGORITHM` 6.
4. Tests: each reader sees the outer destination; a reshelved and a merged linked image resolve; the repair fixes a tree from the faulty pass and a second run changes nothing.
5. Runs (the user): `convert --bu tibco --reshelve-orphans`; `reframe --bu tibco`. Exit: the check script and the linked-image scan find no broken click-through.

#### As built (2026-10-07)

- Steps 1–4 done. The pattern is in a leaf module, `utils/mdlinks.py`, because `transforms` importing `validation` was circular.
- Tried on copies of Plug-in Development Kit 6.3.1 and SharePoint 6.3.1: the repair fixed exactly the 6 and 8 broken links, changed no other line, and a second run repaired 0. Swift 6.8.0, the worst case: 29 of 29.
- `validate` now checks these links, so the next run may report new `LINK_BROKEN` from trees not yet repaired or re-merged.
- **Step 5, repair run (2026-10-07).** `convert --bu tibco --reshelve-orphans`: 25 reshelved, 98 links repaired, 0 failed. The check passes in all 161 reshelved versions and no broken click-through remains in the converted bw-plugin output. 
- **Step 5, re-merge (2026-10-07).** `reframe --bu tibco`: 214 reframed, 0 failed, no `REFRAME_SELF_CHECK_FAILED`. 0 of 788 linked images broken in `reframed/` (was 643). The moved-pages check passes in 148 of the 150 merged trees; the other 2 (ActiveSpaces plug-in 7.1.1, Twitter 6.1.2) are the check, not the tree: a merged listed page took the name an orphan had, and every link and redirect to it lands on a real heading. Phase 44 exit met; `sync` and `validate` are next.

### Phase 45: A Function Catalog Is an API Reference — **Built and run 2026-10-07; sync pending**

**Why.** BusinessEvents ships its catalog functions (signature, domain, description, one
page per function) as a generated HTML tree, `functions/`, with no Flare markers. The
converter drops each page as `no-content-container` and raises `CONTENT_MISSING` for it:
5,234 warnings in the first BusinessEvents run (run 476), and no function reference in the
output. The user's decision, 2026-10-07: treat it as Javadoc is treated, copied verbatim and
published to the `-resources` repo.

**Measured 2026-10-07** over `html-to-md/cache/pub` (`C:\tmp\an_funccat.py`):

- 16 directories hold `functions.css`. 12 also have an `index.html` that imports
  `functions.css` and opens `<body class="category">`: businessevents-enterprise 6.2.2–6.4.0
  (`functions/` and an identical `html/functions/` in each) and bstudio-decisions-addin 1.3.0
  and 1.4.0 (`Functions/`). The other 4 are 12-file `CORE/Functions` folders inside RTView
  6.9.0–7.1.0 user guides, which are documentation. So `functions.css` alone is not a marker;
  the pair is.
- In the catalog: 6 versions convert (BE Enterprise 6.3.0, 6.3.1, 6.3.2, 6.4.0; Decisions
  add-in 1.3.0, 1.4.0). BE 6.2.2 is retired.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Marker** | A directory holding `functions.css` and an `index.html` whose first 4 KB imports `functions.css` and has `class="category"`. Added to `apiref.has_api_marker` beside the Javadoc and Doxygen markers | Matches the 12 catalogs and none of RTView's folders. A marker decides, a name never does (§6.3) |
| **Both BE copies** | Both become API roots; sync's existing de-duplication publishes one | The two are byte-identical (checked on 6.4.0); sync already drops a root's duplicate |
| **Published name** | From the path, as for every API tree: `functions` (Decisions add-in: `Functions`) | Existing rule in `sync/apirefs.py` |
| **Links into it** | Rewritten to the `-resources` URL during `convert`, as for Javadoc | Existing behaviour once the root is recorded |

#### Steps

1. `apiref.py`: the function-catalog marker.
2. Tests: a catalog fixture is an API root; an RTView-shaped `Functions/` with `functions.css` and no catalog index is not.
3. Runs (the user): `extract --force` then `convert --force` for `tibco-businessevents-enterprise-edition` and `tibco-business-studio-activematrix-decisions-add-in`. The roots are recorded at extract, so a plain re-run would not see them.
4. Docs: `design.md` §6.3.1 Finding 5 marker list, `user-guide.md` API-reference paragraph.

*Exit: no `CONTENT_MISSING` under `functions/` in the six versions; their `_api_files` include the catalog; sync places one `functions` tree per version in `-resources`.*

#### As built (2026-10-07)

- Steps 1, 2 and 4 done. On the extracted trees the marker finds `functions/` and
  `html/functions/` in BE Enterprise 6.4.0 and `Functions/` in Decisions add-in 1.4.0, and
  nothing in the cached RTView 7.1.0.
- **Step 3, runs (2026-10-07).** `extract --force` and `convert --force` for both products:
  6 converted, 0 failed. BE Enterprise warnings 5,252 → 11 (run 476 → 478), no
  `CONTENT_MISSING` left; `api-reference` skips 215 → 1,533 per version (1,491 in 6.3.0),
  and `_api_files` now 3,106 (3,020 in 6.3.0). Topic output unchanged (same resolved counts).
  Decisions add-in 1.4.0: `_api_files` 197. 1.3.0's inventory stays blank from an older
  partial walk (unreadable WebWorks `wwhelp/wwhimpl/common/` folders, not this phase);
  `find_api_roots` still finds its `Functions/`, which later stages locate themselves.
  Exit met except the sync check, which waits for the family syncs.

### Phase 46: Long Paths Are Read, or the Run Stops — **Built 2026-10-07; runs pending**

**Why.** Windows hides any file whose full path is 260 characters or longer unless
long-path support is turned on, and on this machine it is off (`LongPathsEnabled=0`).
`Path.is_file()` and `iterdir()` then report the file as absent rather than failing, so the
tool skips it without a word. Adapter for Files (Business Studio) 1.3.0 converted nothing:
all 209 of its pages sit at 260–277 characters, because the slug appears twice, once in the
workspace folder and once in the package's own wrapper folder. The user's decision,
2026-10-07: turn the setting on, and make the tool refuse to run when it is off.

**Measured 2026-10-07** over `families/*/extracted/` (`scratch/long-path-versions.tsv`):
1,792 files and folders at 260+ characters in **50 versions**: 21 container-editions, 6 each
activematrix, bw-plugin and ems, 4 each businessevents and di-ism, 3 adapters. All 50 have
been processed: 37 `converted`, 12 `merged`, 1 `convert-failed`. They include ActiveMatrix
Service Grid 3.4.3 and 3.4.4 (116 each; likely the cause of their 126
`REFERENCE_UNRESOLVED` each), JD Edwards 6.0.0 and 6.1.0, and both Decisions add-in
versions (their partial walks). Long-path support was confirmed absent by probe: 0 of 209
pages pass `is_file()`.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Read long paths** | Windows long-path support turned on (`HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled=1`, or the Group Policy "Enable Win32 long paths"). No code change to read them | `utils/longpath.long_path` already lifts the limit with the `\\?\` prefix (§4.4), but only where a call site uses it. `engines/roots._is_dita_root` and `apiref` do not, and a missed site fails silently. The setting covers every site at once, including ones not yet found |
| **The guard** | `utils/longpaths.py` (new): a probe that writes and reads back a file at 300+ characters under the workspace's `cache/`, once per run. `extract`, `convert`, `reframe`, `sync` and `validate` stop with exit 2 and the fix in the message when it fails. Always passes off Windows | A probe tests what the running Python can actually do, which a registry read does not. A stop rather than a warning, because the failure is silent data loss |
| **Re-run** | The 50 versions tagged `convert_batch=p46`, then extracted and converted with `--force`, reframed and re-synced | Their inventories, conversions and merges were all made from a partial view |

#### Steps

1. `utils/longpaths.py` and the guard in the five commands.
2. Tests: the probe passes on a filesystem that keeps long paths; each guarded command exits 2 with the message when the probe fails; `download` and `catalog` are not guarded.
3. The user turns the setting on (admin). Check: the probe passes, and Files 1.3.0's 209 pages pass `is_file()`.
4. Runs (the user): tag the 50 versions `p46`; `extract --force --batch p46`; `convert --force --batch p46`; `reframe --batch p46`; then each family's `sync` and `validate`.
5. Docs: `user-guide.md` §1 installation (the setting is a prerequisite on Windows), `architecture.md` where the workspace layout is described.

*Exit: no file at 260+ characters is missing from `_doc_files`; Files 1.3.0 converts; Service Grid 3.4.3/3.4.4's `REFERENCE_UNRESOLVED` re-measured; no partial walk among the 50.*

#### As built (2026-10-07)

- Steps 1, 2 and 5 done. `utils/longpath.long_paths_enabled` is the probe; `cli._require_long_paths` raises exit 2 with `LONG_PATHS_OFF`. `validate --dry-run` is not probed, because it opens no file. `doctor` prints `long paths: on/off`.
- An existing test (`test_the_walk_finds_a_file_that_rglob_silently_drops`) asserted that a plain walk misses a long file; it now asserts that only when the probe fails.
- Step 3 done: the user turned the setting on. A new process sees all 209 of Files 1.3.0's pages, `find_output_roots` finds its `html/`, and the probe passes.
- **Step 4, re-run (2026-10-07, `scratch/p46-rerun.sh`, named versions rather than a `p46`
  tag because 6 of the 50 carry `bwp-dita`).** 50 converted, 12 re-merged, 0 failed, no partial
  walk, no reframe error. Files 1.3.0: `convert-failed` → `converted`, 206 pages. Service Grid
  3.4.3/3.4.4 and Decisions add-in 1.3.0 now have their inventory. 31 versions (container
  editions, iWay, EMS 10.4–10.5) have no package left, so `extract --force` skipped them; their
  trees were complete (unpacking already used the prefix) and convert read them in full, but
  their inventory columns are from the old walk.
- The 21 container-edition and 4 iWay versions show one page fewer: the generated `unfiled.md`,
  gone because a forced convert applies Phase 43, which had only run for TIBCO. No content lost
  (checked against `ibi-docs-aem` for WFCE 9.3.8 and iWay EDI 9.3.0).
- **Service Grid's 126 `REFERENCE_UNRESOLVED` each are unchanged**, so long paths were not
  their cause; still open. JD Edwards 6.0.0/6.1.0 keep their 1 each.
- `extract --measure-only` for the 31 changed nothing: it fills blank columns only, every one
  was `already measured`, and `--force` is refused beside it. What the old walk missed in them:
  389 files (216 png, 70 jpg, 103 htm/html), no CSH source and no API marker. The topics did
  convert (checked: WFCE 1.3.0's two long-named topics are in `output/`), since the engines
  walk through the prefix. So only `_doc_files`/`_total_files` are low, by 389 across 31 rows.
- Left: sync and validate for the affected families.

### Phase 47: Service Grid Merges — One Topic in Two Guides, Deep Pages, Page-as-Folder Links — **Done 2026-10-08**

**Why.** Three ActiveMatrix merges failed `REFRAME_SELF_CHECK_FAILED` on 2026-10-07, and
Service Grid 3.4.3/3.4.4 each lose 126 pictures at conversion (`docs/open-issues.md`).
Reproduced in a private root (`C:\tmp\sgroot`, staging kept) on 2026-10-07. Four causes:

1. **Per-guide copies fail the audit.** Since Phase 29 `pack` gives a topic listed under two
   guides one copy per guide (`claimed` is per root). `assign` keeps only the first copy in
   `located` (the per-node copies are in `placements`), and `audit._anchors` and
   `_navigation` still read `located`: the second copy counts as an extra anchor and its
   page as unreachable. Hits 3.4.4 ("1856 topics located, 1866 anchored") and CE 1.0.1
   (`cloud-deployment-guide/activematrix-service-grid-container-edition-2.md`).
2. **`project` does not make the copies.** A version laid out from a pin dedupes across the
   whole version (`claimed` over all roots), so the Phase 29 rule holds only in the
   reference version. CE 1.0.0 passes for that reason, with the topic placed once.
3. **Heading levels on a TOC deeper than six.** `_relevel` runs `compact` on raw TOC depths,
   and `compact` caps at H6 before `_relevel` rebases. With a shallowest depth of 7 the first
   topic gets level 0, so it renders as a plain line and the next one comes out at the wrong level.
   3.4.3's "difference -2" is two such pages. Pinned versions only.
4. **Page-as-folder references in the source.** The Composite Development Guide writes
   `setting-the-value-of.htm/ellipsis.png` and `tibco-business-studi5.htm/tibco-business-studi3.htm`:
   126 pictures (`REFERENCE_UNRESOLVED`) and 166 links (`TOPIC_LINK_DANGLING`) per version.

**Measured 2026-10-07/08:**

- Cause 4: across every unpacked version, 584 references of this shape, all in Service Grid
  3.4.3 and 3.4.4 (292 each). Dropping the `*.htm` segment resolves all 292 in each.
- Cause 2: 3 of the 352 merged versions have a topic under two guides (SmartMapper 7.1.2,
  IBM MQ 8.7.0, CE 1.0.0, one topic each); these change when `project` makes copies.
- Cause 3: no merged tree is affected; the audit fails every such page, as it did for 3.4.3.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Audit** | `_anchors` and `_navigation` count placements per TOC node (`placements`), not per source topic: every anchor belongs to one placement, every placed page is reachable from its own node. `located` stays first-copy for redirects and CSH | The copies are intended (Phase 29); the check has to expect them |
| **`project`** | Dedupes per guide, like `pack`; a pin group is keyed by guide and source, so each guide's copy follows its own reference page | One rule for both paths. Changes 3 merged versions |
| **`_relevel`** | Rebase depths to 1 before `compact` | The cap must apply to page levels, not to raw TOC depth |
| **Page-as-folder references** | In `transforms/assets.resolve` and the Flare topic-link resolver: when a reference does not resolve and a path segment ending `.htm`/`.html` names an existing file, retry without that segment, and count it (`page_segment_dropped`) as a note | The pictures and pages exist; only the address is wrong. Measured to touch only these two versions |
| **Re-running** | No `_ALGORITHM` or `_CONVERTER_VERSION` bump. The affected versions are re-run with `--force`: convert 3.4.3, 3.4.4; reframe 3.4.3, 3.4.4, CE 1.0.0, CE 1.0.1, SmartMapper 7.1.2, IBM MQ 8.7.0 | A bump re-merges or re-converts every version for output that changes in 8. Departs from the Phase 44 practice, so it is stated here |

#### Steps

1. `reframe/audit.py`: anchors and reachability from `placements`; the driver passes them.
2. `reframe/packer.project`: per-guide dedupe, pin groups keyed by guide.
3. `reframe/packer._relevel`: rebase before `compact`.
4. `transforms/assets.py` and `engines/flare.py`: the page-segment retry and its note.
5. Tests: a topic under two guides passes the audit in `pack` and in `project`, with one copy per guide; a page whose topics sit at depth 7+ gets H1 then H2; `a.htm/img.png` resolves to `img.png` beside `a.htm`, and a reference with no such file stays dangling.
6. Runs (the user): `convert --force` for Service Grid 3.4.3 and 3.4.4; `reframe --force` for the six versions above.
7. Docs: `architecture.md` (audit, projection), `docs/open-issues.md` (close both entries).

*Exit: the three versions merge with no `REFRAME_SELF_CHECK_FAILED`; 3.4.3/3.4.4 report 0 `REFERENCE_UNRESOLVED` from the Composite Development Guide; the three re-merged versions pass and each has one copy per guide.*

#### As built (2026-10-08)

- Steps 1–5 done. `audit._anchors` compares anchored and located *sources* as sets;
  `_navigation` reaches each row's own copy through `placements`. `project` keys pin groups
  by (guide, source), with a path-only fallback for a source on exactly one reference page
  so a guide retitled between versions keeps its pins, and never places one topic twice on
  a page. `_Reference` gained the guide. `_relevel` reads depths by row (`Topic.node`, now
  set by `project`) and rebases before `compact`.
- **Found while verifying: `relocate` filed the second copy in the first guide's folder.**
  Its owner map was keyed by source, so the last copy owned both rows. Now keyed by row
  first. CE's Quick Start copy moves from `cloud-deployment-guide/…-2.md` to
  `quick-start/introduction/containerizing-activematrix-service-grid/…`.
- **Known limit:** `rename-map.csv` and the copy `state.db` keeps are keyed by source topic,
  so a kept name cannot tell two copies apart; a pin recorded for a copy's source applies
  to whichever copy leads a page. Seen only in the private test root, where an earlier run
  had pinned the old path; neither CE version has such a pin in the workspace.
- Step 4 as built: the retry keeps the shortened path only if it resolves; it does not
  separately check that the dropped segment names a file. New code `REFERENCE_PAGE_SEGMENT_DROPPED`
  (note); the register is 87.
- Verified in `C:\tmp\sgroot` (renormalized for CE): all four Service Grid versions merge
  with no self-check failure; 3.4.3's deep page opens `#` then `##`; converting 3.4.4 gives
  0 `REFERENCE_UNRESOLVED` (was 126), `TOPIC_LINK_DANGLING` 1 (was 167), 292
  `REFERENCE_PAGE_SEGMENT_DROPPED`; the re-merge from that conversion passes.
- `architecture.md` has no section on the audit or the pin, so step 7 is this entry and
  `open-issues.md`.
- **Step 6, first run (2026-10-08).** Converts: 3.4.3 and 3.4.4, 0 `REFERENCE_UNRESOLVED`,
  `TOPIC_LINK_DANGLING` 1 each, 292 `REFERENCE_PAGE_SEGMENT_DROPPED` each. Re-merges: all six
  passed, and CE 1.0.0/1.0.1 file the Quick Start copy under `quick-start/`. **But IBM MQ
  8.7.0 regressed:** its reference (8.8.2) lists the shared topic in the first guide only, so
  the path-only fallback put the *second* guide's copy on a first-guide page
  (`setting-up-log-levels.md`). The audit passed it: no check compared a topic's guide with
  its page's.
- **Fixed (2026-10-08).** The fallback applies only to a topic's first appearance in the
  version; a later guide's copy matches its own guide or is packed as new in that guide. A
  run of new topics is flushed at a guide change. New audit check `_guides` ("guide
  integrity"): every row-placed topic sits on a page of its own row's guide. Re-checked in
  the private root: IBM MQ 8.7.0 has one copy in each of its two guides, SmartMapper 7.1.2
  one in each of three. 2,201 tests pass. The six re-merges are to be run again.
- **Step 6, re-run (2026-10-08).** All six re-merged with no `REFRAME_SELF_CHECK_FAILED`.
  Every copy sits on a page of its own guide: Service Grid 3.4.3/3.4.4 10 topics each (Java and
  Spring guides), CE 1.0.0/1.0.1 one (Cloud Deployment, Quick Start), SmartMapper 7.1.2 one
  in three guides, IBM MQ 8.7.0 one in two. `RENAME_MAP_UNMATCHED` in SmartMapper (4 rows)
  and IBM MQ (2): those topics no longer lead a page under the per-guide layout; neither
  merge had been published. Exit met; both `open-issues.md` entries closed.

### Phase 48: Flogo Connectors Retire; the VS Code Extension Joins Flogo — **Done 2026-10-08**

**Why.** A business change on 2026-10-08: the Flogo Extension for Visual Studio Code
(`flogo-vscode`) moves to the Flogo family, and only its latest version gets converted. The
other 64 Flogo Connectors products are retired, so none of them get converted.

**Measured 2026-10-08:** `flogo-connectors` holds 65 products, assigned by `taxonomy_rule`.
The 64 that are not `flogo-vscode` have 153 versions: 103 merged, 6 `pdf-ready`, 5
`download-failed`, 39 not eligible. `flogo-vscode` has 11 eligible versions (1.0.0–1.3.5),
all merged. All of this work sits under `en-us-tib-flogo-connectors` in `families/`,
`output/` and `reframed/`. No `en-us-tib-flogo` workspace exists yet. This phase needs no
code change.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Retire the 64** | Add one `scope.yaml` `out_of_scope` entry per slug, with the reason "Flogo connectors retired (2026-10-08)" | One reviewable file. It also excludes versions a later fetch discovers, which a per-version `release_status=retired` would miss (user, 2026-10-08) |
| **Move `flogo-vscode`** | `catalog set --family flogo`, which pins `family_source=manual` | `flogo` is already declared in `taxonomy.yaml`, so no new family and no new `repo_slug` |
| **Only 1.3.5** | `catalog enable --disable` for 1.0.0–1.3.4; 1.3.5 stays eligible | A one-off choice for this product, not a "latest only" rule (user, 2026-10-08). The disable survives a fetch through the snapshot (`set_conversion_eligibility`), not through a pin |
| **Existing connector work** | After the `flogo-vscode` 1.3.5 work has moved, delete `en-us-tib-flogo-connectors` from `families/`, `output/` and `reframed/` | The user's call (2026-10-08). The catalog rows stay, as for every out-of-scope product |
| **`flogo-vscode` 1.0.0–1.3.4 work** | Delete with the rest; do not move it | Not eligible any more, so nothing would read it |
| **`flogo-connectors` in `taxonomy.yaml`** | Keep the family | Its 64 products are still in the catalog and still belong to it; only the work stops |

#### Steps

1. `config/scope.yaml`: 64 entries (slug, display name, reason), and update the header count
   (62 → 126).
2. `catalog set --product flogo-vscode --family flogo`; `catalog enable --disable` for the
   ten older versions; then `catalog import` so `in_scope` and the `_family` columns update.
3. Move `flogo-vscode` 1.3.5 (the ZIP, the extracted tree, the converted output and the
   reframed output) from `en-us-tib-flogo-connectors` to `en-us-tib-flogo`. Read the paths
   from the stage layouts before moving anything.
4. Check, read-only: `catalog show --product flogo-vscode`, `catalog list --eligible-only
   --family flogo-connectors` (expect empty), and that `reframe` / `sync` dry runs find
   1.3.5 under the new workspace without re-converting it.
5. Delete the three `en-us-tib-flogo-connectors` folders (the user, as `!` commands).
6. Docs: `CONTEXT.md` (the scope count), `docs/open-issues.md` (close any Flogo connector
   items), `docs/jira.md` if this is logged.

*Exit: no `flogo-connectors` version is eligible; `flogo-vscode` sits in `flogo` with 1.3.5 as
its only eligible version, and its output resolves in `en-us-tib-flogo`; the old connector
workspace is gone.*

#### As built (2026-10-08)

- Steps 1–4 done. `catalog import` does not read `scope.yaml`; only the fetch merge does, so
  step 2 also ran `catalog fetch --family flogo-connectors`: 64 products to
  `in_scope=false (scope_rule)`, 0 added, 0 removed. The `versions.csv` changes are only
  `_status` (163), `_status_date`, `_family` (11) and `convert_eligible` (10).
- Moved 1.3.5 in all four stages. `state.db` keeps the old download and extract paths for
  information only (stages compute paths from the family), and they were rewritten for the
  one row; a backup is at `C:\tmp\state-before-p48.db`.
- Dry runs: `convert` and `reframe` resolve 1.3.5 under `en-us-tib-flogo`, with both trees
  present. `sync` would place it, merged, in `en-us-tib-flogo-userdocs`. No connector
  version had been synced, so no target repo holds connector pages.
- `docs/open-issues.md` has no Flogo entries. Step 5 done by the user (2026-10-08); only
  `en-us-tib-flogo` remains, holding 1.3.5.

---

### Phase 49: An Image Too Long to Publish Gets a Shorter Name — **Built 2026-10-09; runs pending**

**Why.** The BusinessConnect run (2026-10-09) could not publish 11 merged versions: their
paths would pass Windows' 260-character limit under `C:\github\tibco-docs-aem`
(`PUBLISHED_PATH_TOO_LONG`). 39 of the 42 files are pages, and `rename-map.csv` already lets
a person give a page a shorter address. The other 3 are one image,
`GatewayConfiguration/Images/Figure_1_Features_of_TIBCO_BusinessConnect_EDI_Protocol_powered_by_Instream.jpg`
(264 characters published), in EDI Protocol Container Edition 1.5.0, 1.6.0 and 1.6.1. Nothing
can rename an image: `transforms/assets.py` keeps every asset's source path, "never
flattened, never renamed". So those three versions cannot publish at all.

**Measured 2026-10-09**, every non-page file in `output/` and `reframed/`, at its published
length under `C:\github\tibco-docs-aem`: this image is the only one over 260, in 3 versions.
732 in-scope versions are not converted yet, so it will not be the last.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Where** | `convert`, in the asset resolution that writes both the copy and the link | One resolution, two outputs (invariant 13). Renaming at `sync` would mean rewriting Markdown there, and `sync` copies verbatim |
| **When** | Only when the asset's published path would pass the limit; every other asset keeps its source path | The rule stays "never renamed" for all but the files that cannot be published otherwise |
| **How long** | Measure against the layout from `publishing.yaml` plus a root allowance, a new `publishing.yaml` key set to the length of the root the published repos live under | `convert` does not know `sync`'s `--target-dir`; `sync` still checks the real length and still refuses |
| **New name** | Same folder and extension; the name cut to fit, then `-` and the first 8 hex characters of the SHA-256 of the source path | Deterministic, so a re-run produces identical output, and two cut names cannot collide |
| **Reported** | A new note, `ASSET_RENAMED_FOR_LENGTH`, naming the source path and the new one | A renamed file should be findable |
| **Reframe** | No change: it copies the converted tree's assets and links as they are | The new name is already in the converted page |

#### Steps

1. `publishing.yaml`: the root-allowance key, documented in place.
2. `transforms/assets.py`: compute the published length; shorten the target when it is over;
   record the note. Register the code in `reporting/findings.py` and §7.5.
3. Tests: an over-long asset is renamed and its link follows; an asset under the limit is
   untouched; the same input gives the same name twice; two long names that cut to the same
   text still get different names.
4. Docs: the asset rule in `design.md` §6.4 and `architecture.md` §5.5; the `sync` note in
   `user-guide.md` (line ~1356) says the tool now shortens images on its own.
5. Re-run (the user, as `!` commands) `convert`, `reframe`, `sync` for the three EDI versions;
   then check, read-only, that they publish and `validate` is clean.

*Exit: the three EDI Container Edition versions publish; no other asset in the corpus changes
name; `ruff` and the test suite pass.*

#### As built (2026-10-09)

- Steps 1–4 done. The key is `published_root_length: 24`; 0 or a value that is not a whole
  number turns the shortening off, and `catalog validate` names a bad value.
- One rule added while testing: when the file name is too short to cut (the folder alone is
  over), the tagged name would be *longer*, so the source name is kept and `sync` still names
  the file when it refuses the version.
- The register is 89 codes. Three guard tests on the shipped catalog were re-baselined in the
  same change, for the 2026-10-08 and 2026-10-09 catalog edits, not for this phase: scope
  62 → 129 rules, the EOS report 528 → 535 names, retired-and-eligible 123 → 115.
- Step 5 waits for the user's run.

---

### Phase 50: A Topic That Leads Two Pages Can Be Named Per Page — **Built 2026-10-09; runs pending**

**Why.** The BusinessConnect re-run (2026-10-09) left ebXML Protocol Container Edition 1.2.1
and 1.3.0 unpublished. Their page for "Creating a Process Invoker" (265 characters) was given
a shorter name in `rename-map.csv`, and the merge dropped it without a warning. Since Phase 47
one source topic can lead a page in two guides. `rename-map.csv` has one row per page, but
`renames.load` keys the names by source topic alone, so the second row overwrites the first.
`toc_breadcrumb` is keyed the same way, so both rows also show the first guide's breadcrumb.

**Measured 2026-10-09** over every `rename-map.csv` in `reframed/`: 5 versions have a source
topic that leads more than one page, 30 rows in all.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Key** | A topic that leads one page stays keyed by `old_path`. A topic that leads several is keyed by `old_path` plus the page's computed name, written to a new `page_key` column | The computed name comes from the converted tree alone, so it is stable across runs; existing maps keep working unchanged |
| **Ambiguous rows** | A row for a shared topic with no `page_key` (every map written before this phase) pins nothing and warns `RENAME_MAP_AMBIGUOUS`, naming the rows | Guessing which page a name meant could move the wrong page's URL |
| **Breadcrumb** | Written per page, from that page's own place in the TOC | Two rows showing the same breadcrumb hide which page is which |

#### Steps

1. `reframe/renames.py`: write `page_key` for shared topics; `load` returns per-page keys;
   breadcrumbs per page. `packer.override` and the driver's refused / unmatched checks use the
   new key.
2. Register `RENAME_MAP_AMBIGUOUS` in `reporting/findings.py` and §7.5.
3. Tests: two pages led by one topic take two different pinned names; an old map without
   `page_key` warns and pins neither; a topic leading one page behaves exactly as today.
4. Docs: `rename-map.csv` in `user-guide.md` (line ~1065) and `design.md`.
5. Re-run `reframe` (the user) for the 5 versions; write the BusinessConnect name into the new
   row; then `reframe` and `sync` for ebXML 1.2.1 and 1.3.0; check read-only.

*Exit: ebXML Container Edition 1.2.1 and 1.3.0 publish; the other 3 versions merge to
identical trees; `ruff` and the test suite pass.*

#### As built (2026-10-09)

- Steps 1–4 done. `page_key` is the last column, so a sheet saved before it reads unchanged.
  A topic that leads one page keeps its plain key, so every existing map, its digest and the
  copy in `state.db` are unchanged, and no version re-merges because of this phase.
- `design.md` has no `rename-map.csv` section; the rule is documented in `user-guide.md` only.
- Step 5: `page_key` was written by hand into the two shared rows of the ebXML 1.2.1 and 1.3.0
  maps (each row's current path, which is the computed one, since neither pin took effect),
  and `process-invoker.md` onto the ebMS2 row, so one `reframe` applies it. The other 3
  versions with a shared topic keep their maps; they warn `RENAME_MAP_AMBIGUOUS` once on their
  next re-merge, and their pages keep the computed names they already have.

---

### Phase 51: A Merged Help System's Guides Are in Its Subsystems' TOCs — **Built 2026-10-13; runs pending**

**Why.** The Foresight run (2026-10-13, DOCOPS-228) held back Instream 9.2–9.4 and
Transaction Insight 5.4–6.0, on a reading of the *reframed* trees: 89–98% and 50–78% of their
pages in `unfiled/`. That overstated it. Merging packs listed topics into few pages and leaves
each orphan as its own page. **Corrected, measured on the converted trees:** Instream 9.4.0's
navigation had 778 entries, 394 of them from the subsystems' copies, which are the older 9.3.0
build. They were appended at the end as 14 sections all titled "TIBCO Foresight® Instream®",
while the master's current pages sat in `unfiled/`. Transaction Insight lost nothing: 821
entries, 26% unfiled, and its subsystems are separate guides.

**Cause, read 2026-10-13.** These are Flare runtime-merged outputs. The master's
`Data/HelpSystem.xml` lists its subsystems in `<Subsystems><Url Source=…mcwebhelp TocPath="">`,
and its TOC places each one as a node `{i:15,r:1,m:0}`, where `m` indexes that list. The chunk
file maps those ids to a `.flprj` key (`/../../../../foresight_shared/foresight_shared.flprj`).
`flare_toc._node` reads only `i` and `n`. `_project()` turns the key into a sub-project, and
`flare.py:948-951` drops the node with `TOC_SUBPROJECT_UNPLACED`; placing it was never
attempted. Each subsystem's own TOC lists only its own guide (EDIWrap: 3 entries of 474 `.htm`),
so the master's guide topics are reached by no TOC and become orphans (`flare.py:896-907`).
Each subsystem is also converted as its own root. In Instream 9.4.0 each one carries a full
copy of the guides from an older build: it says 9.3.0, and the master says 9.4.0.

**Measured 2026-10-13** over the html-to-md cache (`cache/pub`, every docsite package): 31 roots
place a subsystem through a `.flprj` node, in two shapes.

| shape | versions | today |
|---|---|---|
| **Shared library**: the subsystem TOC lists a few of its pages; the guides live in the master (Instream: 3–228 of 467 listed, 362 also in the master) | Instream 9.3.0, 9.4.0 | 90% of topics unfiled; half the navigation from the stale copies; held |
| **Self-contained**: the subsystem TOC lists nearly all its own pages, none shared (Control Plane 1.17.0: 25–63 of 29–70 listed, 0 shared) | Transaction Insight 5.5.0, 6.0.0 (held); ibi FOCUS 9.3.4–9.3.8 (published); Control Plane 1.3.0–1.17.0, TIBCO Platform 1.1.0, Platform CLI 1.2.0, iProcess Engine 11.9.0–11.10.0 (all not started) | Every page converts, as the subsystem's own unit; only its place in the master's navigation is lost |

No version published before this run lost pages to this cause. **Instream 9.2.0 and Transaction
Insight 5.4.0 are not merged.** Their unfiled guides (analyzer-user-guide, SE-user-guide, …) are
named by no TOC at all, so this phase does not change them; see step 6.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Placing a merge node** | Resolve `m` to `<Subsystems>[m]`, read that root's TOC, and splice its tree in at the node | That is what the Flare runtime does when a reader opens the help |
| **Which copy a spliced entry points at** | The master's own file at the same relative path; the subsystem's file only where the master has none | The master copy is the current build; the Instream subsystems carry a stale one. Transaction Insight's `fsp_archive` and `fsp_opmon` are mostly separate guides with no master copy |
| **A subsystem listed in `<Subsystems>`** | Not converted as its own unit. Its files feed the master, as above | Converting it publishes each guide up to 14 more times, from an older build |
| **A merge node that cannot be resolved** (no `m`, index out of range, root missing) | Keep today's behaviour: drop the node and report `TOC_SUBPROJECT_UNPLACED` | No guessing; the finding already names it |
| **Links into `Subsystems/X/…`** | Rewritten to the master path when the master copy is the one converted | Otherwise a link points at a page that is no longer published |

#### Steps

1. `engines/flare_toc.py`: keep `m` on `TocNode`; `read_manifest` reads `<Subsystems>` (Source
   and TocPath).
2. `engines/flare.py`: in `_plan` / `_tocs`, splice each resolved subsystem TOC at its node, with
   paths re-rooted to the master; file entries against the master's documents first. Skip
   subsystem roots listed in the manifest from both conversion and the parent's exclusion.
   Rewrite cross-root links.
3. Tests: a fixture with a master and two subsystems, `m:` nodes and a `.flprj` key. The spliced
   guides are in the nav. A topic with a master copy comes from the master; one without comes
   from the subsystem. No subsystem converts on its own. An out-of-range `m` still reports
   `TOC_SUBPROJECT_UNPLACED`. Update `test_flare.py:1476-1492` to match.
4. Regression: re-convert ibi FOCUS 9.3.4–9.3.8 to a scratch folder and diff against
   `output/`. Expect the same pages, with the HTML5 Charts guide moved to its place in the
   navigation. Convert Control Plane 1.17.0 from the cache the same way and check that each
   capability guide sits where the master places it.
5. Docs: the merged-help rule in `user-guide.md` (Flare section, near the `unfiled/` paragraph)
   and `design.md`; register nothing new unless step 2 needs a finding.
6. Instream 9.2.0 and Transaction Insight 5.4.0: check whether any landing page or the docsite
   links the untocced guides. Record the call in `docs/open-issues.md`: publish without them,
   or treat them as a separate fix.
7. Runs (the user): `convert --force`, `reframe` and `sync` for Instream 9.3.0 and 9.4.0 and
   Transaction Insight 5.5.0 and 6.0.0; then `validate`, checked read-only.

*Exit: every TOC entry of the four versions resolves to the master's current page, each guide
once; ibi FOCUS 9.3.4–9.3.8 keep every page and URL; `ruff` and the test suite pass; DOCOPS
gets a new sub-task linking DOCOPS-228. (Was "under 15% unfiled", which assumed the unfiled
pages were Instream's own. About 900 are other products' guides its TOC never lists.)*

#### As built (2026-10-13)

- Steps 1–6 done. `TocNode.merge` and `Manifest.subsystems` in `flare_toc.py`. In `flare.py`,
  `_merged_subsystems` finds each subsystem a master's TOC places, `units()` drops it, and
  `_spliced` / `_rerooted` splice its TOC in. A new `naming_roots` hook (`base.py`, used by
  the driver) keeps subtree names computed over all roots, so no URL moves.
- Two rules found on real trees that the plan did not have. **Grouping:** a merge node that
  is the only child of a labelled entry is replaced by the subsystem's entries (Instream).
  One with siblings keeps several entries under its own label (ibi FOCUS HTML5 Charts:
  18 entries). **Repeated unlisted pages:** an unlisted subsystem page an earlier subsystem
  already holds is skipped. Instream's 13 subsystems repeat 87 stale pages each.
- Trials in a scratch workspace (`--root`, so nothing reached `cache/state.db`; plain
  `convert --input` records against the catalog row and is not safe for this):
  - Instream 9.4.0: 8,094 to 1,748 topics, 764 entries, 1 dropped node.
  - Instream 9.3.0: 8,381 to 1,845 topics.
  - Transaction Insight 6.0.0: 1,117 to 1,093 topics.
  - Transaction Insight 5.5.0: 1,315 to 1,200 topics.
  - ibi FOCUS 9.3.8: every URL kept except 4 function pages (HEXTR, HMASK, MIRR, XIRR),
    whose subsystem copy is dropped for the master's. The 2 legacy `unfiled.md` pages are
    also gone, and HTML5 Charts sits in place.
  - Control Plane 1.17.0 (from the cache): the capability guides sit under "Managing
    Capabilities".
- Step 6: Instream 9.2.0's unlisted pages are the same other-product guides; publish. In
  Transaction Insight 5.4.0 the release notes (also a PDF) and a 43-page hotfix addendum are
  in no TOC and linked from nowhere; publish, with the addendum recorded in `open-issues.md`.
- Full suite: 2,219 passed. One failure is not from this phase:
  `test_the_shipped_report_retires_the_measured_set` expects 115 retired, and the catalog now
  gives 112 after the 2026-10-12 ineligibility commits. It fails at HEAD too, and needs a
  re-baseline.
- **Flare's `_1` rename** (added after the first real re-run, 2026-10-13). Instream 9.4.0's
  Business Rules guide still came from the subsystem: the master writes 68 of those pages as
  `<stem>_1.htm`, and the subsystem's TOC names `<stem>.htm`. 64 of the pairs differ in text.
  A subsystem page's master copy is now the same path or its `_1` rename. That is used for
  the TOC entry, the copy skip and the link alias. With it, 11 of 764 entries still point
  into a subsystem. About 9 of those have no master equivalent. 2 have master copies under
  `_2` / `_3` and are deliberately not matched, because a higher number can be a different
  topic with the same name. ibi FOCUS 9.3.8 and Control Plane 1.17.0 are unchanged by it.
- Step 7, and re-converting ibi FOCUS 9.3.4–9.3.8 under this rule, are the user's runs.

---

### Phase 52: Letter Case the Source Gets Wrong — **Done 2026-10-14**

**Why.** Two failures from the 2026-10-14 run of the Flogo, BusinessWorks, Fulfillment and
MFT families, both about names that differ only in letter case:

1. **Product and Service Catalog 5.1.0 publishes 399 broken images.** Its topics link
   `html-opd/...` and the folder is `html-OPD/`. Windows resolves it, and AEM, on Linux,
   will 404. `validate` reports each one as an error. `design.md` §6.4 step 6 chose to
   check and not correct case, because the corpus held 14 such references. One version
   now holds 399.
2. **MFT Platform Server for z/Linux 8.1.0 is refused at extract.** The ZIP holds
   `SourceSansPro-Regular.otf` and `sourcesanspro-regular.otf` in one folder, which
   Windows writes to one file. Extract refuses any such package, by design, so nothing
   is guessed.

#### Decisions

| decision | choice | why |
|---|---|---|
| **An asset reference spelled in the wrong case** | Emit the file's on-disk spelling, as page links already do (R5-06), and copy the file under that spelling. Still counted, now as corrected | The page-link rule is the same problem, already solved. Uncorrected, the link breaks on publish |
| **Two ZIP members that differ only in case** | Extract keeps one when the two are byte-identical, or when both sit under a skin path (`Resources/Stylesheets`, `Skins`, …) that is never published. Any other pair still refuses the package | Neither case loses content. Anything else is a real choice between two files, and stays a human's |
| **Reporting** | A new note for each tolerated pair, naming both members and which was kept | Nothing silent |

#### Steps

1. `transforms/assets.py`: on a case mismatch, emit and copy under the on-disk spelling
   from `_case_differs`' listing walk; keep the count. Update `design.md` §6.4 step 6.
2. `extractor/`: on a case-only clash, compare the two members (CRC and size from the ZIP
   directory); keep the first if identical or both skin, record the note, and otherwise
   refuse as today.
3. Tests for each rule, including the refusal that remains.
4. Runs (handed over 2026-10-14): `extract --force` for z/Linux 8.1.0, then convert,
   reframe and sync it; `convert --force`, reframe and sync for Product and Service
   Catalog 5.1.0. Then `validate`.

*Exit: PSC 5.1.0 validates with no image errors; z/Linux 8.1.0 publishes; `ruff` and the
suite pass.*

#### As built (2026-10-14)

- **Extract** (`safe_unzip.py`, `unpacker.py`): a case-only pair with the same CRC-32 and
  size writes once and records `ZIP_CASE_DUPLICATE_SKIPPED`. The skin half of the decision
  was not built. The one package needing the rule has identical members, and letting
  through two *different* files because of where they sit would choose content for a human.
- **Convert** (`transforms/assets.py`): `_on_disk` returns the filesystem's spelling, and
  the link and the copy use it.
- **A second cause, found on the run.** After convert was fixed, the reframed pages still
  read `html-opd/`. Reframe lower-cases every asset folder (`asset_destination`, the
  ActiveSpaces fix), and a carried legal page had already created `html-OPD/` in the
  staging tree, so on Windows the copy landed there. `page_folders` now maps each page
  folder case-folded to its spelling, and `asset_destination` takes that spelling when an
  asset's folder matches one. Both callers, the copier and `pages.rewrite_links`, get the
  same map.
- Runs: z/Linux 8.1.0 extracted (1 duplicate skipped), converted, reframed and published;
  0 validate errors. PSC 5.1.0 re-converted and re-merged (`--force`); validate went from
  399 errors to 0.
- Suite: 2,223 passed; the one failure is the catalog re-baseline noted under Phase 51.

---

### Phase 53: What the TIBCO-Wide Sync Could Not Publish — **Planned 2026-10-14**

**Why.** The first `reframe --bu tibco` and `sync --bu tibco` (2026-10-14, logs
`scratch/tibco-reframe.log`, `scratch/tibco-sync.log`) held back 7 versions for two
reasons:

1. **Messaging Manager 3.1.1 and 4.0.0 fail the merge self-check.** The user guide's
   msgmx command summary has three topics titled `!`, `/` and `#`. A heading that is
   only punctuation slugs to nothing (`utils/anchors.anchor_run` returns `""`), all three
   land on `users-guide/getting-started.md`, and `_anchors` fails the page for repeating
   `""`. The check is right: AEM derives an anchor from the heading text, so no link can
   reach a section headed `!`.
2. **5 versions publish paths over 260 characters** under `C:\github\tibco-docs-aem`
   (`PUBLISHED_PATH_TOO_LONG`). `sync` names the first file per version; all of them,
   measured 2026-10-14 against each merged tree:

   | version | over 260 | longest |
   |---|---|---|
   | Service Grid 3.4.3, 3.4.4 | 11 pages each | 364, under `running-enterprise-deployment-health-check-using-2/` |
   | Service Grid 3.4.3, 3.4.4, API reference | 1 tree each | 276, `AttributedURI.html` |
   | BusinessEvents Enterprise 6.3.2 | 6 pages | 307 |
   | BusinessEvents Enterprise 6.4.0 | 4 pages | 307 |
   | Runtime Agent 5.13.0 | 3 pages | 280 |

   TRA 5.13.0 still has the copy an earlier sync published, so it serves stale help until
   it publishes again.

Service Grid's API reference is four javadoc trees under
`html/Mediation-Java-API-Reference/mediation_api/javadoc/` (plus the Admin web service
tree). Each tree is named by its whole path, so one is
`mediation-java-api-reference-mediation_api-javadoc-com.tibco.amf.platform.runtime.extension`,
91 characters before the javadoc's own package folders start.

Not in this phase: 7 BW plug-in versions (AWS Common Services 6.0.0–6.1.0, Files 8.3.0,
Oracle E-Business Suite 6.1.2, Oracle Fusion Cloud 6.0.0) are `convert-failed`, "nothing
converted (0 units)", and are counted in DOCOPS-122.

#### Decisions

| decision | choice | why |
|---|---|---|
| **A topic whose heading slugs to nothing** | It leads a page of its own and is never absorbed into another. Links to it go to the page, with no fragment | A section headed `!` has no anchor anywhere, so it can only be reached as a page. Rewriting the heading would change what the doc says |
| **Over-long pages** | No code. Shorter names go into each version's `rename-map.csv`, as for BusinessConnect (Phases 49–50). I draft them in `scratch/tibco-rename-proposals.csv` for the user's review first | A page name is its URL, and the tool leaves URLs to a person. Most of the 35 share a few long parent folders, so renaming those parents shortens the rest |
| **An over-long API tree name** | When any tree in a version would publish a path over the limit, every tree in that version is named by its first and last segments (`mediation-java-api-reference-com.tibco.amf.platform.runtime.extension`, 276 → 254). If two trees end up with the same name, the version keeps its current names and `sync` still refuses it | Uniform within a version, as `_named` already is. Measured with `published_root_length`, as Phase 49 does, so `convert`'s `url_map` and `sync` reach the same name |
| **Reported** | A note when a tree is named short, naming both names | A renamed folder should be findable |

#### Steps

1. `reframe/packer.py`: a topic whose `anchor_run` slot is `""` starts a page and ends it.
   Test: the three msgmx topics become three pages and the audit passes; a page with no such
   topic merges exactly as today.
2. `sync/apirefs.py`: the short-name rule in `_named`, with the length measured from
   `publishing.yaml`; register the note in `reporting/findings.py` and §7.5. Tests: an
   over-long version gets short names and `url_map` agrees with them; a version under the
   limit is unchanged; a collision keeps the long names.
3. Draft `scratch/tibco-rename-proposals.csv` (35 rows, old and new path, length before and
   after) for the user's review. Once approved, write the names into the five versions'
   `rename-map.csv`.
4. Docs: the boundary rule in `design.md`; API tree names in `architecture.md` and
   `user-guide.md`.
5. Runs (the user, as `!` commands): `reframe` for Messaging Manager 3.1.1 and 4.0.0 and the
   five renamed versions; `convert --force` and `reframe` for Service Grid 3.4.3 and 3.4.4;
   then `sync --bu tibco` and `validate`. Then I check the results without writing anything.

*Exit: all 7 versions publish; no other version's API tree name or page layout changes;
`ruff` and the suite pass.*

---

### Phase 54: A Release-Notes Root That Copies the Main Guides — **Done 2026-10-15**

**Why.** The Data Management run (2026-10-15, logs `scratch/data-management-*.log`)
found Flare packages whose `relnotes/` output root holds the whole guide set as well as
the release notes. Flare built that target with the full project instead of only its
TOC's topics. The release-notes TOC lists only `Release-Notes/` and `_templates/`; every
other page in the root is an orphan, so Phase 43 moves it to `unfiled/` and it is
published there. Measured against `output/`:

| version | relnotes orphans | under a folder its TOC never enters, also a main-guide folder | left |
|---|---|---|---|
| MDM Studio 6.1.1 | 922 | 913 (Installation 26, Process-Designer 189, Repository-Designer 274, Rulebase-Designer 311, UI-Builder 113) | 8 `Release-Notes/`, 1 `_templates/` |
| MDM Studio 6.0.0 | 901 | 896 | 5 `Release-Notes/` |
| MDM 9.3.2, 11.1.0, 11.0.0; Studio 6.1.0, 5.2.0; GDSN 4.0.0 | 0–12 | 0 | unchanged |

MDM 10.0.0 had two such copies (`relnotes/`, `Custom-installation/`) and MDM Studio 5.3.0
one. The user made both ineligible instead (2026-10-15).

The copies are not byte-identical to the main guides: each target was built separately,
with its own generated pages (`diff -r` differs on ~1,200 files for Studio 6.1.1). Page
names match; byte comparison cannot be the test.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Which orphans are copies** | An orphan under a top-level folder of a secondary output root when (a) the version's TOC lists no page under that folder in that root, and (b) another output root of the version has a folder of the same name with pages the TOC lists | The user's description: the root should hold only what its TOC holds. Folder-level, not page-level: a page the main guide also leaves unlisted is still part of the copied folder. Genuine orphans in folders the TOC does enter (`Release-Notes/Known-Issues123.md`) are untouched |
| **What happens to a copy** | Dropped, not moved to `unfiled/` | It is a build artefact, not content its authors hid |
| **Links, `csh.yml`, `301.yml` into a copy** | Retargeted to the same path in the listed root when that page exists; otherwise as a Phase 43 move to nothing: links break and are listed, identifiers keep the copy's twin folder, redirect rows are dropped | The copy and its twin are the same page; a reader landing on either wants the listed one |
| **Reported** | One note per version: the root, the folders dropped and the page count | Nothing silent |

#### Steps

1. `converter/orphans.py`: in `_shelve`, before the move, find the copy folders by the rule
   above and drop their orphans; retarget references as decided. Register the note in
   `reporting/findings.py` and §7.5.
2. Tests: a relnotes root with a copied guide folder drops it and keeps its genuine
   release-notes orphan; a folder the root's TOC enters is never dropped; a folder with no
   listed twin elsewhere is shelved as today; a link from a release-notes page into the copy
   lands on the listed page.
3. Docs: the rule beside Phase 43 in `architecture.md` §5.1.4 and `user-guide.md`.
4. Runs (the user, as `!` commands): `convert --reshelve-orphans` for Studio 6.1.1 and 6.0.0
   (no re-download needed), then `reframe` and `sync` for the family. The sync swaps each
   version folder wholesale, so the published copies go. Then I check the results without
   writing anything.

*Exit: Studio 6.1.1 and 6.0.0 publish without the copied folders; no other Data Management
version's output changes; `ruff` and the suite pass.*

#### As built (2026-10-15)

- `converter/orphans.py` `_copies`: the folder gate as decided, then page by page: an
  orphan in a copied folder is a copy only when the same path exists in the twin folder
  (listed or not). One without a twin is shelved as before, so nothing is lost on a guess.
  A copy goes where its twin goes; `Reshelved.paths` carries both kinds of move into
  `output_map`. Note `ROOT_COPY_DROPPED`.
- **Step 4 changed.** `--reshelve-orphans` finds no Unfiled node in a tree already
  shelved, so it cannot reach these copies. Studio 6.1.1 and 6.0.0 need `convert --force`
  (their extracted trees are still on disk).
- Suite: 2,227 passed; the one failure is the catalog re-baseline noted under Phase 51.
- Runs: Studio 6.1.1 and 6.0.0 re-converted, re-merged and published. 913 and 896 copies
  dropped, as measured; 1,006 → 93 and 988 → 92 merged pages. 4 and 2 pages in the copied
  folders had no twin and are shelved. No other version re-merged.

---

### Phase 55: Verify — Nothing Lost Between docs.tibco.com and stg-docs.ibi.com — **Built 2026-10-23; pilot run, rollout pending**

**Why.** ibi docs are converted and published through AEM to stg-docs.ibi.com. The
business needs evidence that **no topic, text or image was dropped**, and that **the
table of contents keeps its structure** (entries, parents, order), from the old site to
the staging site. Today nothing compares content:

- `validate` checks that links, images and the AEM files exist, not that the text is all there.
- `reframe/audit.py` checks word counts and TOC reachability inside the merge only.
- `ORIGIN_PAGE_UNMAPPED` (`origins.py`) checks page coverage against the live sitemap, not content.
- Nothing reads what stg-docs.ibi.com actually serves.
- The predecessor's `html-to-md/scripts/compare_html_md.py` passes a page at 20% of its text, which is too loose to prove anything.

User decisions (2026-10-22): stg-docs.ibi.com needs no login. The baseline is the local
downloaded HTML for every page, plus a sample of live docs.tibco.com pages. Start with one
pilot product.

A new command, `docushift verify`, makes three comparisons:

```
live docs.tibco.com --(C: sample)--> downloaded HTML --(A: every page)--> Markdown in ibi-docs-aem --(B: every page)--> stg-docs.ibi.com
```

**Known drops are not findings.** The tool already records intentional drops in `state.db`:
`NAV_NODE_DROPPED`, `TOC_SUBPROJECT_UNPLACED`, `ROOT_COPY_DROPPED` and `TOC_ORPHAN`. A topic
with one of these codes is classed as a **known drop**, not as missing. `TOC_ORPHAN` pages are
published under `unfiled/` but have no menu entry (Phase 43), so the report lists them
separately for a decision instead of hiding them.

**A. Old page vs. converted page (local, every page).** `output_map` gives source to
output, and `reframe.yml` / `redirects.yml` give output to merged page. For each source topic:

1. **Topic:** it reaches a published page or is a known drop. Otherwise `VERIFY_TOPIC_MISSING`.
2. **Text:** both sides are normalised. Normalising strips markup and the chrome (with the
   engines' own content selectors), lowercases, collapses whitespace, and evens out quotes and
   dashes. Then the text is cut into 8-word shingles. Source shingles must appear somewhere
   in the target page, so a merged page needs no special handling. If at least one whole
   source sentence is missing, the result is `VERIFY_TEXT_DROPPED`, listing the missing
   sentences. Coverage % is reported but does not decide anything.
   - Hidden source text (Flare dropdowns, togglers, popups) counts on both sides.
   - Tables are compared cell by cell.
   - Text the converter rewrites on purpose (expanded variables, inlined snippets,
     generated titles) is allowlisted up front from the conversion settings.
3. **Images:** each source `<img>` is matched by content hash, so a renamed file still
   matches. It must be referenced on the target page and present in the repo; otherwise
   `VERIFY_IMAGE_MISSING`.
4. **Counts** of headings, tables, code blocks and list items are reported, never flagged.
5. **TOC structure, old TOC vs. `toc.yml`:** the old TOC is rebuilt with the readers
   conversion already uses (`engines/flare_toc.py`, `engines/webworks_toc.py`, DITA/DocBook
   nav). It is compared with `toc.yml` entry by entry on parent, sibling order and title. An
   entry whose topic was merged matches if it points at the merged page's `#anchor`. A
   regrouping recorded in `reframe.yml` is not flagged.

**B. Converted page vs. stg-docs.ibi.com (every page).**

0. B compares against the `ibi-docs-aem` commit staging was published from, not the latest
   one. Otherwise every later edit would read as a loss. If that commit is unknown, B's text
   findings drop to warnings and the report says why.
1. Each page's staging URL is derived from its `toc.yml` position, not its repo path (see the
   probe below). A non-200 response is `VERIFY_PUBLISHED_PAGE_MISSING`.
2. The local Markdown text must appear in the served main content; otherwise
   `VERIFY_PUBLISHED_TEXT_DIFF`. This catches AEM rendering drops such as raw-HTML
   tables, includes and snippets.
3. Every `<img>` on the served page must return 200 and match the local file. Matching is
   by byte hash, or by dimensions/perceptual hash if AEM serves resized renditions.
   Otherwise `VERIFY_PUBLISHED_IMAGE_BROKEN`.
4. **TOC structure, `toc.yml` vs. served menu:** same comparison as A5, with the
   `VERIFY_PUBLISHED_TOC_*` codes. A5 and B4 together cover old TOC → `toc.yml` → staging
   menu, so a fault is pinned to conversion or to AEM.

**C. Live docs.tibco.com vs. downloaded copy (sample).** About 20 pages per version are
sampled from the origin URLs (`origins.py` / `301.yml`). A text gap against the extracted
HTML is `VERIFY_LIVE_DRIFT`, meaning the download was not what readers saw. A page served as
the SSO login page (`_AUTH_MARKERS`, `discovery/client.py`) is "not checkable", not drift.
The download date is shown so an update on the live site can be told apart from a loss.
Page-level coverage against the live sitemap stays with `ORIGIN_PAGE_UNMAPPED`.

All fetching is throttled and cached under `cache/verify/`, so a re-run costs nothing.

#### Decisions

| decision | choice | why |
|---|---|---|
| **When text counts as dropped** | At least one whole source sentence missing from the target. Coverage % is shown, not used to decide | One changed word on a 60-word page costs ~15% of 8-word shingles, so a 99% cutoff would flag every short page |
| **Merged pages** | Source text must appear *somewhere* in the merged target | No section-by-section alignment is needed, and a merge cannot hide a drop |
| **Known drops** | Read from the findings already in `state.db`; not re-flagged | They were decided when they happened; re-flagging them would bury real losses |
| **TOC check** | Structure (parent, order, title) at both hops, not just "is it present" | An entry can exist under the wrong parent or out of order, and a presence check would pass it |
| **Staging baseline** | The published commit, not HEAD | Edits since publishing are not losses |
| **Staging host** | New key `verify_base_url` in `config/publishing.yaml`, apart from `publish_base_url` | `publish_base_url` (empty, `config.py:62`) drives link rewriting; the check must not change links. The predecessor only knew `stg-docs.onebx.com` |
| **Severity** | Errors: `VERIFY_TOPIC_MISSING`, `VERIFY_TEXT_DROPPED`, `VERIFY_IMAGE_MISSING`, `VERIFY_TOC_ENTRY_MISSING`, `VERIFY_PUBLISHED_PAGE_MISSING`, `VERIFY_PUBLISHED_IMAGE_BROKEN`. Warnings: `VERIFY_PUBLISHED_TEXT_DIFF`, `VERIFY_PUBLISHED_ALT_DROPPED`, `VERIFY_PUBLISHED_CALLOUT_UNRENDERED` (both added by the probe), `VERIFY_TOC_MOVED`, `VERIFY_TOC_ORDER`, `VERIFY_LIVE_DRIFT`. Note: `VERIFY_TOC_TITLE_CHANGED`. `VERIFY_PUBLISHED_TOC_*` mirror the A5 severities | Loss is an error; a change a person may have intended is a warning. Errors set exit code 1, as `validate` does. Pilot tuning may move a code, recorded here |

#### Steps

0. **Read-only probe** (me): fetch one stg-docs.ibi.com page and one image, and find out:
   - the repo-path → URL pattern and the main-content selector, and that there is no login;
   - how the menu is built (in the page HTML, a nav JSON endpoint, or JavaScript that needs a
     headless browser) and whether it loads in full;
   - whether AEM serves the original image bytes or resized renditions;
   - whether the converter copies image bytes unchanged;
   - which `ibi-docs-aem` commit staging reflects.
   The findings are written into this phase before building.
1. `src/docushift/verify/`: `text.py` (normalise, shingles, sentences), `images.py`,
   `toc.py` (tree comparison for A5 and B4), `driver.py`. Then A, with tests on small fixtures:
   - a merged page, a renamed image and a dropped paragraph;
   - a moved TOC entry and a reordered one;
   - a known-drop topic;
   - a clean fixture, and one with only known drops, that both produce no findings.
2. `published.py` (B) and `live.py` (C), with fetch tests on recorded responses.
3. `cli.py`: `verify --target-dir --product [--skip-published] [--live-sample N]`, next to
   `validate`. Register the codes in `reporting/findings.py` under a new Verify stage and in
   §7.5.
4. Output: `reports/verify-<product>.csv`, one row per old page. Columns: old URL, local
   source, new path, staging URL, text %, missing-sentence count, images found/expected, TOC
   parent and position matched, published status, skip reason, missing sentences. Also a
   short HTML summary of the lowest-scoring pages, linking each old and new page.
5. **Pilot** (the user, as a `!` command): `docushift verify --product <pilot> --target-dir
   C:/github/ibi-docs-aem`. We review the CSV together, then tune chrome stripping and the
   allowlist.
   - Mutation check: in a scratch copy, delete a paragraph and an image reference, and move a
     `toc.yml` entry under another parent. All three must be flagged.
   - Spot-check about 10 pages and one guide's menu by eye, old against staging.
6. Roll out to every ibi product. Summarise in plain language: pages and images checked,
   what is missing, what needs a decision.
7. Docs: the command in `user-guide.md`, the stage in `architecture.md`, the comparison rules
   in `design.md`. Jira: a DOCOPS sub-task, with `docs/jira.md` Handoff and Log updated.

*Exit: the pilot's report is reviewed with no unexplained finding; the mutation check flags
all three; every ibi product is verified and summarised; `ruff` and the suite pass.*

#### Probe (2026-10-22, pilot ibi™ AI Assistant 9.3.8)

The pilot is 24 pages in `en-us-ibi-webfocus-userdocs/en-us/ibi-ai-assistant/online-help/9-3-8`.
The probe read `home.html` and `user_guide/chapter-2.html`.

| question | answer |
|---|---|
| Login | None. Pages are served openly. An unknown path returns the docs home page with HTTP 200, not a 404, so "page missing" must be detected by content (title/H1), not status |
| URL pattern | `https://stg-docs.ibi.com/us/en/<product>/<doc-class>/<version>/…` (`en-us` → `us/en`). Below the version, the path follows **`toc.yml`**, not the repo: a top-level entry is `<page-stem>.html` (`_templates/Home.md` → `home.html`), and a child is `<parent-page-stem>/<page-stem>.html` (`installation/overview.md` under `_templates/installation_guide.md` → `installation_guide/overview.html`). Deeper levels and anchors are still to be confirmed in the pilot |
| Menu | Rendered in the page HTML, fully expanded (all 23 entries of the online-help `toc.yml`, matching titles and order). No headless browser needed. Each doc-class (release information, user guides) has its own menu |
| Images | Served from `/content/dam/ibi/us/en/<product>/<doc-class>/<version>/<repo path>`, keeping the repo's folder and file name (`webfocus-aiassistant/images/hub-welcome_324x734.png`) |
| Converter image bytes | Unchanged: 18 of 18 images in the repo match the extracted source by SHA-256 |
| Staging image bytes | Unchanged: `hub-welcome_324x734.png` from staging matches the repo copy by SHA-256. AEM serves originals, so B3 compares by byte hash |
| Published commit | The page footer shows "Last published : Oct 15, 2026". The product's only content commit is `3ee14c2c` (2026-10-06), so staging serves that commit. The deploy state is kept in a cloud bucket we cannot read (`last_deployed_sha.txt`), so `verify` takes the last commit touching the product **before the page's "Last published" date** |
| Main content | `main#section-topic div.topic-renderer__content`: the article body only, one `div.cmp-text` per block. Everything else is chrome (the `cmp-navigation` menu, breadcrumb, "In this article", feedback, PDF/share/print, the authoring modal, prev/next). The page path is in `main[data-page-path]` (`/content/ibi/us/en/…/user_guide/chapter-2`) |
| Menu markup | `nav.cmp-navigation` → nested `ul.cmp-navigation__group` / `li.cmp-navigation__item--level-N` / `a.cmp-navigation__item-link`. Parent entries with a page are links too. B4 reads this |
| Spot check, chapter-2 | 4 images (source 4, Markdown 4, staging 4); 3 tables (Markdown 3, staging 3); headings in the same order. The caption "A typical answer…" has no picture under it at **every** step, source included, so it is a gap in the source and not a loss |
| **Alt text dropped** (confirmed) | Staging serves no `alt` on 2 of the 4 images in chapter-2 (`hub-slash-menu`, `hub-context`); the Markdown has alt text for all 4. The two are the only ones on the page whose alt contains `⌘` or `:`, a guess the pilot tests on all 18 images. B adds **`VERIFY_PUBLISHED_ALT_DROPPED`** (warning): an image whose Markdown alt text is missing on staging |
| **Note boxes not rendered** (confirmed; fixed by Phase 56) | All 5 GFM alerts in chapter-2 (`> [!TIP]`, `> [!NOTE]`) render as a plain quote holding an empty link (`<a class="xref" data-attr-keyref="!TIP"></a>`). The text survives; the "Tip"/"Note" label and the box are gone. Every converted note uses this syntax (`transforms/callouts.py`; ~1,700 in the corpus, `architecture.md` §5.1). The predecessor wrote `> **Note:**`, which AEM shows as a bold label. B adds **`VERIFY_PUBLISHED_CALLOUT_UNRENDERED`** (warning), one per page with the count. The fix (a different syntax from the converter, or GFM alert support in AEM) is a decision for the user and the AEM owners, outside this phase |


#### As built (2026-10-23)

- `src/docushift/verify/`: `text.py` (blocks, normalising, sentences, 8-word shingles),
  `images.py`, `toc.py` (`by_page` for A5, `by_title` for B4), `fetch.py` (throttled,
  cached under `cache/verify/`), `published.py` (B), `live.py` (C), `driver.py`,
  `report.py`. `docushift verify --target-dir [--product] [--version] [--skip-published]
  [--live-sample N] [--base-url] [--refresh]`. `state.py` gains `latest_counts`;
  `publishing.yaml` gains `verify_base_url: "https://stg-docs.ibi.com"`.
- 20 codes under a new `verify` stage (§7.5). Two more than planned:
  `VERIFY_TOC_UNCHECKED` and `VERIFY_TOPIC_UNFILED`, and `VERIFY_LIVE_UNCHECKABLE` for
  the sign-in case.
- **Changed from the plan:**
  - **Known drops are per topic only where provable.** The conversion's drop findings
    are per-version counts with no path (`NAV_NODE_DROPPED` "58 node(s)"), so they cannot
    excuse one topic. A page under `unfiled/` is an orphan (`VERIFY_TOPIC_UNFILED`). A TOC
    row with no page, or repeating its parent's page, is skipped. Anything else is
    `VERIFY_TOPIC_MISSING`, with the version's recorded drop counts in the message.
  - **Staging URLs come from the served menu, not from a rule.** The menu is read once
    per version and matched to `toc.yml` by title, which gives each page's URL.
  - **The old-TOC check (A5) reads Flare only.** Other engines get `VERIFY_TOC_UNCHECKED`.
    96 ibi versions are recorded as Flare; DITA, DocBook and WebWorks readers are a
    follow-up.
  - **The supporting counts (A4) are not built.** Merged pages make heading and table
    counts differ by design, so as warnings they would only be noise.
- **Deliberate converter changes, applied up front:**
  - the Flare landing page is cut at the converter's own `PORTAL_BLOCKS` and stripped of
    `LANDING_CHROME`;
  - each engine's `CHROME_SELECTORS` are removed inside the container;
  - the help skin's pictures (`Skins/`) are not content;
  - HTML comments are not text, and Markdown inline code is read verbatim.
- **Pilot, local (2026-10-23):** ibi™ AI Assistant 9.3.8, 24 old pages, **0 findings**:
  every page 100% text, every image found, the TOC's structure equal.
  - Before the tuning above, the run reported a landing page missing 7 sentences and
    4 images, and 4 pages missing a sentence each. Every one was traced to a deliberate
    cut or to a reading error in `verify`, not a loss.
  - Mutation check on a copy of the published folder: deleting one paragraph, one image
    reference and moving one TOC entry gave exactly `VERIFY_TEXT_DROPPED` (quoting both
    sentences), `VERIFY_IMAGE_MISSING` and `VERIFY_TOC_MOVED`.
- Staging parsing is tested on the probe's saved page: the 23-entry menu, the
  page-path check and the 5 unlabelled notes.
- Tests: `tests/unit/test_verify.py`, 24 tests. `ruff` clean.
- **Pilot, staging and live (2026-10-23, `reports/verify-ibi-ai-assistant.csv`):**
  - The staging note fix (`7cac70dc`, pushed to `wip`) is not yet republished, so the 61
    `VERIFY_PUBLISHED_CALLOUT_UNRENDERED` warnings (20 pages) are expected and set aside.
  - All 23 menu entries matched `toc.yml`. Every page is served, all text is there, and
    every image is served with the repo's bytes. All 20 live pages match the download.
  - **5 images are served with no alt text** (`VERIFY_PUBLISHED_ALT_DROPPED`), on
    chapter-2, -3 and -5. Every dropped alt contains `/`, `:` or `⌘`; none of the 11
    alts AEM keeps contains one, while `(`, `'` and `-` survive. That is an AEM rendering
    defect for the AEM owners, not a conversion one.
  - Three fixes to `verify` came out of the first staging run:
    - the version URL is a landing stub with no menu, so the menu is now read from the
      first `toc.yml` row's page (`home.html`), with the stub as fallback;
    - AEM renders the page title above the article, so `h1#topic-title` is now included
      in the staging text;
    - AEM renders a Markdown hard line break as two blocks, so a trailing `\` now ends a
      block on the Markdown side.

    Before these fixes the run reported 7 false text gaps.
- **Left:**
  - confirm the note labels after AEM republishes;
  - all ibi products;
  - old-TOC readers for the other engines.

---

### Phase 56: A Note Shows Its Label on AEM — **Built 2026-10-22; runs pending**

**Why.** Phase 55's probe found that AEM does not render GitHub alerts. `> [!TIP]` becomes a
plain quote holding an empty link (`<a class="xref" data-attr-keyref="!TIP"></a>`), so the
reader sees the text with no "Tip" or "Note" label and no box. Every note the converter writes
uses that syntax: one function, `transforms/callouts.py::render`, called by all four engines,
for ~1,700 notes in the corpus (`architecture.md` §5.1). The predecessor wrote `> **Note:**`.
Staging renders bold inside a quote (`<b class="ph b">` in `div.lq`), so that form keeps the
label.

User decision (2026-10-22): fix it in the converter for future conversions. For trees already
converted and published, use a small utility that rewrites the notes in place, with no
re-conversion.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Target syntax** | The marker line `> [!NOTE]` becomes `> **Note:**`, and nothing else in the note changes. Labels: Note, Tip, Important, Warning, Caution | The smallest change that keeps the label. Staging already renders bold in a quote. The note's body, line breaks and nesting stay byte-identical, so the converter and the utility produce the same text |
| **No blank line after the label** (user, 2026-10-22) | The label line is followed directly by the note's first line: `> **Note:**` then `> text`, never `> **Note:**` then `>` then `> text`. Markdown then joins them into one paragraph, which reads "**Note:** text". The utility also removes a blank quote line found directly after a label line, whether the label came from the marker or was already a `> **Note:**`-style line (the predecessor wrote the blank line, e.g. `html-to-md` EBX output) | A blank line makes the label a paragraph of its own above the text. Measured 2026-10-22 over a sample of `output/` and `reframed/`: the converter never writes one today, and the first line after a marker was text 663 times, a list 54 and bold 8. A list may follow a paragraph line directly in CommonMark, so it needs no blank line. **The one exception is a table:** GFM would read the label line as the table's header row. No note in the sample opens with a table; any that does keeps its blank line and is listed in the report for review |
| **Authored labels that collapse** | `remember`, `attention`, `restriction` keep their own word as the label (`> **Remember:**`). Today they are `> [!NOTE]` followed by `**Remember**` as the first bolded word | With the GFM label gone, `**Note:** **Remember** …` would say two labels. The authored word is the more specific one |
| **A styled box** | Not in this phase. The AEM owners are asked whether their Markdown pipeline has a note syntax that renders a box. If it does, `render` and the utility's output change in one place each | Only AEM can say. `**Note:**` loses nothing in the meantime |
| **Where the utility runs** | Any folder of `.md` files: the published repos (`C:\github\ibi-docs-aem\*`, `C:\github\tibco-docs-aem\*`) **and** the local `output/` and `reframed/` trees | `sync` re-copies a page that differs from its local source (`_identical`), so fixing only the repos would be undone by the next sync. `sync`'s stale-tree check reads root files only (`_built_at`), so editing pages does not trip it |
| **What the utility touches** | Only marker lines: `> [!KIND]` at any indent and quote depth (a note inside a list item), outside fenced code blocks. Line endings and encoding are kept. Running it twice changes nothing | A page that documents Markdown may show `> [!NOTE]` in a code sample, which is content. Idempotence makes a partial run safe to repeat |
| **Git** | The utility edits files only. Committing and pushing the repos stays with the user | `architecture.md` §6.0: git is out of scope |

#### Steps

1. `transforms/callouts.py`: `render(kind, body, label=None)` writes `> **<Label>:**` in place
   of `> [!KIND]`. `dita.py` passes the authored label instead of prefixing it to the body.
   The other engines need no change. The module docstring and the `Alert` docstring stop
   saying "GitHub renders". Tests: one per kind; a collapsed label; the label line is followed
   directly by content, with no blank `>` line, for a text, list and multi-paragraph body; a
   multi-paragraph note keeps `>` on its blank lines further down; a table-first body keeps one
   blank line; engine tests that assert `[!NOTE]` updated.
2. `transforms/callouts.py`: `fix_markdown(text) -> (text, count)` holds the rewrite rule, so
   the converter and the utility share one label table. A marker followed by a first line that
   opens with `**Remember**`, `**Attention**` or `**Restriction**` takes that word as its label
   and drops it from the line. A blank quote line directly after a label line (from a marker,
   or an existing `> **Note:**`-style line) is removed, except before a table. Tests: indented
   and nested markers; a marker inside a fenced block left alone; a predecessor-style
   `> **Note:**` / `>` / `> text` loses its blank line; a table-first note keeps it; CRLF kept;
   a second run is a no-op.
3. `cli.py`: `docushift fix-callouts PATH... [--dry-run]`. It walks `*.md` under each path and
   rewrites what `fix_markdown` changes. It prints notes and files changed per top folder and
   writes `reports/fix-callouts-<date>.csv` (file, markers rewritten, blank lines removed,
   table-first notes left for review). `--dry-run` writes nothing.
4. Docs: `architecture.md` §5.1 and `design.md` (callouts are a bold label, and why);
   `user-guide.md` (the command); `ALERT_LABEL_UNMAPPED`'s wording in §7.5 if it names GFM.
5. Runs (the user, as `!` commands): `--dry-run` over each folder first, counts reviewed, then
   the real run over `output/`, `reframed/`, `ibi-docs-aem` and `tibco-docs-aem`. Then I check,
   read-only, that no `[!KIND]` marker remains outside code blocks. The user commits and pushes
   the repos; AEM republishes.
6. After the republish: Phase 55's `VERIFY_PUBLISHED_CALLOUT_UNRENDERED` is 0 for the pilot,
   and one page is checked by eye on staging.

*Exit: a fresh conversion writes `> **Note:**` with the content on the next line; the utility
has run over all four folders with no marker and no blank line after a label left (table-first
notes excepted and listed); the staging pilot shows the labels; `ruff` and the suite pass.*

#### As built (2026-10-22)

- `transforms/callouts.py`: `render(kind, body, label=None)` writes `> **Note:**` with the
  body on the next line, plus one blank quote line only before a table. `fix_markdown` holds
  the repair rule and returns what it changed (`markers`, `blanks`, `tables`).
- `engines/dita.py`: an authored label the vocabulary knows (`Remember`, `Fastpath`) is the
  label; an unknown one (`Best practice`) stays the body's first bolded run, which is also what
  `fix_markdown` leaves. DocBook captions (`**Caution 2**`) stay in the body: `fix_markdown`
  takes a run-in label only when it carries a colon, and captions have none.
- `cli.py`: `docushift fix-callouts PATH... [--dry-run]`, skipping dot-folders such as `.git`.
- Docs: `design.md` §1.6, `architecture.md` §5.1/§5.2/§5.6, `user-guide.md`, §7.5 wording.
- Tests: 15 new test functions (`test_transforms.py`, `test_cli.py`); 20 engine assertions moved from
  `[!KIND]` to the label. `ruff` clean. The full suite passes except two catalog-data tests
  that fail without this change: `test_shipped_scope_lists_the_ebx_and_spotfire_products`
  expects 129 out-of-scope products where Statistica (`461168f`) made 130, and
  `test_the_shipped_report_retires_the_measured_set` reads the uncommitted `versions.csv`.
- Measured, read-only: the pilot product (ibi™ AI Assistant) has 61 notes in 20 files. On a
  copy of `chapter-2.md` exactly its 5 marker lines changed and nothing else.
- Run, Statistica first (2026-10-22, `scratch/statistica-fix-callouts.log`, 37 minutes per pass,
  disk-bound: 87,208 pages in `output/` alone): 6,199 labels in `output/`, 6,199 in `reframed/`,
  4,175 in `en-us-spotfire-statistica-userdocs` (3,408 files), 0 in `-resources`; no blank line or
  table-first note. Checked read-only: the repo diff is only `[!NOTE]`→`**Note:**` (4,166) and
  `[!TIP]`→`**Tip:**` (9), line endings unchanged; no marker left in any of the four folders.
  Waiting: commit and push, AEM republish, then the other families.


---

### Phase 57: Translated Help Is Published to the `loc-` Tree — **Done 2026-10-23; all 27 roots committed, push and staging check pending**

**Why.** The user, 2026-10-22: languages other than English must be migrated too, for IBI
as well as TIBCO. Today every non-English build is skipped on purpose (`LOCALIZED_ROOT_SKIPPED`,
Phase 34 R5-01, deferred as item Q). The tree it should go to has been named since Phase 3.8,
`loc-{bu}-{family}-userdocs`, one tree shared by every non-English locale
(`architecture.md` §6.1). But nothing sets a locale: `ConfigManager(locale=…)` has no CLI
flag, so every run is `en-us`.

**Measured 2026-10-22** over the 739 eligible versions: extracted trees, the html-to-md
cache, `state.db` and the Coveo sitemaps.

- **Inside the packages: IBI only. Three WebFOCUS products, 15 versions, 27 localized
  roots, 61,425 pages.** All are MadCap Flare output roots at `html/<locale>/`, next to
  `html/en-us/`, each with its own `Data/HelpSystem.xml`, UTF-8 and `lang="ja-jp"` in the
  page head.

  | product | versions | locales | pages |
  |---|---|---|---|
  | WebFOCUS Client (`ibi-webfocus-client`) | 9.3.0 | ja-jp | 1,425 |
  | WebFOCUS Client | 9.3.5–9.3.8 | ja-jp, de-de, fr-fr, es-es | 46,397 |
  | WebFOCUS App Studio (`ibi-webfocus-app-studio`) | 9.3.0, 9.3.5–9.3.8 | ja-jp | 1,615 |
  | WebFOCUS Reporting Server (`ibi-webfocus-reporting-server`) | 9.3.0, 9.3.5–9.3.8 | ja-jp | 11,879 (from `asset_inventory`; the tree is no longer on disk) |

  WebFOCUS Client 9.3.7 and 9.3.8 also ship 8 more locale folders (es-mx, fr-ca, id-id,
  it-it, ko-ko, pt-br, zh-cn, zh-tw) plus en-au/en-ca/en-gb. Each holds a single
  `Default.htm` redirect stub, with no topics.
- **TIBCO and Spotfire packages: none.** That covers 129 more versions read from the
  html-to-md cache. 55 eligible versions have no tree to read: 30 BusinessWorks plug-ins,
  23 Reporting Server versions older than 9.3, App Studio 9.2.8 and Scribe. None of them has
  a localized page in Coveo.
- **Live on docs.tibco.com, not in any package:**
  - Data Virtualization 8.8.0/8.8.1 Japanese: 6,917 pages.
  - WebFOCUS Client 9.3.5–9.3.7 Japanese release notes (`relnotes/ja`): 252 pages.
  - Japanese PDFs in WebFOCUS 9.1.2–9.3.4: 121.
- **Not all of it is translated.** These figures come from a 100-topic sample per root,
  classified by script and keywords, so they are approximate:

  | | de-de / fr-fr / es-es | ja-jp |
  |---|---|---|
  | 9.3.5–9.3.7 | 97–100% translated | 98–100% Japanese |
  | WebFOCUS Client 9.3.8 | 0–3% translated | ~56% Japanese |
  | App Studio 9.3.8 | — | ~39% Japanese |
  | App Studio 9.3.0 | — | ~46% Japanese |

  App Studio 9.3.0's ja-jp root has 340 of 459 pages with no en-us counterpart.
- **Repositories:** `loc-ibi-webfocus-userdocs` exists (empty, `ibi-docs-aem`). There is no
  `loc-ibi-wf-reporting-server-userdocs`, and no TIBCO `loc-` repo.
- **The architecture doc's count is out of date.** §5.1's "24 localized roots" is now 27
  eligible: Reporting Server's 5 were added, and Team Studio's 2 left when it retired.

User decisions, 2026-10-22:
- Content that is live but not in a package: ask the docs team for packages, and don't
  crawl the site.
- Partly translated builds are published as shipped, with the untranslated share reported.
- Translated pages keep the English page names, so each locale's addresses mirror en-us.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Locale is a run setting** | `--locale ja-jp` on `convert`, `sync`, `validate`, `status` and `report`, default `primary_locale`. It sets `ConfigManager(locale=…)`, which already routes `docs_tree_name` to `loc-…` and the inner folder to `ja-jp/` | The naming machinery exists and is tested (Phase 3.8). One run converts one language, so every stage, check and finding stays per language, exactly as English is today |
| **A localized run reads the English package** | A non-primary run takes the download and extracted tree of the **primary** workspace (`families/en-us-…`) whenever its own `families/ja-jp-…` has none. A separate localized ZIP, if the docs team ever ships one, still lands in its own workspace, as §6.1 always said | Every localized build measured ships *inside* the English ZIP. Downloading and unpacking it a second time would only duplicate 1 GB per version |
| **Which roots a run converts** | A primary run keeps untagged roots and its own language's, as today. A localized run keeps **only roots tagged with its locale**: an untagged root such as `Release-Notes-93x` or `_templates` is English and belongs to the en-us run. A tagged root with no topics (the 8 stubs) is reported and left out | The skip rule today keeps untagged roots for every run, which would publish the English release notes into the Japanese tree |
| **State is kept per locale** | A localized run writes its own state file, `cache/state-<locale>.db`, with the same schema. It reads extract-stage facts (`version_metadata` output roots and engine, `csh_source`, `asset_inventory`) from `state.db`. `versions.csv` stays the English view; `status --locale` reports the rest | Every table is keyed `(slug, version)`, and a second language under the same key would overwrite the English row's status, output map and findings. Adding a locale column means changing every query that state.py keys on `(slug, version)` (17 of them), in the middle of the English runs, while a separate file leaves the English pipeline byte-identical. The cost is two files, and `report`/`status` must be told which one to read |
| **Page names** (user) | Every converted topic is named from its source path, as Flare already does, so `html/ja-jp/bi-portal/x.htm` publishes as `ja-jp/<slug>/online-help/<ver>/bi-portal/x.md`, the en-us name. A **generated** page (a TOC heading with no topic) takes the name of the en-us node at the same TOC position, when the two TOCs have the same shape, and otherwise a positional name (`section-2-3`) | Measured: `navigation._slug` keeps `[a-z0-9]` only, so a Japanese TOC label slugs to nothing today. Positional fallback keeps names stable across re-runs without using title text |
| **Translated-share report** (user: publish as shipped) | A page whose converted body is identical to the en-us page of the same name counts as untranslated. One finding per root gives the count and share, and a page with no en-us counterpart is counted separately | It needs no language detection: the English build is the reference. It works the same for German as for Japanese |
| **Labels the tool writes** | "Unfiled", "Online Help", "Documentation", the doc-class index titles and the release-notes, readme and licence labels move into `config/locales.yaml`, one block per language. A missing entry falls back to English with a note, and the first runs publish with English labels | The translations have to come from the docs team, so the tool must not invent them. The fallback means the work does not wait for them |
| **Merging** | Localized trees follow the product's English merge policy. Every localized build today is IBI, which is not merged (`reframe.yaml` publishes only TIBCO), so `reframe` gets no `--locale` in this phase | The word cap counts words by spaces, which is meaningless for Japanese. Fixing that is only worth doing once a merged product has a translation |
| **Redirects** | Each localized version gets its `301.yml` from its own live URLs (`…/doc/html/ja-jp/…`), through the same Coveo derivation as English. `redirects.region_and_language` already maps `ja-jp` to `jp/ja` | The Japanese live pages are in the sitemaps (measured), so nothing new is needed beyond running it per locale |
| **CSH** | Each locale's `Alias.xml` gives that locale's `csh.yml`, in its own version folder | Today a localized root's help map is dropped (R5-01), so it can't reach the English map. The loc tree has its own folders, so the maps can't collide |
| **Heading anchors** | No change until staging shows one Japanese page. If AEM keeps voiced kana (ガ) in an anchor and we strip them (`anchors.slugify_heading` folds to NFKD), the fold becomes ASCII-only | Only the platform can say what anchor it generates. The pilot in step 7 answers it |
| **New repositories** | `loc-ibi-webfocus-userdocs` exists. The doc platform is asked for `loc-ibi-wf-reporting-server-userdocs`. TIBCO needs none until a package with a translation arrives | Creating repositories is outside this tool (§6.0) |

#### Steps

1. **Run setting.** `--locale` on the five commands. `ConfigManager` takes it and derives
   `state_db_path` for it. `doctor` prints the locale and the state file. The primary
   workspace becomes the fallback source for download and extract paths. Tests: the en-us
   paths don't change. A ja-jp run resolves the en-us extracted tree, writes
   `output/ja-jp-ibi-webfocus/…` and `state-ja-jp.db`, and gives
   `loc-ibi-webfocus-userdocs/ja-jp/…` in sync.
2. **Root selection.** `_without_localized` becomes "keep the run's own language". A localized
   run drops untagged roots, reported in one note per version. A tagged root with no topic is
   reported as a stub. Tests use the wf-wf 9.3.7 layout: en-us, ja-jp, 4 full roots and 8
   stubs.
3. **State split.** A `SourceStore` view reads extract-stage tables from `state.db`. Convert,
   sync and validate write to the run's store. Tests: an en-us convert after a ja-jp convert
   leaves the en-us `output_map`, `stage_event` and findings unchanged, and the reverse.
4. **Names and generated pages.** Generated pages are named from the en-us TOC by position,
   with the positional fallback. Tests: an identical-shape TOC mirrors the English names; a
   reshaped one falls back; a Japanese label never produces an empty name.
5. **Labels and the translated share.** `config/locales.yaml`, read where each label is
   written today (`orphans.py`, `navigation.py`, `sync/documents.py`, `sync/router.py`, the
   four engines' "Unfiled"). The share comparison runs after convert against the en-us
   output, and is skipped with a note when the en-us version isn't converted. New codes:
   `LOCALIZED_SHARE_UNTRANSLATED` (warning, per root), `LOCALIZED_ROOT_STUB` (note),
   `LOCALIZED_LABEL_UNTRANSLATED` (note), `LOCALIZED_UNTAGGED_ROOT_LEFT` (note). Each goes into
   §7.5 as it is built.
6. **Docs.** `architecture.md`: §5.1, root selection and the 27-root count. §6.1, localized
   runs read the primary workspace. A new subsection on per-locale state.
   `user-guide.md`: `--locale`, with a worked WebFOCUS example. `design.md`: the same, marked
   Built. `open-issues.md`: the content that is live but not in a package.
7. **Pilot run** (the user). WebFOCUS Client 9.3.6 ja-jp: `convert --locale ja-jp`, then
   `sync --locale ja-jp` into `ibi-docs-aem`, then `validate`. I check, read-only, the page
   count against the root (2,833), the names against en-us, `301.yml`, `csh.yml`, and that
   the en-us tree and `state.db` are unchanged. The user pushes the branch, and one page is
   checked on staging, including the anchor question.
8. **Full run** (the user). Every remaining WebFOCUS Client and App Studio locale into
   `loc-ibi-webfocus-userdocs`. Reporting Server is first re-downloaded and re-extracted, then
   converted once `loc-ibi-wf-reporting-server-userdocs` exists. A per-version table of the
   translated share goes to the docs team.

**Not in this phase:**
- The content that is live but not in a package, until the docs team supplies packages.
  It then goes through `download --from-file` into its own locale workspace.
- Merging localized trees.
- Translating product names (they are brand names and stay as published).

#### As built (2026-10-22)

Approved by the user 2026-10-22. Steps 1-6 done; steps 7-8 are the user's runs.

- **`--locale` is a global option**, `docushift --locale ja-jp convert …`, rather than one
  flag per command. Every command sees the same setting, so each one either works per
  locale or refuses it:
  - `catalog` and `reframe` refuse it (`_primary_only`, exit 2).
  - `download` accepts it only with `--from-file`.
  - `status` and `report` read the locale's state file.
- **State:** `ConfigManager.state_db_path` became a property, so `publishing.yaml` is not read
  at construction; reading it there broke a test that writes the file afterwards. It gives
  `cache/state-ja-jp.db` for a localized run, built by `cfg.state_store()`.
  `state.LocaleStateStore` reads these from `state.db`:
  - catalog snapshots, help-map sources, engine map and asset inventory;
  - metadata, as the base's keys overlaid with the run's own;
  - the downloaded and extracted halves of `status`'s funnel and events.

  `CatalogManager.save` is a no-op for a localized run, so `versions.csv` stays the English
  view. Measured: an en-us convert's state rows and `versions.csv` are byte-identical after a
  ja-jp convert of the same version (test).
- **The package path falls back** to the primary workspace in `download_path` and
  `extract_path` when the run's own has none (`ConfigManager._or_primary`).
- **Roots:** a localized run keeps only roots tagged with its language. Untagged roots go to
  `excluded_roots` with one `LOCALIZED_UNTAGGED_ROOT_LEFT` note, but not to the
  nested-root cascade, so a localized root inside one is still found.
- **The 8 one-file locale folders are not output roots** (no `Data/HelpSystem.xml`), so
  nothing picks them up and no stub code was needed. Dropped from the plan.
- **Generated-page names: no TOC mirroring.** A label that slugs to nothing is already named
  `index`, `index-2`, … by `_free`, never empty (test). English WebFOCUS Client 9.3.6 has 2
  generated pages, both `unfiled.md` or template pages, so mirroring had nothing to mirror.
  Dropped.
- **Page paths mirror the English *within* the guide.** The English tree has one extra folder
  level when its package holds more than one guide set: WebFOCUS Client publishes
  `9-3-6/en-us/bi-portal/x.md` because `Release-Notes-93x` is a second unit. The Japanese
  run has one unit, so it publishes `9-3-6/bi-portal/x.md`.
- **Labels:** `config/locales.yaml` held the one label a `loc-` tree shows, `toc.yml`'s
  `docs_list_title` ("Online Help"), read by `ConfigManager.label`. Since 2026-11-14 that
  title is the product's name and version (`navigation.online_help_title`), the same in
  every language, so the file holds no label and `LOCALIZED_LABEL_UNTRANSLATED` is gone.
  The other labels the plan listed never reach a `loc-` tree:
  - `sync_documents` publishes nothing for a localized run, because the package's PDFs and
    release notes are English and publish through the primary run.
  - The "Unfiled" node is shelved out of the TOC (Phase 43).

  The label is folded into a localized run's inputs key only, so no English key moves.
  It stays there as the constant "Online Help", so no `loc-` key moved either.
- **Redirects:** `origins.in_locale` narrows a version's sitemap to its own language before
  `301.yml` is built and fingerprinted. Measured on WebFOCUS Client 9.3.6: 2,833 ja-jp
  pages, the same as the root's page count; 2,716 de-de; 2,779 en-us of 13,972. The English
  run's list is unchanged on purpose: narrowing it would move the inputs key of every
  WebFOCUS and Data Virtualization version.
- **Sync:** a localized run publishes its converted tree whatever the product's merge
  policy says.
- **Pilot convert, WebFOCUS Client 9.3.6 ja-jp (2026-10-22, run by the user):**
  - Converted: 2,825 topics, 1 unit. All 2,722 TOC links resolve, with Japanese titles.
  - `301.yml` has 2,686 rows and 8 live pages unmapped. The English 9.3.6 has no `301.yml`
    (`ORIGIN_TEMPLATE_UNDECLARED`), because its page list mixes 5 languages.
  - `csh.yml` has 135 identifiers.
  - The share: 1 page identical to English, 76 with no English counterpart.
  - The English tree, `state.db` rows and `versions.csv` row are unchanged.
  - **900 `REFERENCE_UNRESOLVED`, against 0 in English.** The Japanese build ships 1,605
    PNGs to the English build's 3,059, and every missing one checked is present in
    `html/en-us/` at the same path.

  User decision, 2026-10-22: use the English image. `AssetCopier` takes a `fallback` root,
  which the driver sets to `translation.english_root(root)` for a localized run only. A
  missing file found there is copied to the same target, counted as
  `LOCALIZED_IMAGE_BORROWED`, and is not case-checked against the localized root. The
  package does not change, so the pilot needs `convert --force` to pick it up.
- **Full run, 2026-10-22** (`scratch/loc-full-convert.sh`, `loc-full-sync.sh`): 22 localized
  versions converted, synced and validated into `loc-ibi-webfocus-userdocs` on `main`
  (commits `2e49354` and `e5144e9`; not pushed).

  | builds | pages per version | images from English | errors |
  |---|---|---|---|
  | ja-jp: Client 9.3.0–9.3.8, App Studio 9.3.0–9.3.8 | 257–3,366 | up to 893 (Client 9.3.6/9.3.7) | 0 |
  | de-de, fr-fr, es-es: Client 9.3.5–9.3.8 | 2,708–3,257 | about 1,550 (9.3.6/9.3.7) | 0 |

  Every version has a `301.yml`; Japanese Client alone has 11,431 redirects.

  The warning-heavy versions match their English twins, finding for finding:
  - Client 9.3.5 has about 2,100 `ANCHOR_MISSING` per language, against 2,066 in English.
  - Japanese Client 9.3.0 has 1,024, against 2,129.
  - Japanese App Studio 9.3.0 has 341, against 305.
  - Client 9.3.8 has 128–136 `REFERENCE_UNRESOLVED` per language, against 129 in English:
    the functions chapter's images ship in no language.

  **The share understates English text in 9.3.8.** Only about half of the de/fr/es and
  Japanese 9.3.8 pages are body-identical to English (1,593–1,596 of 3,257–3,366, 47–49%).
  The inventory's sample read de/fr/es 9.3.8 as 97–100% English, so the other half differs
  from the English build without being translated. The figure is a floor.

  Reporting Server, 2026-10-23: the five 9.3.x packages were re-downloaded and re-extracted, then
  Japanese converted, synced and committed (`15711ad` in `loc-ibi-wf-reporting-server-userdocs`,
  not pushed). 1,746–2,904 pages per version; up to 792 images from English. 0 errors in the
  Japanese folders. The 15 `LINK_BROKEN` the run reported are in the English folders, which
  `validate` walks too. Share: 9.3.0 10% and 9.3.8 29% identical to English; 9.3.5–9.3.7 0%.
  Japanese 9.3.6 has 27 unresolved images against English's 1: old screenshots only the
  Japanese pages still reference, shipped in neither build. All 27 eligible localized roots
  are now published.
- **Codes:** `LOCALIZED_UNTAGGED_ROOT_LEFT`, `LOCALIZED_SHARE_UNTRANSLATED`,
  `LOCALIZED_LABEL_UNTRANSLATED` and `LOCALIZED_IMAGE_BORROWED`, registered in §7.5.
  Register 91 → 95.
- **Tests:** `test_converter.py`, `test_config.py` and `test_state.py`, all in Phase 57
  sections. The suite has 2,261 passed; the 2 failures were already failing at HEAD before
  this phase (`test_the_shipped_report_retires_the_measured_set`,
  `test_shipped_scope_lists_the_ebx_and_spotfire_products`, both catalog counts).

*Exit: all 27 localized roots are converted
and synced into their `loc-` trees, with English names, redirects and help maps. The 8 stubs
and the untranslated share are reported. A second en-us run of a WebFOCUS version produces
no diff. The staging pilot renders one Japanese page. `ruff` and the suite pass.*

---

### Phase 58: Every Verification Is Kept, Triaged and Tracked Per Version — **Built 2026-10-23 (records, triage, waves); TIBCO readiness and first wave pending**

**Why.** Phase 55's `verify` runs one product at a time and overwrites
`reports/verify-<product>.csv`; its findings sit in `state.db` by run. That is enough
for one pilot. It is not enough for the rollout: product by product, version by
version, over weeks, with some findings fixed by us, some by the AEM owners, some
accepted. Five questions have no answer today:

1. Which versions have been verified, when, against which published commit, and how
   far (local only, or staging and live too)?
2. Is an earlier result still true, or has the version been re-published since?
3. Which findings are explained (a deliberate converter change, an accepted
   difference, an AEM defect with a ticket), and which are new?
4. What is left to do, by whom, and is it blocking?
5. How far has the rollout got, by family and by business unit?

The pilot already produced one finding of each kind: a tool fix (three `verify`
misreadings), an AEM defect (alt text dropped when it holds `/`, `:` or `⌘`), and
one we fix ourselves and confirm later (note labels, Phase 56).

#### Decisions

| decision | choice | why |
|---|---|---|
| **Where a version's verify result lives** | `state.db`, a new `verify_results` table: one row per version per run. Columns: slug, version, run, date, published commit, scope (local / staging / live), pages, error and warning counts by code, outcome | `state.db` already holds what each stage did per version, and `report` reads it. One row per run keeps the history, so a version that got worse is visible |
| **Seeing progress in Excel** | Two derived columns in `versions.csv`: `_verify_status` and `_verify_date`, like `_sync_status` (Phase 38). Values: `not-verified` / `clean` / `explained` / `issues` / `lost` / `stale` | The catalog is where progress is already read and filtered. **`stale`** = verified before the version was last synced, or before the last commit to its published folder, so an old "clean" never hides a new loss |
| **Reports kept, not overwritten** | `reports/verify/<bu>/<slug>/<version>-<date>.csv` per run. `reports/verify/INDEX.csv` and `INDEX.html` hold the latest result per version, filterable by family, with links to the per-version CSVs | One file per run is the evidence trail. The index is what a business reader opens |
| **Triage: what each finding is** | A hand-kept `config/verify-triage.yaml`. Each entry matches findings (code, and optionally slug, version, path pattern) and gives a decision: `ours` (a phase or open issue fixes it), `platform` (the AEM owners, with a Jira key), `source` (in the source documents), or `accepted` (a reason and who decided). `verify` tags each matching finding and counts it as explained | Without this, every re-run re-raises the same 61 note labels and 5 alt texts, and a new loss drowns among them. A file, not a database: it is a decision, it is reviewed in a diff, and it outlives `state.db` |
| **What a status counts** | `lost`: an unexplained error (topic, text, image or TOC entry gone). `issues`: unexplained warnings only. `explained`: every finding is triaged. `clean`: no findings | Triage never deletes a finding. It changes how one is counted, and the report still lists it, with its decision |
| **Where follow-ups are written** | Unchanged rules: judgement goes in `docs/open-issues.md`, work for the tool in a phase, and Jira tracks both. New: an **AEM platform** section in `open-issues.md` for defects that cross products (alt text; note labels until republished), each linked to its triage entry and Jira key | `open-issues.md` already says a finding is written down only when someone must decide or act; the triage file is what makes that link checkable |
| **Rollout order** | ibi first: one family at a time, the newest version of each product first, then the older ones. TIBCO follows once the TIBCO-readiness steps below pass. Each wave is one `verify` run plus a short plain-language summary | Newest first covers what readers use most and finds systematic problems early. One family per wave keeps a summary readable |
| **A staging host per business unit** (user, 2026-10-23: TIBCO is `stg-docs.tibco.com`) | `publishing.yaml` key `verify_base_urls`, a map by BU: `ibi: https://stg-docs.ibi.com`, `tibco: https://stg-docs.tibco.com`. The host is chosen from the product's catalog `bu`. Phase 55's single `verify_base_url` is read as the `ibi` entry. `--base-url` still overrides for one run | One run can then cover both BUs, and a product is never checked against the other BU's site |
| **TIBCO is probed before it is verified** (user, 2026-10-23: stg-docs.tibco.com has no real content yet, so the probe and the staging half of the pilots wait for it; the local half runs with `--skip-published`) | One read-only probe of stg-docs.tibco.com, as Phase 55's Step 0 did for ibi: login, the URL pattern, the menu markup, the article and title selectors, the DAM image path, how notes and alt text render. Recorded in this phase before the first TIBCO wave | The ibi rules (`published.py`) were read off one site; nothing says the TIBCO site is built the same way. Shared AEM components make it likely, not certain |
| **Every engine's old TOC is read** | `verify/toc.py` gains old-TOC readers for DITA, WebWorks and DocBook, using the engines' own readers as the Flare one does. Until each exists, its versions keep `VERIFY_TOC_UNCHECKED` | Of the 572 published TIBCO versions (measured 2026-10-23), 320 are Flare, 95 DITA, 72 WebWorks and 8 DocBook; 77 have no engine recorded. Without the readers, about a third of TIBCO would get no TOC check |
| **One pilot per kind before a TIBCO wave** | Before the TIBCO rollout: one merged Flare product (merges have only been unit-tested), and one each of DITA, WebWorks and DocBook. Each pilot is tuned the way Phase 55's was (every finding traced) before its kind is rolled out | 415 of the 572 published TIBCO versions are merged pages. Each engine has its own container and chrome, and a WebWorks `body` is the least certain container |
| **Selecting a wave** | `verify` takes the catalog selectors `--bu`, `--family`, `--product`, `--version`, plus `--latest-only`, `--status not-verified|stale|issues|lost` and `--max N` | The same selectors as the other stages, plus "carry on where we stopped", which is what a slow rollout needs |

#### Steps

1. `state.py`: the `verify_results` table and its writer, called once per version by
   `verify`. Tests: a re-run appends a row, and the latest row is read back.
2. `catalog.py`: `_verify_status` / `_verify_date`, derived as `_sync_status` is,
   including `stale`. Tests: each status, and `stale` after a later sync.
3. `verify/triage.py` and `config/verify-triage.yaml`, seeded with the pilot's two
   platform entries (note labels → DOCOPS-250, alt text → the new AEM ticket) and the
   converter's known cuts. The driver tags each finding; the CSV gains `triage` and
   `ticket` columns. Tests: a matched finding is explained, an unmatched one is not, and
   a malformed entry stops the run with its line number.
4. `verify/report.py`: the per-run CSV path and the two index files. `cli.py`: the
   selectors above. Tests: two runs keep two CSVs; the index shows the latest.
5. `docs/open-issues.md`: an "AEM platform" section with the alt-text defect and note
   labels. `docs/jira.md`: a "verify waves" table (wave, versions, outcome, Jira).
6. Docs: `user-guide.md` (selectors, triage file, statuses), `design.md` (status rules).
7. First wave: ibi WebFOCUS, newest versions (the user, as a `!` command). Then one
   plain-language summary: pages and images checked, what is lost, explained or open.
8. **TIBCO readiness**, before the first TIBCO wave:
   - `verify_base_urls` by BU, with the host chosen from the catalog; test both BUs in
     one run.
   - A read-only probe of stg-docs.tibco.com, recorded here; `published.py` adjusted
     only where the TIBCO site differs.
   - Old-TOC readers for DITA, WebWorks and DocBook, each tested on a small fixture.
   - Pilots: one merged Flare product, then one DITA, one WebWorks and one DocBook
     version, each traced to zero unexplained findings.

*Exit: a re-run of the pilot shows `explained` (both platform defects triaged) and keeps
both CSVs; `versions.csv` shows `_verify_status` for every ibi version; the first wave
is summarised; the TIBCO probe and four pilots are recorded and clean; `ruff` and the
suite pass.*

#### As built (2026-10-23)

- **Records:**
  - `state.py`: the `verify_result` table (one row per version per run, in
    `_VERSION_TABLES`), `record_verify` and `verify_latest`;
  - `reporting/status.py` derives `_verify_status` / `_verify_date`, and
    `catalog.py` writes them after `_sync_date`;
  - `verify` refreshes `versions.csv` (`_refresh_status`) after each wave.
- **Triage:** `verify/triage.py` and `config/verify-triage.yaml`, seeded with the
  pilot's two entries: `VERIFY_PUBLISHED_ALT_DROPPED` is `platform`, DOCOPS-255, and
  `VERIFY_PUBLISHED_CALLOUT_UNRENDERED` is `ours`, DOCOPS-250. A malformed entry stops
  the run naming its position; a `platform` entry without a ticket is malformed.
- **Reports:** `reports/verify/<bu>/<slug>/<version>-<date>.csv` and `.html` per run,
  each stored relative to the project in `verify_result.report`. `reports/verify/INDEX`
  `.csv` and `.html` cover every published version. The page CSV gains `findings` and
  `triage` columns. The Phase 55 `reports/verify-<product>.*` are gone.
- **Waves:** `--bu`, `--family`, `--latest-only`, `--status` (repeatable), `--max`,
  `--dry-run`. Exit 1 only on an unexplained error.
- **Hosts:** `publishing.yaml` `verify_base_urls` by BU (`ibi` set; `tibco` commented
  out until stg-docs.tibco.com has content). `config.verify_base_urls()` also reads
  Phase 55's single `verify_base_url` as `ibi`.
- **Follow-ups written down:** an "AEM platform" section in `docs/open-issues.md` (alt
  text, note labels), and a "Verify waves" table in `docs/jira.md`.
- **Pilot re-run (2026-10-23):** ibi™ AI Assistant 9.3.8 is `explained`: 0 lost, 0
  warnings, 25 explained (5 alt texts, 20 pages of note labels), scope
  `local+staging+live`, commit `7cac70dc`. `versions.csv` now shows `_verify_status` on
  814 published versions: 1 explained, 813 `not-verified` (197 ibi, 581 TIBCO, 35
  Spotfire).
- Tests: 10 new in `tests/unit/test_verify.py` (37 in all). `ruff` clean.
- **Left:**
  - Step 7, the first wave (ibi WebFOCUS, newest versions);
  - Step 8, TIBCO readiness: the DITA, WebWorks and DocBook old-TOC readers and the
    local pilots now; the staging probe once stg-docs.tibco.com has content.

#### Step 8 without staging — plan (2026-11-02, DOCOPS-256; approved the same day)

**Measured 2026-11-02** (`versions.csv` × `state.db` `output_map` × `families/*/extracted/`):
published TIBCO versions by engine, and how many `verify` can read today (converted output
recorded and the package still unpacked):

| engine | published | readable now |
|---|---|---|
| Flare, merged | 315 | 173 |
| DITA, merged | 84 | 83 |
| WebWorks | 41 | 22 |
| DocBook | 8 | 8 |
| PDF only | 68 | (documents check, Phase 66) |

The unreadable ones are skipped with "extracted package not on disk". Re-extracting them
is a wave matter, not this step's.

| decision | choice | why |
|---|---|---|
| **What an old-TOC reader reads** | The engine's own *raw* TOC reader, as Flare's does (`flare_toc.read_toc`), never the engine's navigation builder. Each entry is resolved to its source file, then to the published page via `output_map` and the merge's `redirects.yml` (`key_of`, unchanged) | The builder already drops and folds nodes. Comparing `toc.yml` with the builder's output would hide exactly the losses this check is for |
| **DITA** | Each doc-set (a folder holding `suitehelp_topic_list.html`, else `toc_crawler.html`, the engine's `TOC_SOURCES` order) is read with `dita.read_toc`. An href is matched to a topic by GUID. A `_unique_N` republished copy is never converted, so it resolves to its original by the topic identifier, as the engine's `_deduplicate` does. Doc-sets sit side by side at the top, as Flare's roots do | Same pairing rule as the converter, so a copy at a second TOC position is not reported as an unconverted topic |
| **WebWorks** | Each book (a folder with `wwhdata/js/toc.js`), in `books.xml` order where there is one: `read_files` + `read_toc`, an entry's index naming its file. Matched to `output_map` without regard to case, as the engine does. A stripped book (no `files.js`, 45 corpus-wide) has no TOC: `VERIFY_TOC_UNCHECKED` for that book alone, by name | A stripped book had no navigation on the old site either, so there is nothing to compare, but it must not pass silently |
| **DocBook** | `index.html`'s menu gives the guides and their order. Each guide's book page `div.toc` is read, then each listed page's own `div.toc` down to the engine's depth limit, first sighting only. Guides missing from the menu follow, alphabetically, as the engine orders them. `_read_menu` and `_read_toc` become public (`read_menu`, `read_toc`), with no change in behaviour | Pages the engine adds from the link graph, or as unfiled, are in `toc.yml` and not in the old TOC. The comparison only walks old → new, so they are not reported |
| **Where the code lives** | `verify/old_toc.py` (new): one reader per engine, all with the shape `_flare_tree` has today (tree, unconverted rows). `_flare_tree` moves there unchanged. The driver picks the reader by engine | `driver.py` is 657 lines. Four readers belong together, not inside the run loop |
| **A deliberate converter change** (for example, support and legal pages moved to the end of the TOC) | A pilot finding that the converter made on purpose gets an `accepted` entry in `config/verify-triage.yaml`, with the reason. No exception in code | The same rule as the ibi pilot: triage changes how a finding is counted and never hides it |
| **Pilots** | Local comparison plus the docs.tibco.com live sample, with `--skip-published` (no TIBCO staging host is set). One version per kind: Flare merged, TIBCO Foresight Connect with FHIR 1.0.1; DITA, Adapter Migration 1.8.1; WebWorks, Adapter for Files (IBM i) 5.0.1; DocBook, the newest TIBCO Streaming 11.1.x. Run by the user as `!` commands. Every finding is traced to a tool fix, a triage entry, or an open issue | The smallest readable version of each kind keeps every finding traceable by hand. DocBook has only one product family to choose from |

**Steps**

1. `verify/old_toc.py`: move `_flare_tree` there; add the DITA, WebWorks and DocBook readers.
   In `engines/docbook.py`, make `read_menu` and `read_toc` public.
2. `verify/driver.py`: choose the reader by engine. `VERIFY_TOC_UNCHECKED` remains only for an
   engine with no reader, and for a stripped WebWorks book.
3. Tests, each on a small fixture: a DITA doc-set with a section node and a `_unique_N` copy; a
   WebWorks book with a label-only entry, a bookmark entry, and a stripped sibling book; a
   DocBook menu with a book page and a nested part page. One driver test per engine: a
   `toc.yml` that lost an entry reports `VERIFY_TOC_ENTRY_MISSING`.
4. Pilots (the user): four `verify --skip-published --live-sample 5` runs. Trace each one to
   zero unexplained findings.
5. Docs: this entry's *As built*; `design.md` (the TOC comparison, per engine);
   `user-guide.md` (no change unless an option changes).

*Exit: the four pilots are recorded here, each at `clean` or `explained`; no
`VERIFY_TOC_UNCHECKED` on a DITA, WebWorks or DocBook version, except for stripped books;
the suite and `ruff` pass. The staging probe still waits for stg-docs.tibco.com
(DOCOPS-257).*

#### Step 8 without staging — as built (2026-11-02)

- **Steps 1–3 and 5 done.**
  - `verify/old_toc.py` has `flare` (moved unchanged), `dita_sets`, `webworks_books`
    and `docbook_guides`. The driver picks a reader by engine.
  - `engines/docbook.py`: `read_menu`, `read_toc` and `TOC_DEPTH` are now public.
  - Tests: 9 new in `tests/unit/test_verify_old_toc.py`. Suite: 2,429 passed, 2 failed. Both
    failures predate this step (they fail the same way with the change stashed):
    `test_the_shipped_report_retires_the_measured_set` and
    `test_shipped_scope_lists_the_ebx_and_spotfire_products`, which count rows in the shipped
    catalog and scope files. `ruff` is clean on the changed files. `test_repairs.py` and
    `test_verify.py` have earlier import-order warnings.
- **Two additions to the decisions.**
  - **A bookmark row is placed on the published page's heading** (`_bookmark`, using
    `fragments.marker_targets`), not by its raw anchor. The converter rewrites a TOC bookmark
    that way (`_retarget_fragments`), and the page keeps the marker. Without this, every
    WebWorks bookmark (`setup.htm#99`) read as missing. Flare goes through the same function,
    so its results do not change where the raw anchor already matched.
  - **The DocBook reader puts a parent before its children.** A first version followed the
    engine's children-first order: a section entry claimed its page, and its parent lost the
    page. The test caught it.
- **Local trial of the four pilots** (`scratch/verify_toc_probe.py`: buffered findings, nothing
  written, no network):

  | pilot | TOC | other findings |
  |---|---|---|
  | Flare merged, Foresight Connect with FHIR 1.0.1 | clean | none (11 redirect notes) |
  | DITA, Adapter Migration 1.8.1 | 1 `VERIFY_TOC_ORDER` at the top: the converter's support/legal tail move (`navigation._tail`), deliberate | `VERIFY_REDIRECT_MAP_MISSING` 1 |
  | WebWorks, Adapter for Files (IBM i) 5.0.1 | clean. 1 `VERIFY_TOPIC_MISSING`: "Figures" (`LOF.htm`, the generated list of figures, a `NAV_NODE_DROPPED`) | 46 `VERIFY_TEXT_DROPPED`, 67 `VERIFY_IMAGE_MISSING`, to trace (the WebWorks `body` container, as the plan expected) |
  | DocBook, TIBCO Streaming 11.1.3 | **101 `VERIFY_TOC_ENTRY_MISSING`**, real. 2 `VERIFY_TOC_MOVED`: the tail move again | 118 `VERIFY_TEXT_DROPPED`, to trace |

- **Found: the DocBook converter drops nested sections from the TOC.** The old menu lists,
  for example, "Linux systemd Support" under "Operating System Service Management" in
  `admin/platform-specific`. The published `toc.yml` stops at the second level, although
  the page has the heading and its marker. In `engines/docbook._toc_node`, an entry whose
  page was already placed returns a node with its anchor but without its children. This is
  for a converter phase, not this step.
- **The tail move is known to the comparison** (user, 2026-11-02, option A, not a triage
  entry). `toc.tail_moved` reads the support and legal pages off the end of `toc.yml`: at
  most two, each matching `is_support_label` / `is_legal_label` or with "support" in its
  title, since DocBook picks "Contacting Support for ..." from the footer. It moves the same
  pages to the end of the old tree before `by_page`. Any other page moved to the end is
  still reported. Re-trial: DITA 1.8.1 has no TOC finding left, and DocBook 11.1.3 keeps
  only the 101 real ones. 2 more tests (11 in the file).
#### Step 8, pilot fixes — plan (2026-11-02, DOCOPS-256; awaiting approval)

**Traced 2026-11-02** (`scratch/verify_toc_probe.py`; nothing recorded):

- **WebWorks, 5.0.1: none of the 113 findings is a loss.**
  - The 46 `VERIFY_TEXT_DROPPED` are the copyright line at the top and bottom of every page,
    and the breadcrumb ("Appendix A Trace Log Examples :"). `verify` reads all of `body`. The
    engine reads `body > blockquote`, falls back to `body` for the 2004–2006 flavour, and
    removes `div.WebWorks_Breadcrumbs` (`webworks._strip_chrome`).
  - The 67 `VERIFY_IMAGE_MISSING` are skin pictures: `tpl/ga.gif` (a tracking pixel) and the
    `tpl/note.gif`, `warning.gif` and `tip.gif` icons. `verify/images.py` knows only Flare's
    `Skins/`, while `roots.SKIN_PREFIXES` lists every engine's.
  - The 1 `VERIFY_TOPIC_MISSING` is "Figures" (`LOF.htm`), a generated list the engine never
    converts (`webworks.GENERATED_LIST_STEMS`: `lof`, `lot`, `ix`).
- **DocBook, Streaming 11.1.3: almost all of the 118 `VERIFY_TEXT_DROPPED` have two causes.**
  - **49 are a misreading.** The sentence is on the page, but a word in it is a link around
    code (`` [`epadmin`](../rtcmd/epadmin.md) ``), which `markdown_text` does not reduce to
    its words.
  - **About 60 sit on guide index and `part-*` pages.** The "sentences" are the entries of the
    page's own `div.toc`. The engine removes `div.toc`, `div.navheader` and `div.navfooter`
    on purpose, since the menu replaces them (`docbook.NAVIGATION_CLASSES`). `verify` does
    not remove them yet.
  - The few left (for example `apiguide/configurevisualc.md`) are traced after these fixes.

| decision | choice | why |
|---|---|---|
| **WebWorks content** | `verify` reads `body > blockquote`, else `body`, and removes `div.WebWorks_Breadcrumbs`, as the engine does (`_SELECTORS` / `_CHROME`) | The same container rule as Flare and DITA: compare what the converter was given, not the page furniture |
| **DocBook in-page navigation** | `_CHROME[DOCBOOK]` = `div.toc`, `div.navheader`, `div.navfooter`, taken from `docbook.NAVIGATION_CLASSES` | A deliberate converter cut. Taking it from the engine's constant keeps the two from drifting |
| **Skin pictures** | A picture is skipped when its path, relative to its owning output root (`roots.owning_root`), is a skin path for the version's engine (`roots.is_skin_path`). This replaces `images.SKIN_DIRECTORIES` | It is the engine's own rule, matched as whole leading segments. A content folder that happens to be called `static` deeper down still counts |
| **Generated WebWorks lists** | The WebWorks old-TOC reader leaves out an entry whose file is a generated list (`GENERATED_LIST_STEMS`, matched as the engine matches it). It is not reported as unconverted | The data proves it is a deliberate drop, Phase 55's rule for what may be excused in code |
| **A link around code** | `verify/text.markdown_text` reads `` [`x`](url) `` as `x`, as it already reads `[x](url)` | 49 of 118 DocBook findings. Any engine whose converter writes code in link text is affected |

**Steps**

1. `verify/driver.py`: the WebWorks selector and chrome; DocBook chrome from
   `NAVIGATION_CLASSES`; pass the engine and roots to the picture check.
2. `verify/images.py`: the skin rule by engine and root. `verify/text.py`: a link around code.
   `verify/old_toc.py`: generated WebWorks lists.
3. Tests: a WebWorks page whose copyright and breadcrumb are outside `blockquote` drops
   nothing; a `tpl/` icon is not a missing picture; a `div.toc` on a DocBook page is not
   dropped text; `` [`epadmin`](x.md) command `` covers "epadmin command"; a `LOF.htm` TOC
   entry is not reported.
4. Re-trial the WebWorks and DocBook pilots, and trace what is left.

*Exit: the WebWorks pilot has no finding left that is not explained; the DocBook pilot has
only the 101 TOC entries (Phase 70) and traced remainders; the suite and `ruff` pass.*

**As built (2026-11-02, approved the same day).**

- **Steps 1–3 done, as planned:**
  - WebWorks reads `body > blockquote` and removes the breadcrumb (`_CHROME`);
  - DocBook's `_CHROME` is built from `NAVIGATION_CLASSES`;
  - `images.html_images` takes a `skin` test built from `owning_root` + `is_skin_path`,
    with resolved roots, because pictures are resolved;
  - `old_toc` leaves out generated WebWorks lists, with the engine's own stem rule;
  - `text._CODE_LINK` reads a link around code as its words.
- **Two more misreadings, found by the re-trial and fixed in `verify/text.py`:**
  - A link is no longer taken from an escaped `\[`. A DocBook footnote marker,
    `\[<a id="…"></a>[1](#x)\]`, left its `<a>` behind as words (Streaming `samplesinfo/RTPP`).
  - A backslash before a real inline tag is a path, not an escape, in
    `C:\Users\<em>username</em>` (`install/default-install-dirs`). Phase 60's `\<webfocus-ce>`
    case still reads as text.
- **Re-trial (nothing recorded):**

  | pilot | result |
  |---|---|
  | Flare 1.0.1 | redirect notes only |
  | DITA 1.8.1 | `VERIFY_REDIRECT_MAP_MISSING` 1 (Phase 60's check; not this step) |
  | WebWorks 5.0.1 | clean, from 113 findings |
  | DocBook 11.1.3 | only the 101 `VERIFY_TOC_ENTRY_MISSING`, from 118 + 101 + 2 |

- Tests: 6 more in `test_verify_old_toc.py` (17). Suite: 2,436 passed, plus the same 2
  catalog-count failures that predate this. `ruff` is clean.

**Step 4, the recorded pilots** (the user, 2026-11-03: `verify --skip-published --live-sample 5`):

| pilot | verdict | findings | traced to |
|---|---|---|---|
| WebWorks, Adapter for Files (IBM i) 5.0.1 | **clean** | none | — |
| DocBook, Streaming 11.1.3 | **clean**, 1,189 old pages | none | Phase 70 published |
| Flare merged, Foresight Connect with FHIR 1.0.1 | issues | 2 `VERIFY_LIVE_DRIFT` | **a `verify` defect, fixed** |
| DITA, Adapter Migration 1.8.1 | lost | 1 `VERIFY_REDIRECT_MAP_MISSING` | **real: no `301.yml`** (Phase 60's ground) |

- **Live drift on a merged page was a misreading.** `_live` looked up the local copy by page
  alone, and a merged page holds many topics. It compared the live `overview.htm` with
  whichever topic of `users-guide.md` came first. The "missing" sentences are in the
  package's `overview.htm`. Fixed: the exact `page.md#anchor` first, then the topic whose key
  is the bare page. This affects every merged version (315 Flare, 84 DITA in TIBCO). New test
  `test_a_live_page_is_compared_with_its_own_topic_on_a_merged_page`, which fails with the
  old lookup. **Re-run (the user, 2026-11-03): clean**, 26 old pages, 0 lost, 0 warnings.
  So three of the four pilots are clean; DITA waits only on its `301.yml`.
- **116 of 501 published TIBCO help versions have no `301.yml`** (70 products: BW plug-ins
  38 versions, adapters 20, BusinessConnect 15, TRA 8 ...; git-tracked files, 2026-11-03). A
  map's live URLs come from the Coveo sitemap cache (`origins.page_list`), which holds 288
  products. **43 of the 70 products are not in it**, Adapter Migration among them, so the
  whole-scope `catalog sitemap` run (Phase 40, DOCOPS-123) is what supplies them. DOCOPS-123
  was closed on 2026-11-02 on the belief that it served downloads only. That was wrong. The
  other 27 are in the cache and still have no map, and are not traced yet.
- **Redirect rebuild on hold** (user, 2026-11-03: the AEM team is changing `301.yml`'s
  structure). The whole-scope `catalog sitemap` run still gives 288 products; the docsite
  lists no more (DOCOPS-123 Done). So the map-less products need declared templates.
- **Patterns being collected by hand:** `reports/origin-url-requests.csv`
  (`scratch/origin_url_requests.py`) lists one sample topic per product and layout, with
  `live_url` for the user to fill. Its first build listed 20 published-but-deselected versions.
  It now lists selected versions only: 96 versions, 63 products, 66 layouts. A rebuild keeps
  what was filled. 15 URLs were in on 2026-11-03.
- **WebWorks topics have their own address** (user, 2026-11-03).
  - The docsite shows them through `…/wwhelp/wwhimpl/js/html/wwhelp.htm#href=<path>`, and a
    server never sees the part after `#`.
  - But `https://docs.tibco.com/pub/adas400/6.4.0/doc/adas400/html/tib_adas400_config_deploy/adas400_configuration_deployment.4.47.htm`
    serves the topic itself ("getActivityStatisticsByService()", the sheet's sample), without
    the menu.
  - So a WebWorks map can name each topic, and the template drops the `wwhelp…#href=` part:
    `…/pub/{folder_path}/doc/<code>/html/{path}`. A `#href=` link pasted in the sheet is read
    that way.
  - **Except IBM i 6.2.0 and JD Edwards 6.1.0** (user, 2026-11-03). Their old sites offer no
    per-topic link, so nobody is expected to arrive with one. Each gets **one redirect, from
    the old help's home page to the version's landing page**, and no per-topic rows. The
    sheet marks both rows that way.

- **Left:**
  - the pilot fixes above;
  - step 4 as the user's run, which records the results.

#### Step 8, the TIBCO staging probe (2026-11-09, DOCOPS-257)

Read-only, from the user's `curl` runs (saved under `C:/tmp/tibco-probe`). Sample: TIBCO
Enterprise Message Service 10.5.1 online help (Flare, merged), `wip` 52796ce.

| what | stg-docs.tibco.com | same as ibi? |
|---|---|---|
| Login | None | yes |
| URL | `/us/en/{slug}/{doc-class}/{segment}/<menu path>.html`; the version URL (`…/10-5-1.html`) is a stub with no menu or article | yes |
| Unknown path | **HTTP 404**, a bare "404 - Page Not Found" page | **no**: ibi serves its home page with 200. `is_page` still says "not this page" (no `main[data-page-path]`), so no change |
| Menu | `nav.cmp-navigation`, whole tree on every page (159 entries, 8 at the top) | yes |
| Article, title, page path | `main#section-topic div.topic-renderer__content`, `h1#topic-title`, `main[data-page-path]` = `/content/tibco/us/en/…` | yes |
| Images | `/content/dam/tibco/us/en/{slug}/{doc-class}/{segment}/<repo path>`; the sample's bytes equal the repo's (SHA-1) | yes |
| Alt text | Empty in the repo, empty on the page | nothing to compare in this sample |
| Notes | `<a data-attr-keyref="!NOTE">` / `"!WARNING"` with no label: 7 on the fault-tolerance page, 6 on `tibemsadmin-close` | yes: the known DOCOPS-250 case, triaged; labels come with `content-fix` |

So `published.py` needs no change. `publishing.yaml` now sets `verify_base_urls.tibco`.
**Next:** the staging half of the pilots, with EMS 10.5.1 added as a large merged Flare case.

**Staging pilots, first run (the user, 2026-11-09):** all five `lost`, but no loss traced.
Replayed from `cache/verify/` (no network):

| version | menu findings | what they are |
|---|---|---|
| EMS 10.5.1 | 664 | 598 section rows (`page.md#anchor`); 66 page rows paired wrongly once the sections are absent. All 159 pages are served, same paths, same order |
| Foresight Connect with FHIR 1.0.1 | 12 | all section rows |
| Adapter for Files (IBM i) 5.0.1 | 68 | 67 section rows; 1 real title: "Appendix A Trace Log Examples" is served as "Trace Log Examples" |
| Adapter Migration 1.8.1 | 6 | all section rows |
| Streaming 11.1.3 | — | no menu read: the first row is `index.md`, and `…/11-1-3/index.html` is not served |

**The staging menu lists pages only.** A merged page's section rows are not in it; the page's
"In this article" panel links them (`<a href="#heartbeat-parameters">`). The user, 2026-11-11:
acceptable; they will ask the AEM team too, and verification does not wait for that.

#### Staging pilots, menu fix — plan (2026-11-11, DOCOPS-257; awaiting approval)

| decision | choice | why |
|---|---|---|
| **Which `toc.yml` rows the menu is compared with** | Page rows only. Before `by_title`, a section row (`#` in its key) is replaced by its own children, pruned the same way, so a page listed under a section stays in order under the nearest page | That is what the platform serves. Comparing section rows makes every merged version `lost`, and their absence throws the title pairing off for the page rows too (EMS: 66 false page findings) |
| **How a section row is still checked** | On its page, already fetched: the served article must have an element whose `id` is the row's anchor. If not, `VERIFY_PUBLISHED_SECTION_MISSING` (error), naming the row | Readers reach a section through "In this article" or a link to `page#anchor`. The heading id is what both need. No extra request |
| **The menu-row decision, written down** | `docs/open-issues.md`, AEM platform section: section rows are not shown in the menu; accepted 2026-11-11, the user to raise with the AEM team | So the decision outlives this run, and the AEM answer has a place to land |

**Steps**

1. `verify/toc.py`: `pages_only(node)`, the pruning above. `verify/published.py`: compare
   `pages_only(toc)`; for each section row, look up its anchor id in its page's article.
   `verify/driver.py`: record `VERIFY_PUBLISHED_SECTION_MISSING`; register the code.
2. Tests: a section row is not reported missing from the menu; a page under a section is
   matched under its page parent; a missing anchor id is reported, a present one is not.
3. `docs/open-issues.md` entry; `design.md` (staging menu comparison) one line.
4. Re-run the five from cache (the user, `!` command; no new requests except pages not
   fetched before), Streaming left out. Trace what is left: the 8 IBM i images, the
   title, the text differences. A product's entry page can be found from
   `/us/en/product-a-z.html` (the user's pointer: it leads to the product's guide page,
   then its online help).
5. **Streaming is not checked against staging for now** (user, 2026-11-11: its staging
   pages are reported to the AEM team). Re-run it once they answer.

*Exit: every pilot's remaining finding (Streaming excepted) is traced to a fix, a triage entry or an open issue;
the suite and `ruff` pass.*

**As built (2026-11-11, approved the same day).**

- Steps 1–3 done: `toc.is_section` / `toc.pages_only`; `published.check` compares
  `pages_only(toc)` and fills `sections_missing` from each page's article `id`s
  (`PageCheck.anchors`); the driver records `VERIFY_PUBLISHED_SECTION_MISSING`
  (error, registered; the register is 139). 2 new tests; the verify and findings
  suites pass (93). `ruff` is clean on the changed code; `test_verify.py` keeps its
  earlier import-order warning.
- **Replay from the cache** (4 pilots; 50 EMS pages fetched once by the replay, 11 not yet):
  menu findings 750 → 1 (the IBM i title). The section check finds **49 anchors the
  served page does not have**. Every one is a heading id the site writes differently
  (punctuation kept, `_` as `-`, no `-1` on a repeat): `docs/open-issues.md`, "Heading
  links are written differently by the staging site". A decision, not this step's.
- **Left to trace after the user's re-run:** EMS SVG bytes differing on staging (6
  pages); IBM i pictures not on 2 pages; text differences, several of them `verify`
  reading `<a id>` and link markup as words.

#### Staging pilots, anchor list — plan (2026-11-11, DOCOPS-257; approved the same day)

The user, 2026-11-11: the heading-id rule is to be confirmed with the AEM team. Until
then it stays open, every affected link target is an **issue** (not explained, not
lost), and a list of them is kept, since `301.yml` points at the same anchors.

| decision | choice | why |
|---|---|---|
| **Which targets are checked** | Every `page.md#anchor` of the version whose page staging served: `toc.yml` section rows, `301.yml` targets in this version folder (`/en-us/{slug}/{class}/{segment}/page.md#anchor`), and links inside the version's pages (`](other.md#anchor)`, `](#anchor)`) | The same anchor fails the same way from all three; `301.yml` was the user's concern. All three are read locally and the page is already fetched, so no extra request |
| **Two outcomes for a target not on the page** | **Differs:** a served heading whose own text the tool's rule (`anchors.anchor_run`, repeats numbered) slugs to the anchor; its served `id` is recorded. New `VERIFY_PUBLISHED_ANCHOR_DIFFERS`, **warning**, so the version reads `issues`. **Missing:** no such heading. `VERIFY_PUBLISHED_SECTION_MISSING` is renamed `VERIFY_PUBLISHED_ANCHOR_MISSING`, error | A heading that is there under another id is the rule question, open with AEM. A heading that is not there at all is loss |
| **One finding per target, not per source** | A target cited by the menu, a 301 and three links is one finding; the list keeps every source | The count then says how many headings are affected, not how often they are cited |
| **The list** | `reports/verify/anchor-targets.csv`: bu, slug, version, page, anchor, served id, outcome, sources (`toc`, `301`, `link`, with counts), an example (the old URL or linking page), staging URL, date. A run replaces its versions' rows and keeps the rest | One file across all products, filterable in Excel, ready to hand to the AEM team. When the rule is settled it is the work list for re-writing anchors and `301.yml` |

**Steps**

1. `verify/published.py`: collect each served page's headings (text, id) as well as its
   ids; classify targets as above. `verify/driver.py`: gather the targets from `toc.yml`,
   `301.yml` and page links; record the two codes; write the list. `reporting/findings.py`:
   the rename and the new code (register 140).
2. Tests: a punctuation heading is `differs` with its served id; a repeat (`-1`) is
   `differs`; an absent heading is `missing`; a 301 target and a link to one anchor
   make one row with both sources; a re-run replaces only its own versions' rows.
3. Docs: `open-issues.md` points to the list; `user-guide.md` (the file); `design.md`.
4. The user re-runs the four pilots; the list is read and the rest traced.

**As built (2026-11-11).**

- Steps 1–3 done. `verify/anchors.py` (new): `gather` (toc section rows, `301.yml`, page
  links, one `Target` per anchor with its sources), `classify`, `write_list`.
  `PageCheck.headings` holds the served title and headings with their ids (a heading's
  own, else its `div.topic`'s). `VERIFY_PUBLISHED_SECTION_MISSING` became
  `VERIFY_PUBLISHED_ANCHOR_MISSING`; `VERIFY_PUBLISHED_ANCHOR_DIFFERS` is new (register 140).
  `cli.verify` writes the list after each staging run (primary language). 2 tests replace
  the earlier one.
- **Replay from the cache** (no request; 11 EMS pages not cached yet):

  | pilot | targets | differs | missing | used by (problem targets) |
  |---|---|---|---|---|
  | EMS 10.5.1 | 1,377 | 199 | 7 | toc 36, 301 179, link 152 |
  | Foresight Connect with FHIR 1.0.1 | 19 | 4 | 0 | toc 1, 301 4, link 1 |
  | Adapter for Files (IBM i) 5.0.1 | 111 | 47 | 0 | toc 12, link 36 |
  | Adapter Migration 1.8.1 | 21 | 4 | 0 | link 4 |

- **Correction after the user's run (row 121 of the list):** 196 of its 273 rows named a
  page's own title (`appendix-b-monitor-messages.md#appendix-b-monitor-messages`). Staging
  gives the title no id, but an unknown fragment opens the page at its top, which is the
  title, so the reader lands where meant. `classify` now counts that as fine (1 test).
  Recount from the cache, all 159 EMS pages:

  | pilot | targets | differs | missing | used by (problem targets) |
  |---|---|---|---|---|
  | EMS 10.5.1 | 1,482 | 57 | 7 | toc 37, 301 37, link 48 |
  | Foresight Connect with FHIR 1.0.1 | 19 | 1 | 0 | toc 1, 301 1, link 1 |
  | Adapter for Files (IBM i) 5.0.1 | 111 | 12 | 0 | toc 12, link 1 |
  | Adapter Migration 1.8.1 | 21 | 0 | 0 | — |

- **The list gains the old URL** (user, 2026-11-11: nothing to compare against).
  `old_url` from `301.yml`: the section's own row, else the nearest heading above it with
  one (the merged topic), else the page's own row (IBM i: WebWorks, unmerged).
  `old_url_is` says which. `staging_url` ends in `#<served id>` for a `differs`, so it
  opens on the heading. Cache preview: EMS 37 section / 26 topic / 1 none, Foresight 1
  section, IBM i 12 page.

#### Staging pilots, the two broken EMS pages (2026-11-11, DOCOPS-257)

**Traced** (cached staging pages, `wip` sources):

- **tibemsConnectionMetaData: ours.** The page carries
  `<a id="Certificate_EncodingsConstant_
   _Value_
   _TIBEMS_SSL_ENCODING_AUTO(0x0000)…">`:
  an id spanning three lines that holds the next table's text. Flare's source bookmark is
  named that way and `markdown.anchor_marker` copies it. Staging drops the caption after it
  and everything after the table: the three `tibemsSSL_*` sections. "Appendix B: Monitor
  Messages" has the same kind of id (its 97% text). **12 pages, all EMS**: these two pages
  in 10.4.0, 10.4.1, 10.4.3, 10.4.4, 10.5.0, 10.5.1. No other TIBCO repo and no ibi repo has
  one (`git grep` of `wip`, 2026-11-11).
- **Configuring the FTL Server Cluster: not traced.** Staging serves the page with an empty
  article (26 KB of Markdown). Nothing in it is unusual: its `<…>` placeholders in code
  blocks render on 14 other EMS pages, and `wip` differs from `content-fix` only in note
  labels. Only the AEM side can say why. For the user to report to the AEM team.

**Fix — plan (parked 2026-11-11: logged under Phase 77, fixed in a later phase)**

| decision | choice | why |
|---|---|---|
| **An anchor whose name holds whitespace** | `anchor_marker` writes no marker for it | An HTML id cannot contain whitespace, so nothing can link to it; the platform also takes anchors from headings only (design §17). Writing it breaks the page; dropping it loses nothing |
| **Catching it if it comes back** | `validate`: a `<a id="…">` with whitespace in the id is an error, under an existing or one new code | 12 pages reached staging without a finding |

**Steps**

1. `transforms/markdown.py`: the rule above; a test with the EMS bookmark name.
2. `validation`: the check and its test.
3. Re-convert, reframe and sync EMS 10.4.0–10.5.1 to `content-fix` (the user, as `!`
   commands); `validate`; `verify` 10.5.1 after staging rebuilds.

- **The 7 `missing` are two pages staging serves broken — real losses, to trace:**
  - `user-guide/ftl-stores/…/configuring-the-ftl-server-cluster.md`: the served article is
    **empty** (26 KB of Markdown). The page opens with a YAML block holding
    `<name of FTL server #1>`-style placeholders.
  - `c-and-cobol-reference/connection/tibemsconnectionmetadata.md`: served up to the
    "Certificate Encodings" table, nothing after (the three `tibemsSSL_*` sections). Just
    before it is an `<a id="…">` whose id spans three lines and holds the whole table's
    text, written by the converter.

---

### Phase 59: A Generic Fix Is a Repair, Applied to Every Published Version — **Built 2026-10-23; R001 waves pending**

**Why.** Nearly every in-scope version is converted and published. A generic problem
found now, like the note labels AEM did not render (Phase 56), is in hundreds of
published versions at once, and re-converting all of them for a one-line rewrite is
the wrong cost. Phase 56 solved one such problem with one command (`fix-callouts`)
and no record of which versions it reached. Repeating that per problem would mean a
command, a report and a `versions.csv` column for each, and still no answer to
"which versions still need which fix".

Measured 2026-10-23 with `git grep` over every published repo, in under a minute:
**517 versions still hold 92,581 old-style notes** (60 ibi versions, 46,021 notes;
457 TIBCO versions, 46,560 notes). Statistica and ibi™ AI Assistant, already
repaired, hold none.

#### Decisions

| decision | choice | why |
|---|---|---|
| **A generic fix is a registered repair** | A module under `src/docushift/repairs/` with an ID, a title, its ticket, and three parts: **detect** (a count per Markdown file, with a `git grep` pattern where one can express it), **fix** (a text rewrite), **confirm** (the `verify` finding whose absence on staging proves it reached readers). R001 is Phase 56's note labels: detect `> [!KIND]`, fix `callouts.fix_markdown`, confirm no `VERIFY_PUBLISHED_CALLOUT_UNRENDERED` | One shape for every fix, so a new problem is a new module, not a new command, report and column |
| **The converter is fixed too** | A repair ships with the matching converter change, as Phase 56 did, so a new conversion never needs it. A repair's detect test runs on fresh converter output and must find 0 | A repair is the catch-up for trees already written, not a second place the fix lives |
| **What a repair may change** | Text-level only: matched lines rewritten, everything else byte-identical, line endings kept, fenced code untouched, idempotent (`fix_markdown`'s rules). A fix that changes the menu, page merges or file names is **not** a repair: those versions are re-converted and re-synced through the pipeline, and `verify --status stale` re-checks them | A repair is safe to run over hundreds of versions because it cannot move a page. Anything that can goes through the stages that own it |
| **Status per version per repair** | One `state.db` table, `repair_status`: slug, version, repair, state, count left, checked at, fixed at, commit, confirmed at. States: `needed` -> `fixed` (repo has none left) -> `confirmed` (a staging `verify` after the fix shows the confirm finding gone); `none` if the version never had it | One row shape for every repair. `fixed` and `confirmed` stay apart because AEM republishes later than we commit |
| **`versions.csv`: two columns for all repairs** | `_repairs_pending` lists what a version still needs with its count (`R001(1404) R002(12)`), blank when nothing is pending; `_repairs_date` is the last census | A column per repair grows without end. Filtering one column for non-empty is the to-do list |
| **One command group** | `docushift repair list` (the register, each repair's ticket and how many versions need it), `repair census --target-dir` (count every repair in every published version, read-only, `git grep` per repo), `repair apply <ID>` with `verify`'s selectors (`--bu`, `--family`, `--product`, `--version`, `--status needed`, `--max`, `--dry-run`). `fix-callouts` stays as an alias for `repair apply R001` | Waves work the same way as `verify` waves; nothing new to learn per repair |
| **All three copies at once** | `repair apply` rewrites the published version folder **and** its `output/` and `reframed/` trees, found through the catalog. It never commits: committing and pushing stay with the user | `sync` re-copies a page that differs from its local source, so fixing only the repo is undone by the next sync (the Phase 56 lesson) |
| **Census first, apply second** | `apply` refuses a version whose census is older than the version's last sync, and reruns the census for the folders it touched | The status shown is always measured, never assumed from a run that may have stopped halfway |
| **Progress on one page** | `reports/repairs/INDEX.csv` and `.html`: versions against repairs (needed / fixed / confirmed), filterable by family, linked from `reports/verify/INDEX.html` | One page answers "where are we with each fix" for a business reader |
| **How a finding becomes a repair** | A `verify` finding triaged `ours` whose fix is a text rewrite becomes a repair. Its triage entry gets `repair: R00N`, and `verify` counts it as explained only on versions whose repair is `fixed` but not yet `confirmed`. On a version still `needed`, it is a real issue again | Ties the two records together. A triage entry can no longer quietly excuse a version the fix never reached |

#### Steps

1. `repairs/__init__.py` (the register, the `Repair` shape) and `repairs/r001_note_labels.py`
   from `callouts.fix_markdown`. `fix-callouts` becomes the alias. Tests: detect, fix and
   idempotence for R001; a fresh conversion detects 0.
2. `state.py`: `repair_status` and its reader. `reporting/status.py` / `catalog.py`:
   `_repairs_pending`, `_repairs_date`. Tests: each state, and pending blank after a fix.
3. `repair census`: per repo `git grep -c` with each repair's pattern, a file walk where a
   repair has none; records every published version, 0 counts included. Tests on a small
   git repo fixture: counts per version folder, and a version with none reads `none`.
4. `repair apply`: selection, the three copies, census after, `--dry-run`. Tests: the
   three trees rewritten in step; a stale census refuses; a second run changes nothing.
5. `verify`: a version's R001 moves to `confirmed` when its staging check shows no
   unlabelled note; triage entries take `repair:`. Tests: confirmed after a clean staging
   run; a `needed` version's finding counts as an issue.
6. `repair list`, `reports/repairs/INDEX.*`. Docs: `user-guide.md` (the command group, how
   to add a repair), `design.md` (states, what a repair may change), `architecture.md`.
7. Runs (the user, as `!` commands): `repair census` over both repo folders; then R001 in
   waves, a family at a time: `apply`, commit, push, and `verify` after AEM republishes.

*Exit: the census covers every published version; R001 is applied to the first wave and
confirmed on staging for one product; `versions.csv` shows `_repairs_pending`; `ruff` and
the suite pass.*

#### As built (2026-10-23)

- `src/docushift/repairs/`:
  - `__init__.py`, the register and the `Repair` shape;
  - `r001_note_labels.py`, detect and fix through `callouts.fix_markdown`;
  - `run.py`, census and apply;
  - `report.py`, `reports/repairs/INDEX.*`.

  `state.py` gains `repair_status` (`record_census`, `confirm_repair`, `repair_rows`);
  `versions.csv` gains `_repairs_pending` and `_repairs_date`.
- `docushift repair list | census | apply`. `verify` confirms a `fixed` repair when its
  staging check shows the repair's confirm finding gone. A triage entry with
  `repair: R001` excuses the finding only where R001 is no longer `needed`.
  `config/verify-triage.yaml`'s note-label entry now names R001.
- **The census counts with `git grep -c`.** The first version opened every matched
  file: 17,253 files took a minute of file opens on Windows, and ibi alone took five
  minutes. Counting from git's index takes ibi to 50 seconds and both repo folders
  to about 2.5 minutes. The pattern also matches inside fenced code, so versions
  already recorded as no longer needing the repair are counted exactly, and a code
  sample never turns them back to `needed`.
- **CRLF:** the first pattern ended `[[:blank:]]*$`, which a CRLF line's `
` fails, so
  a CRLF checkout read as having no notes. It now ends `[[:space:]]*$`. Four ibi repos
  hold 4,110 CRLF Markdown files; checked, they carry the predecessor's `> **Note:**`
  and no `[!NOTE]`, so the counts did not change.
- **Backfill:** the two Phase 56 runs (`reports/fix-callouts-2026-10-2*.csv`) were
  recorded as `fixed`: ibi™ AI Assistant 9.3.8 and 17 Statistica-family versions.
- **Census, 2026-10-23:** R001 is **needed in 538 versions, 97,694 notes** (ibi 60 /
  46,021; TIBCO 478 / 51,673). It is fixed in 18, and none in 238. This is more than
  the quick count of 517 / 92,581 because `--untracked` also reads files not yet
  committed in the repos.
- **Not built as planned:** `fix-callouts` was not turned into an alias. It still
  rewrites the folders it is given and records nothing; `repair apply R001` is the
  tracked way, and the user guide says so.
- **A candidate R002:** the predecessor's notes (ibi CRLF repos) put a blank line after
  `> **Note:**`, which the user asked to avoid (Phase 56). Its own repair, if wanted.
- Tests: `tests/unit/test_repairs.py`, 10 tests (a real git repo fixture, CRLF
  included). `ruff` clean.
- **Left:** R001 waves, run by the user: `repair apply R001 --family ...`, commit, push,
  then `verify` after AEM republishes.

#### R001 reaches nested notes — **Built 2026-10-25; DOCOPS-267**

**Why.** The Container Editions wave (2026-10-25) left 3 notes as `[!NOTE]`
(`open-issues.md`). `callouts.fix_markdown` and R001's `git grep` pattern both accept a
marker line only when it is indent plus `>` marks with at most one space after each.
Two real shapes fail:

- `>    > [!NOTE]` -- a note in a list item inside a note: four spaces between the `>`s.
- `- > [!IMPORTANT]` -- a note opening a list item: the bullet comes before the `>`.

**Change.** One quote-prefix rule shared by the marker, label and run-in patterns:
optional indent, an optional list marker (`-`, `*`, `+`, `1.`, `1)`), then `>` marks
with any spaces or tabs between them. The prefix is reused verbatim, so the rewritten
line keeps its place (`- > **Important:**`, `>    > **Note:**`); depth is still the count
of `>`, so the body lines (`  > …`, `>    > …`) are matched at the same depth as before.
The `git grep` pattern widens the same way. Nothing else in `fix_markdown` changes.

**Measured before building:** how many such markers the published repos hold, so the
next census's jump is expected rather than alarming.

**Exit:** the three Container Editions notes fixed by `repair apply R001`, census and
`verify` clean on that family, the `open-issues.md` entry deleted; tests for both
shapes, a second run changing nothing, and the existing R001 tests unchanged.

**Built.** `callouts._QUOTE`, shared by the three patterns; `_continued` writes the blank
line before a table under a list note as `   >`, since `- >` would open a new item. The
`git grep` pattern widened to match. Census then apply on Container Editions fixed
exactly the 3 (`10d3308` on the pilot branch); `verify` clean on 1.3.4, 9.3.5, 9.3.8;
`open-issues.md` entry deleted. Tests: 4 in `test_transforms.py`, 1 in
`test_repairs.py`, the rest unchanged. **Measured, first 6 of ~64 repos:** the wider
rule finds 50 more notes than the old one (FOCUS 7, WebFOCUS 37, Adapters 2,
BusinessWorks 33, BW plug-ins 8, beyond Container Editions' 3) -- small against each
repo's count; every family's next `repair census` includes them.
- **Found while building: same-day apply reports overwrote each other.** The report is
  `apply-<repair>-<UTC date>.csv`, rewritten by every run, so applying R001 product by
  product kept only the last product. Now a run adds its rows to that day's file. The
  2026-10-24 file had already lost the WFCE rows of the first Container Editions run
  (`state.db` still records each version as fixed); it now holds DSML's and today's.

### Phase 60: Every Redirect Lands Where the Old Page Was — **Built 2026-10-24; DOCOPS-271**

**Why.** Every published version carries a `301.yml` (91 in `ibi-docs-aem`, 532 in
`tibco-docs-aem`), and a doc-class `301.yml` assembles them for the site. Nothing checks
them end to end. `verify` reads a `301.yml` only to find each page's old URL. A wrong row
sends a reader from a working page to a 404 or the wrong topic, and nobody sees it until
cutover.

**The AEM side consumes `301.yml` (confirmed 2026-10-24), so the tool keeps writing it** and
`verify` makes sure it is there and works.

**What it checks, per version, for ibi and TIBCO:**

0. **Present.** The version folder has a `301.yml` and the doc-class `301.yml` carries that
   version's rows, both parseable. A version published without one is lost, not warned:
   a missing map is every old URL breaking at once.
1. **Coverage.** Every page the old site serves (the cached Coveo sitemap, Phase 33) has a
   row, or is named with a reason (orphan, API tree, landing page).
2. **The `from` side was real.** Each `from` is a URL the sitemap lists. A sample is also
   fetched live, as `verify` does now.
3. **The `to` side exists.** It resolves to a page in the published tree, after the
   doc-class prefix (`us/en/...`, `.html`) is undone, and its `#anchor` is one the page
   has by `utils/anchors` — the rule AEM follows. The Phase 63 pilot did this by hand
   (`scratch/check_301_staging.py`): 155/155 on WFCE 9.3.7 and 9.3.8.
4. **Same topic.** The `to` page holds the `from` page's text, by `verify`'s sentence
   comparison. A row into the wrong page is the failure this phase exists for.
5. **Served.** On staging, `stg-docs.ibi.com/` + `to` answers with the page and not the
   home page, where the BU has a staging host. TIBCO has none yet (DOCOPS-257), so TIBCO
   gets checks 0–4. A version whose layout is not on staging yet (a pilot branch, not
   `wip`) is reported as not checked, not as failing; `--skip-published` skips it.

**Decided 2026-10-24 (the user):**

- **Presence always, rows by sample.** Every `verify` checks both `301.yml` files (check
  0) for every version. Checks 2–5 run on a **random sample of 10 rows per version**
  (`--redirect-sample N`, 0 skips), because checking every row is too slow; the seed is
  recorded in the report so a run can be repeated. Check 1 compares sets, not rows, so it
  stays whole.
- **Part of every `verify` run**, not a sub-command, with its own findings
  (`VERIFY_REDIRECT_*`), so a version's status covers its redirects and the triage file
  and waves apply unchanged.
- **Both files checked**: the per-version `301.yml` and the doc-class one AEM reads, since a
  sync bug would only show in the assembled one.
- **The redirect itself** (request `from`, expect a 301 to `to`) can only happen after
  cutover. Out of scope; recorded as a follow-up.

**Two `verify` false positives the Phase 63 pilot found, fixed here** (WFCE 9.3.7, 69
"lost", none real):

- **TOC match on unmerged reframed trees (57).** `verify` keys a page by its redirect
  target, which carries the top heading's anchor (`introduction.md#introduction`); the
  TOC lists the page bare, so every page read as `VERIFY_TOC_ENTRY_MISSING`. A fragment
  naming the page's top heading is dropped before matching.
- **Text compare on escaped Markdown (12).** Sentences with `\<placeholder>`, a table
  `\|`, or a bold label ("**Result** You" against the old "ResultYou") read as dropped
  though the text is there. Escapes are removed and a label is split from its sentence
  on both sides before comparing.

#### Built 2026-10-24

- **`verify/redirects.py`**, run by every `verify` (`--redirect-sample`, default 10;
  `--seed`, printed with each run and recorded in `VERIFY_REDIRECT_SAMPLED`). Presence
  and product-map agreement read every row (two files, no I/O per row); coverage
  compares the sitemap's page list with the rows, finding each live page's source by
  path, never through the map. Ten codes `VERIFY_REDIRECT_*` (below).
- **Staging (check 5) does not check anchors.** Whether AEM's served anchor matches
  `utils/anchors` needs a deployed page to look at; open until one is on staging.
- **Three more false positives found on the pilot, fixed:** a heading-only TOC row
  that Phase 63 gives a page read as every child `VERIFY_TOC_MOVED` (31 in 9.3.7);
  raw HTML in a page (`&lt;webfocus-ce&gt;`, `wfs-etc-<span>9.3.7</span>`); and a
  sentence split across blocks by a hard break or a `\` continuation. The text
  compare now falls back to letters and digits only, so a page that lost the spaces
  between words reads as present -- the price. WFCE 9.3.8's "qualifiedimage
  referencethat" is in the source (OKE chapters 6, 7), not a conversion loss.
- **Result:** WFCE 9.3.7 69 lost → **clean**; 9.3.8 **clean**. Both: maps present and
  agreeing, 10 rows followed, no published topic unmapped (11 and 14 live pages never
  converted; 5 and 10 orphans).

### Phase 61: Help Buttons Keep Working — a Redirect Map for CSH URLs — **Planned 2026-10-23; design to be finalised; DOCOPS-272**

**Why.** A product's Help button opens a context-sensitive help (CSH) URL on
docs.tibco.com. `convert` already records each identifier's topic in `csh.yml` (313
in `tibco-docs-aem`, 40 in `ibi-docs-aem`). But `301.yml` only maps page URLs, so at
cutover every Help button lands on a dead page.

**What it produces:** a `csh-301.yml` beside each version's `301.yml`, one row per
identifier. Each row has the old CSH URL in the form the product calls it, and the new
page URL with its anchor. `sync` assembles it at doc-class level the way it does
`301.yml`.

**The design question that decides the shape:** Flare's CSH URLs carry the identifier
in the fragment (`Default.htm#cshid=<id>`, or `Default_CSH.htm#<alias>`). A browser
never sends the fragment to the server, so a server-side 301 cannot see it. The options
are a client-side page at the old address that reads the fragment and forwards, query-form
URLs that AEM can match, or a per-identifier map that the AEM owners serve some other way.
**This needs the AEM owners' answer before building.** Steps:

1. Measure the CSH URL forms in the corpus, per engine (Flare `cshid=`, `Default_CSH.htm`,
   WebWorks and DITA maps), and which products' help actually calls which form.
2. Agree the served form with the AEM owners.
3. Write `csh-301.yml` in `convert`/`reframe`, and assemble it in `sync`.

### Phase 62: Verify CSH — Every Help Identifier Opens the Same Topic — **Planned 2026-10-23; design to be finalised; DOCOPS-273**

**Why.** `csh validate` (and `validate`'s `CSH_*` checks) prove that `csh.yml` resolves
inside the local tree. Nothing proves that an identifier opens the topic it opened on
docs.tibco.com, or that staging serves it.

**What it checks, per version, for ibi and TIBCO:**

1. **Old side.** A sample of identifiers is opened live through the old site's CSH
   entry point. The topic it opened is recorded (the CSH readers already know the
   source topic; the live check confirms the old site agrees).
2. **New side.** The identifier's target page exists, its anchor exists, and the text
   matches the old topic, using `verify`'s comparison.
3. **Served.** On staging, the target page and anchor are served.
4. **Redirect.** Once Phase 61 exists, the `csh-301.yml` row for the identifier lands on
   the same page and anchor.

**Decision:** part of `verify` (findings `VERIFY_CSH_*`, in the same status and triage).
Checks 1–3 do not depend on Phase 61, and are built first.

### Phase 63: Unmerged Doc Sets Get TOC-Shaped Folders Too — **Approved 2026-10-23; building; DOCOPS-274**

**Why.** AEM serves a page at the chain of TOC node filenames. Since Phase 29 `reframe`
lays folders out the same way (`packer.relocate`), so the repo path *is* the address, and
`301.yml`, `csh.yml` and `rename-map.csv` are right by construction. Only merged versions
get this. The 148 in-scope versions published unmerged by decision — ibi 96 (Flare),
TIBCO WebWorks 41, Streaming 8 (DocBook), Data Virtualization 3 — keep the source
layout: a rough check found 0.6% of their TOC entries in a TOC-matching folder (the same
check scores merged sets 68%). 120 are synced. Their `301.yml` targets are computed from
the repo path (`sync.redirects.published`), so they point at addresses AEM will not serve
and the redirects fail at cutover. The Phase 55 verify pilot cannot show this: its sets
already follow the TOC almost exactly.

**Approach (proposed): reframe with merging switched off.** A new `reframe.yaml` key,
`merge` (default `true`), set `false` for ibi, Streaming and Data Virtualization. Such a
version goes through `reframe` with every topic its own page, so naming, `relocate`,
link and anchor rewriting, `rename-map.csv`, `301.yml` and CSH come from the one code
path that already does them. `publish` then means "publish the reframed tree" and is
turned on for these sets. A separate layout step in `convert` was rejected: it would be
a second path calculation beside reframe's, which is the drift Phase 29 removed.

**Parent pages list their immediate children.** Every TOC node with children has a
page. Where the source gives it none, the generated page holds its title and one link
per immediate child — no grandchildren. `convert` already writes containers this way
(`index.md.j2`); this phase makes it hold for every parent the layout creates, in
merged and unmerged trees, and `reframe`'s self-check fails a parent page with no child
links. **Measured 2026-10-23:** of 2,597 generated pages in `output/`, 11 are blank
parents — Flare's hero-only landing stub (`LANDING_PAGE_EMPTY`, `flare.py`
`_landing_document`) writes a title and nothing else even when the TOC gives the page
children, e.g. ibi WebFOCUS Client 9.3.5–9.3.8 `_templates/releaseNotes.md`. That stub
gets the same child list.

**Steps:**

1. `merge: false` in `reframe.yaml` and the packer: one topic per page, no absorption;
   the review queue is not written.
2. The engine gate (`REFRAMABLE_ENGINES`, Flare and DITA) widens for unmerged runs to
   WebWorks and DocBook. Measure first whether their `toc.yml` and anchors read cleanly;
   if not, they follow in a second step.
3. Parent pages as above, with the self-check.
4. Pilot on the synced versions whose layout differs most from their TOC (one ibi Flare,
   one TIBCO WebWorks), chosen by measurement. Then family by family: reframe, sync,
   `validate`, re-apply Phase 59 repairs, re-run `verify`.

**Decided 2026-10-23:**

- **Page names come from titles**, the same rule as merged sets, so every file name in
  these sets changes along with its folder.
- **Translated WebFOCUS is the next phase, not this one.** The 27 `loc-` roots stay in
  the source layout until `reframe` gains `--locale` for unmerged runs.

#### Built 2026-10-23

- **`merge`** (`reframe.yaml`, default on; off for ibi, Streaming, Data Virtualization).
  Off, or for a WebWorks or DocBook version, `packer.single` makes one page per TOC row
  and no review queue is written. Left out of the policy digest while on, so its
  arrival re-cuts nothing.
- **`toc_folders`**, the rollout switch, off everywhere. The merge setting is per
  product, but TRA, Adapters and others hold Flare versions (merged) beside WebWorks
  ones (never merged), and holding every TIBCO WebWorks version to a reframed tree on
  commit would have stopped those syncs. Off, an unmerged version is skipped and
  publishes its converted tree as before; on for a family, it goes through `reframe`
  and `sync` refuses a missing or stale reframed tree. `reframes()` is the one gate
  `reframe`, `sync` and the dry run share. Not in the digest.
- **Parent pages.** `packer.list_children` gives a title-only page whose TOC row has
  children one link per immediate child; the self-check fails one left with none.
  **Merged trees have them too: 2,422 title-only pages in 119 merged versions**
  (measured over `reframed/`; not all are parents). `_ALGORITHM` 6 → 7, so every
  merged version re-cuts on its next `reframe`; boundaries do not move.

**Trial, 2026-10-23** (standalone, scratch output, merging off): WebFOCUS Client 9.3.8
(Flare), ActiveMatrix Adapter for IBM i 6.4.0 (WebWorks), Data Streams 11.1.1 (DocBook)
all `REFRAMED`, pages equal to `_md_files` (2,962 / 173 / 1,179), every self-check
passed. The blank Release Notes landing now lists its four version pages. `validate`
over the trial trees: no new link or anchor errors (Data Streams' 35 `LINK_BROKEN`
were links into its `-resources` repo, absent from the scratch target). **One real
problem: path length.** WebFOCUS Client's deep TOC put 50 pages past 260 characters
even under the short scratch root; `sync` skips such a version
(`PUBLISHED_PATH_TOO_LONG`).

**Path lengths, all 148, measured 2026-10-23** (layout only, at each version's current
published root; 5 not published yet): **60 of 143 versions would have pages over 260
characters, 4,129 pages in all.** WF Reporting Server 9/9 versions (2,645 pages), WebFOCUS
21/45 (1,183), FOCUS 9/9 (176), Container Editions 13/20 (31), BW plugins 4/19 (79),
BusinessConnect 3/12 (14), Adapters 1/6 (1); DI-ISM, Streaming, TRA, BusinessWorks and
Hawk none. Hand pins in `rename-map.csv` cannot cover 4,129 pages, so the rollout needs a
decision on long paths before those 60 versions move (below). The other 83 can go first.

**Decided 2026-10-23: shorten names automatically.** Built as `packer.fit`, run after
`relocate` and before `override` (a pinned name still wins). Only chains with a page past
the limit are cut, all of each chain: a folder and the page it is named after are one
name. Every name on those chains is cut by `naming.shorten` to one cap per version, the
longest cap that makes every page fit; a cut name meeting a sibling takes a suffix. The
budget is `published_help_length` (moved from `convert` to `sync.distributor`, so both
stages measure the same folder) under `published_root_length`. Findings
`REFRAME_PATH_SHORTENED` (note) and `REFRAME_PATH_TOO_LONG` (warn, if a chain cannot fit
even at 8 characters a name).

**Re-measured, all 148, 2026-10-24:** every page fits. 66 versions take shorter names
(more than the 60 over the limit, since the configured root is `tibco-docs-aem`'s 24
characters, 2 more than `ibi-docs-aem`): 33,289 of their 104,274 pages move, most of
them descendants of a cut folder. Caps run from 49 characters down to 20 (WF Reporting
Server 9.3.8, 2,954 of 3,020 pages; 9.3.3–9.3.7 at 25).

**Pilot, 2026-10-24: WebFOCUS Container Edition 9.3.7 and 9.3.8.** `toc_folders` and
`publish` on for that product only (`reframe.yaml`), so `sync` refuses its other 18
versions until they are reframed. Both reframed (59 → 64 and 100 → 110 pages; 9.3.8
shortened 48 names) and synced to the branch `phase63-pilot-wfce-938` of
`en-us-ibi-container-editions-userdocs`, pushed, **not `wip`**: the staging build runs
from `wip`, production from `main` (`cloudbuild-*.yaml`). 9.3.8 had never been committed.

- **Redirects.** Each `301.yml` `to` prefixed with `https://stg-docs.ibi.com/` resolves
  to a page and a heading anchor in the published tree: 155 of 155. No live page lacks a
  row except the 3 generated parents per version and the `unfiled/` orphans (5 and 9),
  which the 2026-10-07 rule leaves unpublished. Resolved on disk only; the staging check
  waits for the layout to reach staging.
- **Staging addresses all change.** AEM already serves these sets at the TOC chain, but of
  *file* names (`_section_installation_and_deployment_guide/using-images-for-docker/…`).
  Of 55 comparable 9.3.7 pages none keeps its staging address: 26 differ by a cut name,
  29 by the title rule alone. Title names were kept (the user, 2026-10-24); if docs.ibi.com
  serves those addresses publicly, they need redirects too, which `301.yml` does not carry.
- **`validate`.** 9.3.7 clean. 9.3.8: 66 `ANCHOR_MISSING`, all the in-page contents links of
  one orphan, `unfiled/temp/WebFOCUS_Container_Edition.md`, unchanged by this phase.
- **R001 reverted by the sync.** `wip`'s 9.3.7 carried the note-label fix in 38 pages; the
  re-sync rewrote 39 back to `> [!NOTE]`, and 9.3.8 never had it. Held until `verify`
  shows whether other repairs are needed.

**Container Editions rolled out, 2026-10-25.** `toc_folders` and `publish` moved from the
product to the family. 20 more versions reframed (729 topics → 823 pages; 13 shortened
names), the 22 online-help versions synced to the same branch, R001 applied after the
sync (`repair census` first: its record still said "none"), pushed as `ec9b89f`. `verify`
with Phase 60: **22 of 22 clean**. Open: R001 skips 3 notes nested in a quote or list
(WFCE 1.3.4 and 9.3.5 health-check page, 9.3.8 FIPS page). DSML Services 1.0.7 has no
sitemap page list (confirmed by the user), so it got its `301.yml` from a template
declared in `origin-urls.yaml` that reproduces every sitemap URL of the other seven
versions; no 1.0.7 URL was fetched.

**Rest of ibi rolled out, 2026-10-25** (run handed over by the user). WebFOCUS 45
versions (30,723 pages), Reporting Server 9 (22,105), FOCUS 9 (17,998), DI-ISM 11
(4,198): all `REFRAMED`, none failed; each synced to its repo's `phase63-<family>`
branch, R001 applied after the sync, pushed (not `wip`). Legacy is PDF-only and left
off. `verify` ran local-only (`--skip-published`), as for Container Editions. Found:

- **`verify` counts translated topics as lost.** WebFOCUS 9.3.5+ (and App Studio 9.3.0)
  and Reporting Server packages put ja/de/fr/es topics in the one TOC; the English check
  reports each as `VERIFY_TOPIC_MISSING` (~68,000 rows for WebFOCUS, ~9,400 for Reporting
  Server). The real English findings are tens per product. Needs a fix in `verify`.
- **`sync` copies whatever a PDF version's `doc/` holds.** WebFOCUS Client 9.1.0 and
  9.1.1 carry a 530 MB help-server zip each (a packaging mistake, `open-issues.md`);
  GitHub refused the push and they were removed by hand. Needs `sync` to skip archives.
- R001 fixed 49k notes in `output/` and `reframed/` for WebFOCUS: a one-time catch-up
  (it had never been applied there); `apply` fixes all three trees, so a later sync
  does not revert it. All 96 ibi versions read nothing pending.
- No `301.yml` for the 5-language versions (`ORIGIN_TEMPLATE_UNDECLARED`), as before:
  WebFOCUS 9 versions, Reporting Server 4.

**Data Virtualization, approved 2026-10-26 (DOCOPS-254).** First publish of 8.9.0, 8.8.1
and 8.8.0, straight into the new layout, with the 102 source errors per version left as
they are (the team is told; fixes follow). Trial on 8.9.0 into `C:/tmp`: `REFRAMED`,
10,152 topics → 11,056 pages, ~5 min; longest path 143 characters inside the version,
so nothing near 260. **One fault: the package's five help systems are all titled
"Spotfire® Data Virtualization"**, so their top folders came out `spotfire-data`, `-2`,
`spotfire-data-virtualization`, `-3`, `-4` in reading order. Named by the help system
their landing page comes from: adapter guides (6,478 pages) `adapters`, `onlinedocs` (2,966)
`user-guides`, `BusDirHelp` (76) `business-directory`, `DeployManHelp` (41)
`deployment-manager`, `WebUI_onlinehelp` (39) `web-ui`; in 8.8.x the main guides are
`StudioHelp` and the Web UI `WebUI`, titled "TIBCO Data Virtualization". A `rename-map.csv`
pin moves one page, not its folder, so every page under each is pinned — a prefix swap
over the map's `new_path` (9,605 rows in 8.9.0, 9,574 in 8.8.1, 9,567 in 8.8.0). 1,448 topics in no TOC go to `unfiled/` (Phase 43). Steps: `toc_folders` and
`publish` on for the family; `reframe`; swap the prefixes in the three maps; `reframe`
again; `sync`; R001; `validate`; `verify --skip-published`.
**Run and pushed the same day** (repo `main`, 1ac1167a, 33,776 files): 32,058 pages,
`RENAME_MAP_APPLIED` 28,746, none refused; R001 none needed (census). `validate`: 6
`LINK_BROKEN`, all the example `<a:->` read as a link; 145 `ANCHOR_MISSING`. `verify`
reads all three `lost`, every cause a fault in the check (`open-issues.md`): 10,488 of
10,510 `VERIFY_TOC_ENTRY_MISSING` are old TOC links to `page#anchor` against a toc.yml
row for the page; 25 `VERIFY_TOPIC_MISSING` are TOC paths in other letter case
(`FileDatasources` for `FileDataSources`), published and in the TOC; `VERIFY_TEXT_DROPPED`
reads `\<` as different text. Real: `&amp;`/`&gt;`/`&quot;` on Text Escaping render as
the characters.

### Phase 64: One Language Per Check, and No Archives Published — **Done 2026-10-26; DOCOPS-275**

**Why.** The ibi rollout of Phase 63 (2026-10-25) turned up three faults with one
shape — a step that reads a multi-language or mixed package as if it were one English
doc set — and one cost. Measured on the rollout:

- **`verify` reports translated topics as lost.** WebFOCUS 9.3.5+ (and App Studio
  9.3.0) and Reporting Server ship `html/{de-de,en-us,es-es,fr-fr,ja-jp}` as separate
  Flare roots. `convert` keeps the English root (`roots.root_locale`), but
  `verify.driver._flare_tree` reads every root's TOC and reports each non-English
  entry `VERIFY_TOPIC_MISSING`: ~68,000 rows for WebFOCUS, ~9,400 for Reporting Server,
  against tens of real findings per product. Every such version reads `lost`.
- **No `301.yml` for 13 versions** (WebFOCUS 9, Reporting Server 4;
  `ORIGIN_TEMPLATE_UNDECLARED`). `origins.derive` is handed all five languages' pages,
  so "under `html/en-us`" and "under `html/ja-jp`" place the same topics and tie
  (Client 9.3.5: 2,788 against 2,788). **Measured 2026-10-26 with `derive` on the
  `en-us` pages only: 11 of 13 get a template** with no runner-up. The two that do
  not: App Studio 9.3.8 (257 of 323 placed, under the 90% `MIN_COVERAGE`) and DSML
  Services 9.3.8 (its 18 listed pages have no `en-us` segment).
- **`sync` publishes any file in a document folder.** WebFOCUS Client 9.1.0 and 9.1.1
  ship a 530 MB help-server zip in `doc/` (a packaging mistake, `open-issues.md`).
  It reached the branch and GitHub refused the push. Across every extracted package
  the four document folders hold 4,900 PDF, 1,215 TXT, 13 Excel, 1 Word and those
  2 zips; no other file is over 100 MB.
- **The cost was `verify`, not `reframe`.** From `runs`: reframe 66 min for 74
  versions, sync 41, validate 31, verify ~880 (of which 619 was one family-wide run
  against staging, killed). A local `--product` run of WebFOCUS Client took 87 min,
  partly re-checking its 27 unchanged `loc-` folders. `state.db` is 857 MB; 1.35M
  of its 1.70M `findings` rows are `verify`'s, and `report --prune` deletes rows
  without `VACUUM`, so the file never shrinks.

**Steps:**

1. **`verify` reads one language.** `_flare_tree` takes only the roots whose
   `root_locale` is empty or `same_language` as the folder's locale — the rule
   `convert` already applies. Test: a two-root (en-us, ja-jp) fixture reports no
   `ja-jp` entry for the English folder and no English entry for the `ja-jp` one.
2. **`verify` honours `--locale`**, the selector `convert`/`sync` already take. Default
   unchanged (every published folder); `--locale en-us` skips the `loc-` trees, for a
   check after an English-only change.
3. **`derive` sees one language.** In `origins.build`, an English run whose page list
   has an `en-us` segment and another locale's derives from `in_locale(pages,
   "en-us")`; a list with no `en-us` segment is used whole, as now. Localized runs
   already filter (Phase 57). Test with the Client 9.3.5 tie. Then measure the whole
   catalog for versions whose `301.yml` appears or changes, before any re-run.
4. **`sync` skips archives and oversized files.** In `router.route_version`: skip
   `.zip .war .jar .ear .tar .gz .tgz .7z .rar .exe .msi .dmg`, and anything of
   100 MB or more (GitHub's limit), with a new finding `SYNC_DOCUMENT_SKIPPED` (warn,
   §7.5) naming the file and size. A denylist rather than an allowlist, so an
   unexpected document type is still published.
5. **`report --prune` compacts.** `VACUUM` after the delete. First confirm Phase 58's
   kept results (`verify_result`, `reports/verify/`) do not read pruned `findings`
   rows.

**Runs after the build** (the user, as `!` commands, unless handed over):

- Re-reframe and re-sync the 11 versions that gain a `301.yml` onto their
  `phase63-<family>` branches; push.
- `docushift --locale en-us verify --bu ibi --skip-published` over WebFOCUS and
  Reporting Server; expected: no translated-topic rows, `lost` only where real.
- Declare a template for DSML Services 9.3.8 and look at App Studio 9.3.8 by hand.
- `report --prune --keep 50`; record the `state.db` size before and after.

**Not in this phase:** running `reframe` versions in parallel (66 min was not the
bottleneck), and the R001 re-run (not needed; see the rollout note above).

**Docs:** `user-guide.md` (`verify --locale`; sync skips archives), `design.md` §10.4
(the skip rule), §7.5 (`SYNC_DOCUMENT_SKIPPED`).

*Exit: the ibi English verify shows no translated-topic rows; 11 more versions publish a
`301.yml`; a package's archive is reported, not published; `state.db` shrinks on prune.*

#### Built 2026-10-26

- **One root rule.** `engines.roots.by_language` is convert's `_without_localized`
  selection lifted out unchanged (findings and messages as before); `verify` reads
  its old TOC and landings from the roots it keeps.
- **`--locale` is the existing top-level option, not a new `verify` one.** Phase 57's
  `docushift --locale` already names a run's language (and its `state-<locale>.db`); a
  second `--locale` on `verify` would have meant something else under the same name.
  Given, `verify` keeps that language's folders; absent, every language, as before.
- **`origins.for_locale`** replaces the four "narrow if localized" sites (convert,
  convert's inputs key, reframe, reframe's inputs key) and `verify`'s. **Measured over
  all 562 converted versions:** 17 page lists narrow, all multi-language: the 11
  that gain a template, App Studio 9.3.8 (still 257 of 323), WebFOCUS Client, App
  Studio and Reporting Server 9.3.0 and Data Virtualization 8.8.0/8.8.1 (template
  already derived; same answer). Every other version's list, and so its digests, is
  unchanged. Those 17 read as changed inputs: `reframe` re-cuts the 15 ibi ones on
  its next run, and `convert` would re-convert all 17 if run over them.
- **`sync`** skips archives and files of 100 MB or more (`router.unpublishable`),
  reported as `SYNC_DOCUMENT_SKIPPED` (§7.5).
- **Pruning, changed from the plan after its check:** `verify` does read pruned rows.
  `latest_counts` explains a missing topic from the drops its *conversion* recorded,
  usually weeks and hundreds of runs back, so "keep the newest N runs" would have made
  every known drop read as lost. `prune_findings` now keeps each version's latest rows
  of `READ_BACK_CODES` (the codes `verify` reads, one constant for both), then
  `VACUUM`s.
- **Run 2026-10-26:** `report --prune --keep 50` took 45 min: the keep rule ran a
  per-row "latest run" subquery with no index. Pruned 327,801 rows from 712 runs,
  kept the 945 drop rows (350 versions); `state.db` 886 → 789 MB, most rows being in
  the newest 50 runs. Rewritten as one grouped query: 12 s on a copy, where
  `--keep 20` gave 185 MB.
- Tests: roots selection, the two-root package, `--locale` selection, the 9.3.5 tie
  and a single-language list, the archive skip, prune keeping drops and shrinking.

**Runs, 2026-10-26** (the user). `reframe` re-cut exactly the 15 changed versions;
the 11 gained `301.yml`; `sync` re-copied those 11 and reported both help-server
zips as `SYNC_DOCUMENT_SKIPPED`; census: R001 nothing pending. English-only `verify`
(45 + 9 versions): no translated-topic rows; losses 0-20 per version, except Client
and Reporting Server 9.3.8 (83, 77): 66 each are `VERIFY_REDIRECT_UNMAPPED`, release
notes the old site moved to `/relnotes/en-us/` in 9.3.8, outside the one template a
version derives. Left open (`open-issues.md`) with App Studio 9.3.8 and DSML 9.3.8.
Pushed `phase63-webfocus` b9ba879c, `phase63-wf-reporting-server` a4da3240.

---

### Phase 65: One Page Says Where the Migration Stands, Down to the Version — **Done 2026-10-26; DOCOPS-280**

**Why.** The user asked for one overall view of the migration with drill-down to the
details. `reports/conversion-status.html` (DOCOPS-197) was built before Phases 55–59
and its stages end at "synced". It cannot show `verify` or `repair`, and its five
summary sections each slice the same versions a different way. Measured on
`config/versions.csv`, 2026-10-26:

- **5,192 versions catalogued**: 1,284 out of scope, 1,505 retired, 1,664 not
  selected, **739 in the migration**. Of those 739: 4 not started, 1 format unknown,
  52 converted, 510 merged, 172 PDF-only.
- **Placed in the repo trees:** 724 of the 739; 7 more `sync-failed`. **Verified:**
  54 clean, 38 `lost`, the rest not yet verified. 431 have repairs pending (R001).
- **81 placed versions are no longer in the migration**: 77 `not-selected` and 4
  `retired` that `sync` placed before they were deselected. No page shows them today.

**The page — one stage ladder, read the same way at every level.** A version is at the
furthest step it has reached: *not started → downloaded → built* (converted, merged or
PDF-only) *→ placed* (synced) *→ verified clean*. Separately from the ladder, a version
can be marked *needs attention* for any of: blocked (download, format or failure),
`sync-failed`, `lost`, repairs pending, or placed but no longer selected. Each mark is
shown with an icon and a label, never by colour alone.

1. **Headline row**: four number tiles (in the migration, placed, verified clean,
   needs attention), plus one line of text giving the catalogue context (out of scope /
   retired / not selected). These are numbers, not a chart.
2. **Where it stands**: one horizontal bar across the 739, split by ladder step. One
   hue running light to dark, with a legend and labels on the segments. Clicking a
   segment filters the table below.
3. **Drill-down table**: business unit → family → product → version, each level
   expanding in place. A row shows its version count, a small copy of the same bar, and
   its needs-attention count. A version row shows each step with its date, the engine,
   the verify result, the repairs pending and the reason it is blocked. Filters sit in
   one row above the table: business unit, family, step, needs attention only, and a
   search box. Every bar segment has a hover tooltip.
4. **Kept from the old page, below the table:** merging topics into pages, the quality
   check, agreement with the docsite team's list, and decisions needed. **Dropped:** the
   four sections the table now covers (selected versions, the sheet's status, family
   progress, what has been converted).
5. **Work done, from Jira** (added by the user 2026-10-26).
   The data is DOCOPS sub-tasks with story points (1 SP = 8 h). It covers only the
   descendants of this work's epics (DOCOPS-5, 74, 75, 139, 153, 170), never another
   team's issues. Shown as:
   - number tiles: SP done, SP in progress and SP not started, plus sub-tasks done of
     total;
   - SP by story, as one horizontal bar per story split done / in progress / not
     started, sorted by total. Click a story to list its sub-tasks (key linking to
     Jira, status, SP, resolved date);
   - SP finished per week, as columns. **Caveat:** most sub-tasks were logged on
     2026-10-07 for work already done, so their resolved date is the logging date. Work
     labelled `retro` therefore shows as one "before October" column instead of a
     spike on 7 October.

   The page builder has no Jira access. `scratch/fetch_docops.py` writes
   `reports/jira/docops-snapshot.json` (one paged search, using the API token kept
   beside `apply_docops_plan.py`, never copied into this repo). The builder reads the
   snapshot and the page shows its date, so a rebuild works offline.

**Steps:**

1. `build_conversion_status.py`: one function places each version on the ladder and
   collects its attention reasons from `_status`, `_sync_status`, `_verify_status`
   and `_repairs_pending`. An unknown value stops the build and names the value, as it
   does today. Rows are packed for size, as now.
2. Template: the four sections above. Light and dark themes. The colours are checked
   with the dataviz validator for both themes, and the page is rendered and screenshotted
   at both widths before it counts as done.
3. Rebuild `reports/conversion-status.html`. Check its totals against a direct count of
   `versions.csv` (739, 724, 54, and the attention count).

**Not in this phase:** GitHub push, AEM publish and redirect go-live as steps (the tool
holds no record of them; the user chose verify as the end point); a `docushift
report` command (DOCOPS-197's open item).

**Docs:** `CONTEXT.md` §2's `reports/` line (what the page shows). No CLI change.

*Exit: the page opens on the headline and the bar, its numbers match versions.csv, and
any version can be reached in three clicks from its business unit.*

#### Built 2026-10-26

- **Steps as built:** `place()` in the builder; `issues` and `stale` verify results
  (Phase 58) are handled too: `issues` is an attention reason, `stale` stays "placed".
  `explained` counts as checked. A merge that failed keeps its "built" step.
- **Measured on the rebuild:** 54 checked, 240 placed, 430 fixes pending, 10 built, 1
  downloaded, 4 not started (739). 127 need attention: 81 deselected, 38 lost, 7
  sync-failed, 1 format unknown.
- **Merge chart** counts only versions with fewer pages than topics. The families laid
  out unmerged (Phase 63) have one page per topic and would read as "−0%".
- **Dropped from the old page:** the funnel, sheet status, family table, converted and
  blocked sections (the drill-down covers them), and two hand-written decisions (family
  review, old web addresses). Every decision and next step is now worked out from the data.
- **Only this migration's issues are kept** (user, 2026-10-26). `fetch_docops.py` keeps the
  six work epics and what sits under them before writing: 192 of DOCOPS's 276 issues. No
  other team's issue reaches the snapshot or the page.
- **Jira:** the user ran `fetch_docops.py` (it reads the API token), 276 issues. 162
  sub-tasks are under this work's epics. 3 more are excluded: TIBCO release work
  (DOCOPS-202) and Citrix (DOCOPS-65). 52.75 SP done (102 sub-tasks; with the 3 excluded
  this matches Jira's 105 done), 10 in progress, 26.25 not started. `retro` work: 29.25 SP.
- **Weeks are bucketed in UTC.** Local dates in IST put every week on a Sunday and
  doubled the empty weeks.

### Phase 66: Every Version's Documents Are Verified, PDF-Only Versions Included — **Built 2026-10-27; runs pending; DOCOPS-285**

**Why.** `verify` read only `online-help` folders (`driver.DOC_CLASS`), but
`_verify_status` reads `not-verified` for every published version it has no result for
(`reporting.status._verify`). A `pdf-ready` version publishes only to `user-guides`,
`release-information` and `reference-documents` (Phase 39), so it could never leave
`not-verified`. Measured on `config/versions.csv`, 2026-10-27: **172 `pdf-ready`
versions are synced, all `not-verified`**: 102 ibi, 68 TIBCO, 2 Spotfire. And a version
with online help had its documents (PDFs, readmes, licences) beside it unchecked, so a
missing or misplaced PDF could not show.

**What "clean" means for documents.** What the package ships is what readers get: every
document `sync` would publish is in its doc-class folder with the package's bytes,
`index.md` links to it, and nothing else is there. Same verdicts as online help: `lost`
for a missing or altered document, `issues` for a listing or leftover problem. A version
with online help reads `clean` only when its pages and its documents both are.

**Steps:**

1. **Selection.** `Verifier.selection` takes every online-help version folder, as
   before, plus each PDF-only version once: a primary-locale `(slug, segment)` with a
   folder under any `router.DOCUMENT_DOC_CLASSES` and no `online-help` folder. `--bu`,
   `--family`, `--latest-only`, `--status`, `--max` and `--product`/`--version` apply
   unchanged.
2. **Every version's documents are checked.** A version with online help runs the
   document check after its page checks, primary locale only (`sync` publishes no
   documents to a `loc-` tree), and its findings count toward the one verdict. A
   PDF-only version runs the document check alone.
3. **The expected set comes from `sync`'s own routing.** `router.route_version` over the
   extracted tree, grouped per doc-class as `_sync_doc_class` groups it, so verify and sync
   cannot disagree on names. Files `unpublishable` skips (archives, over 100 MB, Phase 64)
   are not expected. No extracted tree: skipped with "extracted package not on disk",
   as online help is.
4. **Four checks per doc-class folder**, with the codes in the
   [register](#75-the-findings-register-living): `VERIFY_DOCUMENT_MISSING` and
   `VERIFY_DOCUMENT_CHANGED` (byte for byte) are errors; `VERIFY_DOCUMENT_UNLISTED`
   (not linked from `index.md`) and `VERIFY_DOCUMENT_EXTRA` (any file but the documents
   and `sync.distributor.RENDERED`) are warnings. Triage works as for any code.
5. **Recorded like any version.** One `verify_result` row; the per-version CSV has one
   row per document after the page rows (`old_url` blank, `local_source` the package
   path, `new_path` `<doc-class>/<file>`, `published_status`). Scope is unchanged:
   the document check is local in every scope.
6. **`stale` reads both placements.** `_verify` compared the result's date with `sync`'s
   event only; it now takes the later of `sync` and `sync-docs`, so re-publishing either
   the help or the documents after the check reads `stale`.
7. **Tests:** a PDF-only fixture reading `clean`; one per code; a release note moved
   between doc-classes; a help version with a missing PDF selected once and reading
   `lost`; `stale` after a later `sync` or `sync-docs`.
8. **Run** per business unit: `docushift verify --target-dir ../ibi-docs-aem --bu ibi`
   (and `../tibco-docs-aem` for TIBCO and Spotfire). The 54 `clean` and 41 `lost`
   help results recorded before this phase keep their verdict until their versions are
   verified again. Results noted on each BU's docs issue.

**Not in this phase: staging.** AEM serves PDFs from paths the repo does not name, and
verify derives no staging URL (`architecture.md` §7.7). Checking that staging serves each
PDF waits until one served PDF's URL has been read from its served index page.

**Measured 2026-10-27**, read-only runs of the document check (nothing recorded):

- **PDF-only versions — ibi: 84 clean, 3 `lost`, 23 not checkable. TIBCO: 77 clean,
  7 not checkable.**
- **The 3 `lost` are real**: Omni-Gen, Omni-Gen MDM and Omni-HealthData 4.3.0 publish
  their release notes under `user-guides`, where today's router sends them to
  `release-information`. Published before that rule; a `sync` of the three fixes them.
- **15 synced `pdf-ready` versions have no extracted package on disk**, so nothing to
  compare: Reporting Server 9.1.0–9.2.7 (13) and BusinessWorks EDI Healthcare and
  Standard 6.3.1. They need `extract` before `verify`. The other 15 not checkable
  are `not-selected`.
- **Help versions, two families: all clean.** TIBCO EMS 7 of 7 (6–7 files each),
  ibi WebFOCUS 45 of 45 (4–30 files each).
- **The cost is small beside the page checks.** EMS ~1.5 s a version; WebFOCUS ~3 min
  for 45, most under 2 s, the worst 20 s (Client 9.3.5). Most of it is
  `route_version` finding the help roots in a large package, which `sync` pays too.

**ibi run, 2026-10-27** (local, per family; `jira.md` Verify waves has the per-family row):

- **PDF-only: 102 of 102 synced versions `clean`.** First the three Omni-Gen versions were
  re-synced and Reporting Server 9.1.0–9.2.7 re-extracted. iWay BAM and TPM 8.0.5 looked
  absent because the local `wip` was behind: the team had pushed them on 26 Oct. Clean.
- **No `VERIFY_DOCUMENT_*` finding in any ibi version**, help versions included.
- **Translated folders were not checked.** `version` read the package from
  `extracted_dir`, which has no primary fallback, so `--locale ja-jp` skipped every version
  ("extracted package not on disk"). Fixed 2026-10-28: `cfg.extract_path`, which falls back
  and is the same path for English, with a test. Still open: without `--locale`,
  translated folders are compared with the English output map and their result replaces
  the English one (same `(slug, version)` key and report file name).
- **Translated folders, 2026-10-28, after the fix: all 23 `lost`**, from help-page findings
  (Reporting Server ja-jp 5; WebFOCUS ja-jp 10, de-de, fr-fr, es-es 4 each). Most of it is
  one source fault: Client 9.3.8's de/es/fr/ja TOCs list ~1,020 pages their language folder
  does not ship (`html/ja-jp/dev-reporting-apps/INDEX.htm` is only under `html/en-us`),
  so each reads 1,072 `VERIFY_TOPIC_MISSING` beside the convert's `NAV_NODE_DROPPED` 1,018.
  They were dead menu entries on the old site too. Correction, same day: 1,069 of the 1,072
  are in no language folder, English included. The translated packages ship an older
  Functions Reference menu (`focus-functions/`, `_z-temp-pages/`; the pages ship under
  `functions/`). Triaged as `source` in `verify-triage.yaml`; list in
  `reports/verify/ibi/ibi-webfocus-client/9.3.8-translated-menu-gaps.csv`. Re-checked:
  1,069 explained, still `lost` on 18 (3 English-only pages, 7 images, 8 text). The four languages' reports for one
  version on one day share a file name, so only es-es's is kept (open issue).
- Run time: under 2 h for 6 families (18:27–20:21, a first Reporting Server pass included); WebFOCUS 37 min, Reporting Server 28.

**Follow-up, done 2026-10-28: an emptied doc-class leaves no version list.** Found re-publishing Omni-Gen 4.3.0. `_withdraw` removes a version folder
the package no longer feeds, but not the doc-class folder around it. `finish_product`
then lists every doc-class folder that exists and `_write_dropdown` writes its
`version.yml` from the version folders present: none, so `versions:` with no rows. AEM
shows the product a User Guides section with nothing in it. Measured 2026-10-28 over every
tracked `version.yml` in both publishing trees: **3**, Omni-Gen, Omni-Gen MDM and
Omni-HealthData `user-guides/` (Legacy).

1. **`finish_product`: a doc-class folder with no version folders publishes nothing.**
   Its rows are merged as now; if nothing survives (no hand-written row), its
   `version.yml` is removed and so is the folder, if that leaves it empty. A version
   list that keeps a hand-written row is left as the merge writes it, which is today's
   rule (`versions.merge`: a row nobody regenerates is somebody's only copy).
2. **Tests:** withdrawing the last `user-guides` version leaves no `user-guides/`; the
   same with a hand-written row keeps `version.yml` with only that row; a doc-class with
   versions is unchanged.
3. **Clean the 3.** Fetch the Legacy repo, re-sync the three 4.3.0 versions (no content
   change, `finish_product` removes the empty folders), commit to `wip` and push. Then
   the open issue closes.

Logged on DOCOPS-285: found by this phase's runs, and small. Built as
`Distributor._drop_emptied`; the 3 removed from Legacy `wip` (pushed) the same day.

**Follow-up 2, done 2026-10-28: each language checked against its own conversion, and
its own report.** Both found in the ibi run above.

- *Without `--locale`* (the default, "every published language"), a `loc-` folder is
  verified with the primary run's state: the English `output_map` (so a WebFOCUS ja-jp
  folder read ~4,000 topics lost), and its result recorded in `state.db` under the same
  `(slug, version)`, replacing the English result that `_verify_status` reads.
- *With several `--locale` runs on one day*, every language writes
  `reports/verify/<bu>/<slug>/<version>-<date>.csv`, so only the last is kept (Client
  9.3.5–9.3.8: es-es overwrote ja-jp, de-de and fr-fr on 2026-10-28).

1. **The default run checks each language with its own state.** The CLI groups the
   selected folders by locale. Primary-locale folders run as now. Each other locale gets
   its own `ConfigManager(locale=…)`, `state_store()` and `FindingsRun`, the same objects a
   `docushift --locale ja-jp verify` builds, so its findings and `verify_result` go to
   `state-ja-jp.db` and nothing of it reaches `state.db` or `versions.csv`. `--locale`
   keeps narrowing to one language, as in Phase 64.
2. **A translated report is named for its language:**
   `<version>-<locale>-<date>.csv` / `.html` for a non-primary locale; the primary
   name is unchanged, so existing links in `INDEX` hold.
3. **Tests:** a default run over an English and a `ja-jp` folder records the English
   result in the primary state and the `ja-jp` one in the locale state, each compared
   with its own output map; two locales on one day write two report files.

Built in the `verify` command (`run_for`) and `report.version_paths`; the CLI test fails
on the old code (the `ja-jp` result is not in `state-ja-jp.db`).

Not in this follow-up: `reports/verify/INDEX` and `_verify_status` stay English-only, as
`versions.csv` is (Phase 57); a translated result is read from its report and
`state-<locale>.db`.

### Phase 67: API References Publish Verbatim Past 260 Characters — **Built 2026-10-28; run pending; DOCOPS-122**

**Why.** User decision, 2026-10-28: API references are published exactly as the developers
ship them, and the system must handle paths over 260 characters rather than refuse them.
Today `sync` refuses an API tree whole when any file would publish past 260
(`_overflowing`, `PUBLISHED_PATH_TOO_LONG`), and `validate` reports `PATH_TOO_LONG` on
`api-references/` too. Measured on `state.db`, 2026-10-28: the only API trees refused are
Service Grid 3.4.3 and 3.4.4 (Mediation Java API, `…/com.tibco.amf.platform.runtime.extension/…`,
276 characters at worst). Their help pages already publish.

**The cost, said plainly.** §4.4's rule was "published paths are held to 260" because a
reader outside this tool may not open a longer one. Lifting it for API trees moves that
burden downstream: `git` on Windows needs `core.longpaths=true` in each `-resources` repo
(not set today in `en-us-tib-bpm-userdocs-resources`, so `git add` would fail with
"Filename too long"), and anyone opening the tree in Explorer needs Windows long-path
support on. Online help and the three document doc-classes keep the 260 rule.

**Steps:**

1. **`sync`.** `sync_api_references` no longer refuses an over-limit tree. The copy already
   goes through `long_path` on both ends. In place of the refusal it records one note per
   version, `PUBLISHED_PATH_LONG`, with the count of files past 260 and the longest.
2. **`validate`.** `check_lengths` skips `api-references/` folders; the same note, not an error.
3. **Currency.** No change: `apirefs.current` already measures the published copy through
   `walk_files` (`measure`), so a long file is counted and the tree is current on the next run.
4. **Git.** `sync` warns (`GIT_LONGPATHS_OFF`) when it publishes a long API path into a git
   repo whose `core.longpaths` is not `true`. It does not change git config itself; the
   user runs `git -C <repo> config core.longpaths true` once per repo.
5. **Tests:** an API tree with a 270-character file publishes and is current on the second
   run; online help with the same length is still refused; `validate` gives the note, not an error.
6. **Docs:** `architecture.md` §4.4 (the rule now has an API exception), `user-guide.md` sync section.
7. **Run:** `sync` Service Grid 3.4.3 and 3.4.4 after setting `core.longpaths` in the resources repo.

*Exit: both Service Grid versions read `synced`; online-help is still held to 260; tests and lint clean.*

**As built (2026-10-28/29).** Service Grid 3.4.3/3.4.4 synced (124 long API files each, longest 311). Follow-up the same week: git for Windows refused three Business Studio pages at exactly 260, because MAX_PATH counts the terminating null, so `PUBLISHED_PATH_LIMIT` is now **259**. The page was renamed `finding-a-case-object-by-case-id.md` in the 5.6.0, 5.6.1 and 5.7.0 rename maps.

### Phase 68: Redirect and Help Maps Name the Markdown File From the Repo Root — **Done 2026-10-30; DOCOPS-292**

**Why.** AEM team requirement: every path a published `301.yml` or `csh.yml` points to must be
the Markdown file's path from the root of the docs repo, anchor kept, so all redirect targets
are written one standard way. Today the published repos use three shapes (measured in
`en-us-ibi-focus-userdocs`, 2026-10-29):

| File | `to` / value today | Wanted |
|---|---|---|
| doc-class `301.yml` | `us/en/ibi-focus/online-help/9-3-0/ibi-focus.html#ibitm-focus` (served URL) | `/en-us/ibi-focus/online-help/9-3-0/ibi-focus.md#ibitm-focus` |
| per-version `301.yml` | `introduction-…/unfiled/changes-in-functionality.md#…` (version-relative) | `/en-us/ibi-focus/online-help/9-3-8/introduction-…/unfiled/changes-in-functionality.md#…` |
| per-version `csh.yml` | version-relative, as above | repo-rooted, as above |

**Decided 2026-10-29 (the user):** forward slashes with a leading `/`
(`/{locale}/{slug}/{doc-class}/{segment}/{path}.md#anchor`); all three files change. `from`
is unchanged (the live `docs.tibco.com` URL). This reverses Phase 29's `.html` choice for
`301.yml` only.

**Where the change lives: `sync`, not `convert`/`reframe`.** The working trees (`output/`,
`reframed/`) keep version-relative paths, so convert's and reframe's self-checks, orphan
handling and `csh validate` on them are untouched, and a re-convert does not depend on where
the tree will be published. `sync` rewrites the two files as it places a version — the one
point where locale, slug, doc-class and segment are all known.

**Steps:**

1. **One function** `sync/redirects.rooted(locale, slug, doc_class, segment, ref)` →
   `/en-us/…/{ref}`, **not** percent-encoded (it names a file, not a URL), no host:
   `publish_base_url` no longer applies to these two maps.
2. **Per-version files.** `_place` rewrites `301.yml` (`to` only) and `csh.yml` (every value)
   in the staging copy, keeping their header comments. `_identical` compares those two files
   by their rewritten content rather than size/mtime, so an unchanged version still reads
   `current`.
2a. **Maps-only refresh (decided 2026-10-29, the user).** When every other file in a version
   is identical and only `301.yml` / `csh.yml` differ, `sync` rewrites those two files in
   place instead of re-copying and swapping the whole folder. Reported as its own outcome
   (`maps refreshed`) so the run says how many versions took the short path. A version with
   any page change still gets the full copy and swap. Without this, the first sync after
   this phase re-copies every version that has a map (91 in ibi, 532 in TIBCO) for a
   change git sees as a few hundred small files.
3. **Doc-class `301.yml`.** `_write_origin_map` uses `rooted` instead of `published`.
   `owned_prefixes` claims the new shape plus the two old ones (`us/en/…`, and pre-Phase 29),
   so the first sync **replaces** the 17k+ existing rows rather than doubling them.
   `redirects.yml` (Reframe's internal moves) keeps the served shape; it was not asked for.
4. **Readers of the published repos accept the rooted form** (and still the old one, until
   every repo is re-synced): `validate` (`artifacts._check_redirects`, `disk_candidates`,
   `validation/csh.py`) and `verify` (`verify/redirects.py`, `verify/live.py`,
   `verify/driver.py`). A `/`-rooted reference resolves from the tree root.
5. **Tests:** both per-version files rooted after sync, header kept; second sync `current`;
   a version with only stale maps is refreshed in place (no swap), one with a page change is not;
   doc-class map replaced, not doubled, starting from an old-shape map; validate/verify pass
   on a rooted tree and on an old one.
6. **Docs:** `architecture.md` §5.4.2 (the published `csh.yml` path is repo-rooted; working
   copy unchanged), `design.md` §9.4, the `sync/redirects.py` docstring (Phase 29's `.html`
   argument), `user-guide.md` sync section.
7. **Run (user, as `!` commands):** `sync` both BUs. Versions with no page changes take the
   maps-only refresh (2a). Then `validate` + a `verify` sample, read-only. Push to
   `content-fix` (ibi) and `wip` (TIBCO) after `git fetch` and comparing with the remote.

*Exit: no published `301.yml` or `csh.yml` holds a version-relative path or a `us/en/…html`
URL; every `to` and CSH value resolves to a file from the repo root; second sync all `current`;
tests and lint clean.*

**As built (2026-10-29).** New `sync/rooted.py` (`folder_prefix`, `rooted`, `unroot`, and the
two file rewriters); `sync_one` compares and refreshes through `_compare`, with the new
`SyncOutcome.MAPS_REFRESHED`. The published per-version `301.yml` gets a header saying `to`
is from the repo root; `csh.yml` keeps its comments and order and gains one note line. 10 new
tests (sync, validate, verify).

**Follow-up, same day (the user):** the Reporting Server dry run told its 14 PDF-only versions
(9.1.0–9.2.7) to "run `docushift convert` first", though there is no HTML help to convert.
An unpacked version whose engine is not a convertible one now reads `NO_HTML_HELP` ("no
online help to publish… PDF-only"), shows *PDF-only* in `--dry-run`, and is one dim summary
line in the report instead of a warning per version. 9.2.8 (never unpacked; may have an
updated doc set) is left for now.

**Decided 2026-10-29 (the user):** Data Intelligence 1.1.0/1.2.0 have 104 topics each outside the
TOC (`unfiled/`), so no `301.yml` row; that is accepted, not a gap to fix.

**Follow-up 2 (the user, 2026-10-29): no help entry into `unfiled/`.** Focus 9.3.6–9.3.8's
`csh.yml` pointed only at `unfiled/` pages. `sync` now drops every CSH entry whose page is in an
`unfiled/` folder at any depth (`rooted.in_unfiled`), and publishes no `csh.yml` when none is
left (and removes a published one). `validate` no longer reads an unfiled page's own `csh`
frontmatter as a mismatch. Measured before: Focus 4 of 4 per version, Reporting Server 9.3.8
346 of 532, WebFOCUS Client 9.3.0/9.3.1 9 and 8, Reporting Server 9.3.3/9.3.4/9.3.6/9.3.7 2–8.
**TIBCO run (2026-10-29/30, `scratch/tibco-sync.log`).** 384 versions maps-only refresh, 94 synced, 276,827
redirects in 299 maps. 6 failed on images cut at 260 before the limit became 259 (EDI Protocol CE 1.5.0–1.6.1,
Transaction Insight 5.5.0/6.0.0, Platform CLI 1.2.0): re-converted with `--force`, re-merged, published; TI 6.0.0
also needed one pinned page renamed (`installing-operational-monitor.md`, the user's choice). The whole-tree
`validate` was stopped for low memory; run per product instead (`scratch/tibco-validate-repos.log`): 211 products,
no error the re-sync introduced. Pushed to `wip` in 24 repos after `git fetch`; 14 had no remote `wip` and got one
(the user's choice), the three empty repos got `main` then `wip`.

Open: `301.yml` drops only a top-level `unfiled/` (`naming.is_unfiled`), so rows into a doc
set's own `unfiled/` (Focus) are still written. ibi pushed to
`content-fix` (DI/ISM 9af82a3 for the two re-merged versions).

### Phase 69: ActiveMatrix BPM Help Fits — Short Guide Folders, Then Phase 63's Cut — **Done 2026-10-29; DOCOPS-297**

**Why.** ActiveMatrix BPM 4.2.0 and 4.3.0 are the last of DOCOPS-122's nine: their PDFs,
release notes and API references are published, their online help is not, because pages
publish past the limit (`open-issues.md`, ActiveMatrix BPM). Too many to pin by hand.

**Measured 2026-10-29** (`reframed/`, at `C:\github\tibco-docs-aem`, limit 259; scripts in
`C:\tmp\bpm-depth\`):

- **Over the limit:** 4.3.0 187 of 1,347 pages, longest 371; 4.2.0 115 of 1,286. The
  issue's 179 was at 260. By guide (4.3.0): main guide 128, installation 35, SOA 21, tutorials 3.
- **Phase 63's `packer.fit` has never run on them.** Both merged before it (17 and 22 Oct).
  A plain re-merge would not help either: `rename-map.csv` writes every page's computed
  path into `new_path` (1,347 and 1,286 rows, all filled, none edited since), and `override`
  runs after `fit`, so the old long names come back.
- **`fit` alone is too blunt here.** One cap per version, set by the deepest chain: cap 23,
  1,344 of 4.3.0's 1,347 pages renamed, names such as `ping-tibco.md`, `creating-process.md`.
  The top folders cost the most: `tibco-activematrix-bpm-2` (24 characters; `-2` because
  the guide's title repeats the product landing page's), `tibco-activematrix-bpm-installation`
  (35), `…-soa-development` (38), `…-tutorials` (32).
- **Short guide folders first, then `fit`:** with `bpm`, `installation`, `soa-development`,
  `tutorials`, over the limit drops to 85 (4.3.0) and 52 (4.2.0); `fit` then cuts at 29,
  renames 311 and 251 pages, every page fits, longest 259. Names stay readable:
  `…/running-enterprise/running-enterprise-2/ping-tibco-activematrix.md`.
- **Reframe still measures against 260.** `driver.MAX_PUBLISHED_PATH = 260`, while sync's
  `PUBLISHED_PATH_LIMIT` became 259 on 2026-10-29. `fit` would leave BPM's longest page at
  260, and `sync` would refuse it.
- **Why not run `fit` after the pins.** Tried as an alternative: 11 published ibi versions
  (WebFOCUS Container Edition, Open Data Hub, App Studio 9.3.8) have a page at exactly 260 by
  the configured 24-character root, though `ibi-docs-aem` is 22 and they publish at 258. Cutting
  after the pins would re-cut those and move live ibi addresses.

Approved 2026-10-29 as proposed, names included.

#### Decisions

| decision | choice | why |
|---|---|---|
| **Guide folder names** | New per-product `reframe.yaml` key `guide_names`, computed top-level name → wanted name. Applied to the guide's page and its folder after `relocate`, before `fit`. A wanted name that clashes with another top-level name, or fails `renames.refusal`, is refused with a warning; a key matching no guide in a version is a note | A policy line a person reviews, as the file asks. Product-scoped, so no other version moves. Before `fit`, so the cut works on the short names |
| **The four names** | `tibco-activematrix-bpm-2` → `bpm`, `tibco-activematrix-bpm-installation` → `installation`, `tibco-activematrix-bpm-soa-development` → `soa-development`, `tibco-activematrix-bpm-tutorials` → `tutorials`. Same for both versions (4.2.0 has no installation guide; note only) | Measured above. Also removes the `-2` address the open issue calls poor. **Your call: change any name** |
| **The old pins** | `reframe --product tibco-activematrix-bpm --renormalize` | Neither version's online help was ever published, so no live address moves. Every other product keeps its pins |
| **Limit in reframe** | `driver` uses `PUBLISHED_PATH_LIMIT` (259), not its own 260 | One number for both stages. Merged versions keep their pins, so the 11 ibi pages at 260 do not move |
| **Not changed** | `fit`'s algorithm, the order `fit` → `override`, the ibi root length (22 vs. the configured 24) | Each would touch published versions. The root length is a separate fix if wanted |

#### Steps

1. `reframe/policy.py`: read `guide_names` (product level only); register the warning and the
   note in `reporting/findings.py` and §7.5. `guide_names` joins the version's shaping digest,
   so only BPM re-merges.
2. `reframe/driver.py`: apply the names after `relocate`, before `_fit`; replace
   `MAX_PUBLISHED_PATH` with `PUBLISHED_PATH_LIMIT`.
3. `config/reframe.yaml`: the BPM block with the four names.
4. Tests: a renamed guide moves its page and every child, links and `toc.yml` follow; a
   clashing or refused name keeps the computed one and warns; `fit` budget gives ≤ 259;
   a product without `guide_names` merges byte-identically.
5. Docs: `user-guide.md` (`reframe.yaml` keys), `design.md` (reframe naming), `open-issues.md`
   (BPM entry: counts at 259, closed when published).
6. Run (the user, as `!` commands): `reframe --product tibco-activematrix-bpm --renormalize`;
   `sync --product tibco-activematrix-bpm`; `validate`. Then I check read-only: both
   versions' online help `synced`, longest path ≤ 259, the two `REFRAME_PATH_SHORTENED`
   counts as measured. Push `en-us-tib-bpm-userdocs` to `wip` after `git fetch` and a
   comparison with the remote.

*Exit: ActiveMatrix BPM 4.2.0 and 4.3.0 online help published; no other version re-merged;
tests and lint clean; DOCOPS-122 can close (9 of 9).*

**As built (2026-10-29).** `packer.rename_guides`, called by `driver._rename_guides` between
`relocate` and `_fit`; `ReframePolicy.guide_names` (sorted pairs, left out of the digest when
empty, so no other version re-merges); `driver.MAX_PUBLISHED_PATH` removed in favour of
`PUBLISHED_PATH_LIMIT`. Register 137 codes. 10 new tests. Re-measured with the built code on
both page lists: every page fits, longest 259, cut at 29 (311 and 251 pages); 4.2.0 reports the
installation name as unmatched. `design.md` has no reframe naming section, so the rule is in
`user-guide.md` only, as for `rename-map.csv`. Two catalog guard tests fail on catalog edits
older than this phase (scope 130 vs 129, retired 70 vs 115), not on this change.

**Run (2026-10-29, logs `scratch/bpm-phase69-*.log`).** Reframe: 2 re-merged, findings as
measured (311 and 251 shortened at 29; the 4.2.0 installation note; six warnings all present
before). Sync: both versions' help published (5,269 and 4,687 files), 0 failed. Validate: 0
errors, 86 warnings (anchors 82, redirects shadowed 4). Published tree: 0 files past 259,
longest 259. No `csh.yml` (the package has no CSH map) and no `301.yml` (no origin sitemap).
Pushed to `wip`, `en-us-tib-bpm-userdocs` 98790f5.

**Seen while measuring, not in scope:** other reframed trees with a page over 259 by this
estimate (Statistica and Data Science Workbench 14.x, Service Grid Container Edition 1.0.x,
BusinessEvents EE 6.3.0/6.3.1, MDM 10.0.0, Transaction Insight 6.0.0). Not yet checked against
the catalog (published, retired or held); the estimate uses `{family}-userdocs` for the repo
name.

---

### Phase 97: Translated ibi Help in the English Layout, Version by Version — **Approved 2026-12-01 (user: "fix the translated guide converter problems"; "the translated structure matches the English version … one version at a time, starting with the latest"); DOCOPS-414 (249, 370)**

**Why.** Two things, done in one rebuild so no page is touched twice:

- **Layout.** English ibi help was given TOC-shaped folders and title-named pages in Phase 63; the
  translated help (`loc-ibi-webfocus-userdocs`, `loc-ibi-wf-reporting-server-userdocs`) was left in
  the Flare layout ("until `reframe` gains `--locale`"). A French page and its English page have
  unrelated addresses, the menus differ, and English triage does not carry over.
- **Converter problems found by the 28–30 Nov checks:**
  1. *Note text lost.* The translation tool writes note text, or words of it, inside the note-label
     span (`<span class="autonumber"><span class="noteHead">Remarquer: </span>TEXT</span>`,
     `<span class="autonumber">minorGrid</span>`); `flare.py` `inline_override` drops every
     `autonumber` span. 420 notes on 274 pages, 9.3.5–9.3.7 (`scratch/locale_note_label_text.py`).
  2. *Accented and Japanese section links miss.* `anchors.py` `slugify_heading` folds NFKD and drops
     the marks (`ストアードプロシージャー` → `ストアートフロシーシャー`, `Créer` → `creer`); staging keeps
     them (served ids `…バーチャライゼーション`, `création-d'en-têtes…`).
  3. *Topics converted before DOCOPS-349* (`4202b6d`, 12 Nov): the translations were converted
     22 Oct, so `dev-reporting-apps/INDEX.htm` (SET INDEX) and its kind are missing. Current code keeps them.

**Measured 1 Dec.** English's `reframed/…/rename-map.csv` maps each source page (`en-us/<flare path>.md`)
to its English place. The translated pages carry the same Flare paths, so the English map places them:

| WebFOCUS Client | translated pages | placed by the English map | not placed |
|---|---|---|---|
| 9.3.8 fr/de/es (ja) | 3,311 (3,420) | 2,809 | 502 (611): 252 (361) `unfiled/`, 231 `using-functions/`+`functions/` |
| 9.3.7 | 2,743 (2,846) | 2,703 | 40 (143), nearly all `unfiled/` |
| 9.3.5 | 2,801 (2,789) | 2,671 (2,669) | 130 (120), mostly `unfiled/` |

**Plan.**
1. **Converter fixes**, each with a unit test from a real source snippet: `inline_override` drops only
   the label children (`noteHead*`, `sectionhead`) of an `autonumber` span and keeps the rest;
   `slugify_heading` keeps diacritics and voicing marks (NFC, no ASCII fold). Measure first how many
   English anchors would change in a future English conversion; English is not rebuilt here.
2. **`reframe --locale`, layout borrowed from English.** For a translated version: convert the source
   with the fixed converter, then place each page at its English `new_path` (same folders, same file
   names, so the address differs from English only by language), build `toc.yml` from the English
   menu with the translated page titles, rewrite links and pictures to the new paths, and write
   `301.yml` (old-site URLs → new pages). Pages English does not have: kept under their nearest
   placed parent from the translated menu; `unfiled/` stays unfiled, as in English.
3. **Compare before publishing** (no sync over repo fixes): every page of the new tree against the repo
   page it replaces (text, pictures, links). The fixes listed in the repo log (Phase 71 label, R002,
   R005, menu title, 301 shape) must come out the same; any other difference is listed and decided
   before the push. `docushift validate` clean. The conversion and reframe are workspace runs: given
   to the user as `!` commands, checked read-only after.
4. **One version at a time, newest first** (user, 1 Dec), to keep AEM's load low. Unit = one version
   in one language; order: Client 9.3.8 fr (pilot), de, es, ja; Reporting Server 9.3.8 ja; App Studio
   9.3.8 ja; then 9.3.7, 9.3.6, 9.3.5, 9.3.0. Per unit: commit on `content-fix` (new folders in, old
   Flare folders out), PR to `wip` by standard merge (ibi: `GH_TOKEN` for Mayur-Agrawal_citrix);
   the next unit opens only once staging shows the previous one. AEM does not unpublish deleted folders:
   each PR's old folders go to Digital Platform as an unpublish list.
5. **Check each unit on staging** (English-style batch line with `--locale`), triage, and delete the
   translated triage entries of 30 Nov that no longer apply.

**Effort.** Steps 1–3: two to three days (`reframe --locale` is new; the pilot proves it).
Step 4: about 27 units (Client 9.3.0 ja, 9.3.5–9.3.8 × 4 languages; Reporting Server and App Studio
ja); at one unit per staging rebuild, roughly one to two units a day, so the translated rollout runs
past go-live on 14 Dec. Jira: one sub-task under DOCOPS-249 for the phase; dated notes per unit.

**Decided (user, 1 Dec).** Approved. One rollout unit is one language of one version. The
translated help goes live on 14 Dec **as it is** (option A, user, 1 Dec); each unit then switches to
the English layout one by one, newest first.

---

### Phase 96: Dropped Text and Pictures in the Held Repos — Patch the Pages, Then the Converter — **Approved 2026-11-26 (user: patch pages, then converter); DOCOPS-370 (373, 336)**

**Why.** Eight repos are held off the production list for text or pictures our converter dropped
(user, 26 Nov: content gaps are major). Of the 77 findings triaged to DOCOPS-370/373/336, checked
against `wip` on 26 Nov (`reports/dropped-text-findings-2026-11-26.csv`):

- **28 pages in 8 repos still miss text or a picture in `wip`**: BusinessWorks 7, BPM 7, Flogo 5,
  BW plug-ins 3, Platform 3, Fulfillment, General, Foresight 1 each.
- 9 Foresight pictures are already fixed in `wip` (finding older than the fix).
- 28 are staging or menu findings (General's doubled headings, Transaction Insight 5.5.0's sections
  inside a step): staging check first; fix only what is still wrong.

The shapes, from the triage reasons: a list, table, code block or procedure title placed directly
inside a list, outside any item (BW installation requirements, Flogo Oracle SQL, Activation
Service, Control Plane procedure titles, Offer and Price Engine docker); a picture in unusual
inline markup (menu cascade icon, `<p>` inside `<ul>`, icon inside `<code>`); DITA table
descriptions (BPM); and one link whose letter case differs from the file (EDISIM).

**Plan.**
1. **Patch the 28 pages on `content-fix`** (go-live first). For each page: take the missing text or
   picture from the original package, put it back in the right place in the Markdown, and change
   nothing else on the page (no rebuild or sync of the version). One commit per repo, listing the pages.
   `docushift validate` clean before the commit.
2. **Re-check the 28 pages** locally (the same sentence/picture test as above) and, after the PR to
   `wip` (one per repo, standard merge) is built, on staging with the browser.
3. **Staging-side findings** (General, Transaction Insight 5.5.0): open each page; fix on our side only
   what is ours (as EDISIM), log the rest per repo in the UAT sheet.
4. **Converter, after the patches**: one fix per shape above, each with a unit test from the real
   source snippet, so new and delta conversions do not drop them again. Not re-run on published
   versions (the patches cover them).
5. Re-run `scratch/production_readiness.py`; repos with no content finding left move to the ready list.

**Effort.** Steps 1–3: about a day (28 pages, 8 repos, 8 PRs, 8 version groups rebuilt). Step 4:
1–2 days, after go-live if needed. Jira: dated notes on DOCOPS-370/373/336 per step.

---

### Phase 95: Faster Staging Checks — English First, Refetch Only What Changed — **Approved 2026-11-26 (user: "implement your suggested options"; English only for now, translations later); DOCOPS-249**

**Why.** One WebFOCUS Client version took 6–12 h: with no `--locale` it is five checks (en-us and four
translations, ~2,800 pages and ~5,000 pictures each), every page and picture fetched again
(`--refresh`) at 1 request a second, then compared one page at a time.

1. **English only for now.** The batch writers (`scratch/overnight_batch.py`, `scratch/weekend_batches.py`)
   write `--locale en-us verify ...`; `--all-locales` writes the old line. The running ibi batch's
   remaining lines get the same prefix. Translations are checked later.
2. **`--refresh-rebuilt`.** Per version, the staging landing page is fetched fresh and its "Last
   published" day read. Staging rebuilt it on or after the day our cache last fetched it: the
   version is fetched again (as `--refresh`). Otherwise every page comes from `cache/verify/` with no
   request. No date, or nothing cached: fetched again. "Last published" is per page, so a fix to one
   page can leave the landing page's day alone: a commit to the version folder (checked-out branch or
   `origin/wip`) since the cache, less 2 days for a slow staging build, also means fetch again.
   Not covered: a Digital Platform fix that republishes pages other than the landing page with no
   commit of ours; re-check those with `--refresh`. The batch writers use it instead of `--refresh`.
3. **`--changed-only`** (with 2, for re-checks after our own merges): in a rebuilt version, only the pages
   and pictures whose files changed in git since the version's last check (`verify_result.commit_id`)
   are fetched again; the menu is always fetched. Not for a version Digital Platform rebuilt for a fix of
   theirs: their change touches pages ours did not. Opt-in, never written by the batch writers.
4. **Local comparison.** `text.present` built the whole page's text anew for every sentence; it is built
   once per page now. More processes were left out: one run already holds 4–8 GB and memory is short
   overnight.

Tests: `tests/unit/test_verify_*` for the fetch decision, the changed-page set and `present`.

---

### Phase 91: `sync` Never Undoes a Fix Made in the Repo After the Workspace Was Built — **Planned 2026-11-21; awaiting approval; DOCOPS-96**

**Problem (user, 20 Nov: "make sure any of the old planned fixes do not break any fixes done after those fixes were planned").** Since early November most fixes went straight into the published repos on `content-fix`: R001 note labels, R002 escapes, R004 and Phase 83 letter case, doubled headings by patch (Phase 76 step 6), menu titles (`docs_list_title`), Phase 80 folder renames, and Phase 89's 301 rows. `sync` copies the workspace tree over the version folder, so re-publishing any version whose repo was patched after its workspace tree was built silently reverts those patches. The rule so far is a habit ("never re-sync a published version to fix one thing"), not a check. On 21 Nov, 61 versions have a workspace tree newer than the repo, and several were patched in the repo after that tree was built:
- WebFOCUS Client 9.3.0–9.3.8: tree 13 Nov; repo patched 17, 18 and 20 Nov.
- FOCUS 9.3.x: tree 13 Nov; repo patched after.
- Data Intelligence and iWay Service Manager: tree 19 Nov; repo patched and merged by PR #3 on 20 Nov.
- 16 TIBCO versions: trees 15 Nov.

A `sync` of any of them today would undo letter case, escapes, titles or headings.

**Plan.**
1. **Find the repo's later fixes, per version.** Before writing a version, `sync` asks git which commits touched that version folder after the workspace tree was built (`_built_at`). It is one `git log --since=<built> --name-only -- <folder>` per version, on the repo's current branch. Any file such a commit changed, and that the copy would change again, is a **repo fix**.
2. **Refuse, by default.** A version with repo fixes is not written: outcome `REFUSED_REPO_FIXES`, finding `SYNC_WOULD_UNDO_REPO_FIX` (error). The finding names the commits (hash and subject) and how many files each would lose. Versions without repo fixes sync as today. `--dry-run` lists the same.
3. **Override only with the evidence.** `--over-repo-fixes` writes anyway. It prints each overwritten commit's subject first and records the list in the run's findings, so a re-publish that undoes a fix is a decision someone saw.
4. **Maps keep added rows.** `301.yml` and `csh.yml` are merged, not replaced. A repo row the workspace map lacks is kept and counted (`SYNC_MAP_ROW_KEPT`, note), and only rows for the same old URL take the workspace's target. This protects Phase 89's 460 rows, and any row added by hand.
5. **Afterwards, prove nothing was undone.** `repair census` (R001, R002 exact, R004), `validate` and the 301 row counts are run on every version a sync touched. The R002 census gets an `--exact` switch, because without it every version never recorded as fixed reads `needed` from code-sample matches. That is how R002 showed 305 versions `needed` on 21 Nov.
6. **Tests.**
   - A repo commit after the build on a page: refused, finding names the commit.
   - The same with `--over-repo-fixes`: written, overwritten commit listed.
   - A commit before the build: synced.
   - A 301 row present only in the repo: kept.
   - A version outside git: unchanged behaviour.

**Not in scope.** Carrying repo fixes back into the workspace. Each later fix is either already in the converter (R002, titles, case, `&amp;`) and appears on the next conversion, or stays a repo patch. Applying the older pending fixes is listed in `reports/fix-order-audit-2026-11-21.md`, each with how it is applied safely.

**Time.** About half a day.

### Phase 94: Pages Whose Headings Skip a Level Are Served Empty — **Approved 2026-11-23 (user); R008; DOCOPS-344**

**Problem.** AEM serves a page with its title only when its Markdown headings skip a level: H1 straight to H3 or deeper, or a jump of two or more levels further down (Digital Platform's note on UAT ibi row 11, for Data Intelligence; EDISIM 6.21.0 Installation, H2 -> H6). Measured 23 Nov: 49 of 52 measurable skip pages are empty on staging (about 700 characters, the page frame); the 3 others restart at a second H1.

**Scope (wip, 23 Nov).** 174 pages flagged by `scratch/heading_skips.py`; 162 skip in prose (12 only had `#` lines in code or HTML). 38 versions in 8 repos: Foresight, Streaming, Fulfillment, FOCUS, General, Flogo, Reporting Server, BW plug-ins. 680 heading markers change level.

**Fix: repair R008.**
1. Headings in prose only (`escapes.split_markdown`, as R002/R005/R007): code, raw HTML and front matter untouched.
2. Renumber with the converter's own rule (`transforms.headings.compact`: a stack, each heading at most one below its parent; the page's shallowest level kept).
3. A heading that repeats the H1's words directly under it (no text between) is removed: 58 pages ("# X" then "#### X", an old procedure heading), else renumbering would show the title twice. None of the 58 removed anchors is linked from a menu, redirect or page (checked).
4. Anchors come from heading words, so menus, redirects and links are unchanged. Repo and workspace alike (`repair apply`); validate; one commit per repo; PRs; each fixed page measured on staging after its build.

**Risk.** 38 rebuilds and their re-checks (Foresight and General drop to "pending re-check" meanwhile). The skips came from page merging; a full re-sync could bring them back (not done after go-live; root cause to fix in reframe later).

### Phase 93: API Reference Links Point at the Repository, Not the Site — **Requested 2026-11-21 (user: fix in every repo with API references, before the merges); R007; DOCOPS-388**

**Problem.** Guides link to their API references as `en-us-tib-<family>-userdocs-resources/en-us/<product>/api-references/<version>/...`: the path in the resources repository, left host-less on purpose (§6e) until the site's address form was known. On the site that is a broken relative link. Digital Platform's sample (21 Nov) gives the form: `/us/en/<product>/resources/api-references/<version>/...` (staging serves `/us/en/tibco-streaming/resources/api-references/11-1-3/java/index.html`).

**Scope (content-fix, 21 Nov).** 9 TIBCO repos, about 3,270 links in Markdown only: ActiveSpaces 24, BPM 2,552, BusinessConnect 4, BusinessEvents 18, EMS 306, FTL 42, General 16, Messaging 2, Streaming 305. No ibi repo.

**Steps.**
1. `apirefs.published_url` writes the served form (`/us/en/<product>/resources/api-references/...`), so a new conversion links correctly.
2. Validate resolves a `/us/en/<product>/resources/...` link to the `-resources` repo's `en-us/<product>/...`, case-exactly, so a link to a page that is not there is still an error.
3. Repair R007 rewrites the existing links (outside code) in repo and workspace; `repair census` / `apply`; validate before and after.
4. Committed on `content-fix` per repo, before that repo's weekend merge (one build per version).

**Later (DOCOPS-387).** Old API-reference addresses on docs.tibco.com → new, as a list for Digital Platform.

### Phase 92: Oversized Merges to `wip` in FOCUS-Sized Steps — **Approved 2026-11-21 (user: a PR per step, the 4 oversized repos); DOCOPS-313**

**Problem.** Digital Platform's staging queue takes one change set per push of up to about 15 MB (FOCUS's merge, 13.6 MB of page text, was the measure; 21 Nov). Four repos wait with far more: Streaming 75.8 MB of text, WebFOCUS 66.7, BW plug-ins 49.4, Platform 35.6. Two single commits cannot be split by commit: Streaming's R001 (57.8 MB) and WebFOCUS's letter-case renames (18,438 files).

**Fix.** `scratch/stepwise_merge.py <repo>`:
1. **Target:** the tree `git merge-tree --write-tree origin/wip origin/content-fix` gives, so Digital Platform's own `wip` commits are kept (Streaming has two).
2. **Units:** every path that differs between `origin/wip` and the target, grouped by product and version (`en-us/<product>/<doc class>/<version>/…`). A product moved to its publish name (`config/publish-names.yaml`) counts as one product, so its old and new folders move in the same step. Product-level files go with that product's last step.
3. **Steps:** units packed in order up to `--max-mb` (default 12) of page text (`.md`, `.yml`). A unit larger than the limit is a step of its own.
4. **Each step** is built with git's index alone (no checkout, so letter case and deletions are exact): read `origin/wip`, set each path to the target's blob or remove it, commit on `origin/wip`, push branch `stepwise/<repo>-<n>`, PR to `wip`, standard merge commit. The next step starts from the new `origin/wip`.
5. **Last:** the ordinary PR `content-fix` → `wip`, which joins `content-fix`'s history. GitHub will still list files (it compares with the old common base), so the proof that nothing was missed is that the merge changes nothing: the tree of `git merge-tree --write-tree origin/wip origin/content-fix` equals `wip`'s tree before it is merged.

Dry run first (`--plan`): the steps, their versions, text size and builds. Steps are merged one at a time, each after staging shows the previous one.

### Phase 90: MadCap Tags Left in Pages Make AEM Serve an Empty Article — **Approved 2026-11-21 (test on Reward first); R005 built; Reward 22.3.0 on `wip` (PR #1, 01:28); applied on `content-fix` in all 14 repos 21 Nov (302 pages more, EMS xrefs as in-page links; validate unchanged); `wip` waits for the user; DOCOPS-344**

**Problem.** 314 published pages (71 versions, 14 repos) still carry Flare's own tags inside the parts of a page kept as raw HTML: 1,798 `<madcap:conditionaltext>…</madcap:conditionaltext>` wrappers around a word or phrase, and 25 `<madcap:xref href="…">text</madcap:xref>` cross-references. AEM serves such a page with its title and an empty article. Found 20–21 Nov from the re-check of 7 TIBCO repos: the MadCap pages are exactly the empty pages logged under DOCOPS-344 (EMS "FTL Server Cluster" in 10.4.3–10.5.1, 4 of 4; BusinessEvents "Domain Object Override Settings" 6.3.2/6.4.0, 2 of 2; Reward 22.3.0, 7 of 7 including the Analytics User Guide the user found), and an unrelated control page (iProcess Engine 11.10.0 "Lists") is empty too. Scribe "Tools" has no MadCap tag and stays an AEM item. List: `cache/madcap-pages-2026-11-21.txt`, per version `cache/madcap-versions-2026-11-21.txt`.

| Repo | Versions | Pages |
|---|---|---|
| iProcess | 5 | 121 |
| Flogo | 8 | 63 |
| MFT | 8 | 35 |
| BW plug-ins | 9 | 21 |
| BusinessWorks | 5 | 19 |
| General (Reward) | 2 | 16 |
| ibi WebFOCUS | 9 | 14 |
| ibi Reporting Server | 8 | 8 |
| EMS, Platform | 4 each | 4 each |
| Foresight, Messaging | 3 each | 3 each |
| BusinessEvents | 2 | 2 |
| Hawk | 1 | 1 |

**Fix.**
1. Repair **R005** (`repairs/r005_madcap_tags.py`, DOCOPS-344): `conditionaltext` is unwrapped (its words stay, `i10.0-<madcap:conditionaltext>u</madcap:conditionaltext>` → `i10.0-u`); `xref` keeps its link text as plain text (its `href` names an old `.htm` file or a Word bookmark, neither of which exists on AEM). Nothing else on the page changes; code blocks are left alone; a second run is a no-op. Tests on the cases above.
2. The converter applies the same rule, so a new conversion leaves no MadCap tag (validate: `MADCAP_TAG_LEFT`).
3. Applied on `content-fix`, one commit for the fix across all repos (no per-product split); `validate` per repo. For repos with a merge still pending (BW plug-ins, WebFOCUS, Platform, BusinessConnect), it rides in that PR at no extra build.
4. To `wip` by PR on the user's go-ahead: about 71 builds, of which 22 (BW plug-ins, WebFOCUS, Platform) are in versions already scheduled. Then a staging look at the pages above and a re-check of the affected versions; DOCOPS-344 note, and its MadCap rows leave `reports/verify/aem-content-missing.csv`.

### Phase 89: Two ibi Gaps Before Cutover: Four 9.3.8 Redirect Maps, and "&amp;" Shown as "&" — **Approved 2026-11-20; in progress; DOCOPS-322, DOCOPS-360**

**Problem 1: old release-notes addresses would 404 (A5 in `reports/verify/triage-ibi2b-2026-11-19.md`).** Four `9-3-8/301.yml` files were written on 5 Nov (`d71782d0`), before the docsite page lists were cached, so they lack page rows:

| Version | Rows missing |
|---|---|
| App Studio 9.3.8 | 323: every page; only the 4 document rows exist |
| WebFOCUS Client 9.3.8 | 66: the release notes (`relnotes/en-us/Release-Notes-93x/…`, `_templates/…`) |
| Reporting Server 9.3.8 | 66: the same release notes |
| DSML Services 9.3.8 | 5: every page |

The old site goes off 30 Nov.

**As found (20 Nov): the cause was not timing.** Rebuilding today, with the lists cached, still wrote no page rows. Each 9.3.8 package holds two help systems: the main help (`<wrapper>/html/` → `doc/html/`) and the release notes (`<wrapper>/en-us/` → `relnotes/en-us/`). `origins.derive` accepts one mapping, so App Studio (257 vs 66 topics) and DSML Services (5 of 6; a stray draft page is not on the old site) got none, and Client and Reporting Server lost the release notes. The fix is Phase 82's per-version rules in `config/origin-urls.yaml`, two prefixed rules per version (one template for DSML). Rows were built with `scratch/phase89_origins.py`: the same `origins.build` reframe calls, fed from the version's `redirects.yml`, `state.db` read-only and the cached sitemap, so reframe was not re-run. `scratch/phase89_merge_301.py` added only missing rows: App Studio 323, Client 66, Reporting Server 66, DSML Services 5. No existing row changed. One Client row was left out because its target (`set-parameter-syntax/index.md`, DOCOPS-349) is not in the repo. `validate`: 0 errors. On `content-fix`: webfocus `0163d34c`, reporting server `8e19979b`.

**Problem 2: a literal entity name is shown as its character (A4, DOCOPS-360).** When the source text itself reads `&amp;` (the HTML is `&amp;amp;`), pages converted before 12 Nov wrote `&amp;` into the Markdown, and AEM renders it as `&`. XMLDECOD reads "For &, the result is &.", and the table row `| ampersand | & | &amp; |` shows `&` twice. The converter has escaped this since `fix/angle-brackets` (12 Nov: `markdown._ENTITY_AMP`), so only published pages are wrong. Found so far: XMLDECOD/XMLENCOD in Client 9.3.0–9.3.1 and Reporting Server 9.3.1–9.3.6 and 9.3.8 (20), 4 iWay Service Manager 9.3.0 pages, and FOCUS (batch 1). Neither problem is fixed on `content-fix`.

**Plan.** Both follow the rule that nothing is re-synced over a published version to fix one thing (user, 19 Nov). Each fix writes only the lines it means to change, and is checked by a diff against the repo.
1. **Redirect maps.**
   - Sync the four versions into a scratch worktree of each repo's `content-fix` (`C:/tmp/r89/<repo>`).
   - Copy only `9-3-8/301.yml` back into the real repo.
   - Check by diff: rows are only added (expected 323 / 66 / 66 / 5), none removed. Every new target exists on `content-fix`. `verify --refresh` for the four versions reads `REDIRECT_UNMAPPED` 0.
2. **Entity names: count first.** `scratch/census_entity_text.py` (read-only):
   - For every published Flare/DITA page in the ibi and TIBCO repos, find source text that literally shows an entity name (visible text matching `&name;` or `&#n;` after parsing).
   - Then find the same run in the page's Markdown outside code blocks and inline code.
   - Output: a CSV of version, page, line and run, plus counts per version.
   - The FOCUS and iWay cases above set the expected range. If the count is far wider (over ~500 pages), stop and report before step 3.
3. **Entity names: repair R006.**
   - On each counted line, write the run's `&` as `&amp;` (`&amp;` → `&amp;amp;`), as the converter does now.
   - Lines inside HTML blocks (tables the converter wrote as HTML) are already correct and left alone. So is code.
   - Registered like R002/R004 (`repair census`, `repair apply`, a ledger in `reports/repairs/`).
   - Applied on `content-fix` per repo, one commit each. Spotfire repos only if the census finds pages there.
4. **Check.** `validate` on each touched version. A diff showing only `&` → `&amp;` changes. After the repos reach `wip` and staging rebuilds, `verify` re-reads the pages: XMLDECOD shows "For &amp;, the result is &."
5. **Tests:** R006 on a page with the run in prose, in a GFM table, in inline code and in a code block (only the first two change), and on a page converted after 12 Nov (no change).

**Step 2 as found (21 Nov).** **1,312 places in 291 source pages, 71 published versions**: under the bar. The runs are of many kinds: `&gt;` 185, `&omega;` 150, `&lt;` 142, `&amp;` 132, `&quot;` 125, `&le;` 114, Greek letters, `&#160;`. The largest versions are BPM 4.2.0/4.3.0, Statistica and Workbench 14.x, and Reporting Server 9.3.x. CSV: `C:/tmp/r89/entity-census.csv`.

**Step 3 changed (awaiting approval): R006 works from the census, not from the Markdown alone.** A text-only rule cannot tell a literal `&lt;` from the `&lt;` that R002 and the converter write for `<`, so it would damage correct text. Instead, for each census row:
- **Find the page.** Map the source page to its published Markdown: the `state.db` output map, then the version's `redirects.yml` for merged pages, then the publish name.
- **Find the sentence.** Look for the row's text with the run written unescaped, in prose (not code, not raw HTML).
- **Escape only that run** (`&` → `&amp;`), and only when the sentence is found exactly as often as the source has it. Anything else is reported, not changed.

The repo and `reframed/` get the same edit, as `repair apply` does. There is a ledger per version in `reports/repairs/`. Two Spotfire versions are among the 71; they go last, per the priorities.

**Not in scope.** Publishing to `wip`: it goes with each repo's next PR, under the ibi freeze rule. The other A-items in the triage (blank pages, menu rows) belong to Digital Platform.

**Time.** About half a day: redirect maps 1 h, census 1 h, R006 with tests 2 h, apply and check 1 h.

**Jira.** Notes on DOCOPS-322 (maps) and DOCOPS-360 (R006); no new issue.

### Phase 88: Old Addresses and Help Buttons Tried on Staging, by Scenario — **Approved 2026-11-20; in progress; DOCOPS-322, DOCOPS-273**

**Problem.** The redirects work on staging (user, 20 Nov: BusinessWorks 5.16.1 opened from `stg-docs.tibco.com/pub/...` lands on the new page). Our checks have never requested an old address on staging. `verify` (Phase 60) checks that each version has a `301.yml`, that its rows point at real pages, and that those pages are served, but it never asks staging to *follow* a row. The UAT sheet's `tibco-url-redirect` tab has 25 hand-picked samples: 7 pass, 1 fails (`/dyno/` assets), 17 untested or "version not on staging". Help buttons (context-sensitive help, CSH) have not been tried on staging at all; Phases 61–62 (DOCOPS-272/273) were planned in October and wait on how the site serves them.

**Rules to test against (user, 20 Nov).**
- A version the new site does not have (removed, never existed, or not published yet) lands on the **product page**.
- Every result records **which mechanism redirected it** (see step 4).

**Plan.**
1. **Sample list** (`reports/redirects/samples-<date>.csv`), each row with a scenario, the old address and the expected new one:
   - **The sheet's 25 rows**, as they are.
   - **Per version on staging** (the versions `verify` found served): its landing page (`Default.htm` / `index.html`), 3 topic rows and 1 asset row (PDF or `.txt`) drawn at random from its `301.yml`, with a recorded seed. About 545 versions, about 2,700 addresses.
   - **Scenario samples, 3–5 each**, drawn from our own records:

     | # | Scenario | Expected |
     |---|---|---|
     | S1 | Version landing page | the version's home page |
     | S2 | Topic page, plain path (`doc/html/x/y.htm`) | the `301.yml` row |
     | S3 | Topic in a `#` link (`Default.htm#x/y.htm?TocPath=…`) | the `301.yml` row for `x/y.htm` (browser step) |
     | S4 | Each help format: Flare, WebWorks (BW 5.15), DITA, DocBook, Streaming's HTML | the `301.yml` row |
     | S5 | PDF and `.txt`, with and without `?id=` | the DAM path |
     | S6 | Old path prefixes `/pub/`, `/emp/`, `/dyno/` | same as `/pub/` (`/dyno/` fails today) |
     | S7 | Products whose folder was shortened to 50 characters (Phase 80) | the new folder |
     | S8 | Product slug with `_` on the old site and `-` on the new | the `301.yml` row |
     | S9 | A page with no `301.yml` row, in a served version | the version's home page |
     | S10 | API reference (`doc/api/...`) | the site-wide rule |
     | S11 | Old product pages (`/products/<x>`) | the new product page (user, 20 Nov) |
     | S12 | ibi on `stg-docs.ibi.com`, Spotfire, Japanese (`ja-JP`) | the `301.yml` row on that site |
     | S13 | Version not on the new site: Karan's 80 removals, retired versions, versions not published yet | the product page |
     | S14 | Address variants: upper case, trailing `/`, extra `?` parameters, `%20` vs space | as the plain address |
     | S15 | Go URLs (`/go/<short>/<version>/doc/html`, `/go/<short>/latest/...`), the form products build their Help links on; from `reports/redirects/go-urls-2026-10-26.csv` (2,634 Go URLs; 899 rows have several targets, DOCOPS-279). Digital Platform has the Go redirects on the new site; where a Go URL has a `/pub/` and an `/emp/` target, `/pub/` is the one (user, 20 Nov) | where its `/pub/` target now lands; `latest` lands on the newest version |
   - **Negative cases, 2–3 each.** These check that a bad address fails safely:

     | # | Case | Expected |
     |---|---|---|
     | N1 | Product that never existed (`/pub/no-such-product/1.0.0/...`) | the site's "not found" page, status 404 |
     | N2 | Real product, version that never existed (`9.9.9`) | the product page |
     | N3 | Real version, page that never existed | the version's home page |
     | N4 | A real page under the wrong version's folder (a 6.x page under 5.x) | the version's home page, never another version's page |
     | N5 | Old ibi address on the TIBCO site, and the reverse | the right site's page, or "not found"; never another product's page |
     | N6 | Addresses trying to leave the site: `?url=https://example.com`, `//example.com/`, `%2F%2Fexample.com` | stays on the docs site (no open redirect) |
     | N7 | `../` and `%2e%2e` in the path, double `//`, a very long address, odd characters | "not found" with 404; never a server error (5xx) or a file listing |
     | N8 | A page the old site had but we did not publish (orphans, Phase 43) | the version's home page |

     No result may land on the old site (`docs.tibco.com`) or loop.
2. **Help buttons (CSH).** Each converted version records its help identifiers in `csh.yml` (identifier → page and anchor).
   - **Measure the forms first** (Phase 61 step 1). For each help format, find which old address shape the products call: Flare `Default.htm#cshid=<id>`, `Default_CSH.htm#<alias>`, and the WebWorks and DITA maps. Read them from the packages and `csh.yml`, and count them per format and product.
   - **The new site's form (user, 20 Nov):** `<host>/content/<bu>/us/en/<product>/<doc-class>/<version>/csh#cshid=<id>` and the same without `/content` (`<host>/<bu>/us/en/...`). Both must work, for example `https://stg-docs.ibi.com/ibi/us/en/ibi-ai-assistant/online-help/9-3-8/csh#cshid=abc`. Each identifier is tried in **both new forms**, through its **Go URL** (`/go/<short>/<version>/doc/html#cshid=<id>`, when the version has one) and through its **old address** (redirected, with the browser carrying `#cshid=` across), and all three must land on the `csh.yml` target.
   - **Samples:** for each version that has a `csh.yml` and is on staging, 3 identifiers at random, plus every form found above at least 3 times. The expected landing is the identifier's page and anchor in `csh.yml`.
   - **Negative:** an identifier that does not exist (lands on the version's home page), and an empty `cshid=`.
   - **Old side, for comparison:** while the old site is up (until 30 Nov), open the same identifiers on `docs.tibco.com` and record the topic each opens. That proves `csh.yml` matches what the product opened before (Phase 62 step 1).

   The identifier sits after `#`, which a browser never sends to the server. CSH works only if the site's page script handles it, as it does for `#` topic links (S3), so every CSH sample runs in the browser step.
3. **Run.**
   - **Server step** (`scratch/redirect_check.py`): swaps the old host for the staging host, requests each address, follows up to 8 redirects one hop at a time, and records every hop, the final address and the status. It runs through the tool's `Fetcher`, so it gets the 1-request-a-second limit and the refusal handling of Phase 85.
   - **Browser step** (S3 and all CSH): opens each address in the installed Chrome without a window, waits for the page script, and records the final address and anchor. It needs the Playwright package installed in the project environment, using the installed Chrome with no browser download (decision 3). Same request limit.
   - Both steps are read-only. Scenarios and negatives take a few minutes; the full per-version sample takes about 50 minutes; CSH depends on the counts from step 2. Each run goes to the user as a `!` command, or runs here if the user allows the staging requests.
4. **Result per address:**
   - **pass:** lands on the expected page (and anchor), status 200;
   - **wrong page:** status 200 but a different page;
   - **not found:** 404 or the site's 404 page;
   - **not redirected:** stays on the old address;
   - **loop:** more than 8 redirects;
   - **unsafe:** leaves the docs site, or returns a server error (5xx);
   - **not testable yet:** the product itself is not on staging.

   For a fragment (`#heading`), the check confirms the heading exists on the landed page, as `verify` does today.

   **How it was redirected**, recorded for every result:
   - **`301.yml`**: the landing equals the version's map row for this address;
   - **CSH map**: the landing equals the `csh.yml` target;
   - **site-wide rule**: a server rule not tied to a version (`doc/api`, `/products/`, `/dyno/`);
   - **version fallback**: no map row, so it landed on the version's home page;
   - **product fallback**: the version is not on the site, so it landed on the product page;
   - **none**.

   This is read from what our maps hold for the address and where it landed. If the site marks the mechanism in a response header, the header is recorded too and wins. A pass by the wrong mechanism is flagged, for example a mapped page that lands on the home page by fallback.

**Reporting.**
- `reports/redirects/redirect-check-<date>.csv` and `.html`: one row per address with its scenario (S, N or CSH), old address, address tried, expected, landed, hops, status, result, **how redirected** and note. The HTML is filterable, like the verify reports.
- `reports/redirects/summary-<date>.md`: plain words for the business reader. It gives:
  - one line per scenario (passed / tried / not testable yet);
  - a count by how each address was redirected;
  - the negative cases as safe or unsafe;
  - help buttons per product;
  - the failures grouped by kind, each with 2–3 examples.
- `reports/redirects/uat-rows-<date>.csv`: paste-ready rows for the `tibco-url-redirect` tab, in its own columns: Old URL, New Expected URL/Comments, New Actual Redirected URL, Test Pass/fail, Comments. The Comments column says how the address was redirected. It holds the 25 existing rows with results filled in, the scenario, negative and CSH samples, and **one row per failure kind**, not every failure.
- The status page's redirects area gets the counts by hand (`config/status-areas.yaml`), and the status is rebuilt and published.
- Jira: on approval, a dated note on DOCOPS-322 (redirects), and DOCOPS-273 (CSH verify) moved to In Progress. A failure kind on Digital Platform's side becomes a UAT row, not a Jira issue.

**Decided (user, 20 Nov).** Old product pages go to the new product page. Start with the sheet, scenarios and negatives; the full per-version sample follows overnight. Playwright is installed for the browser step, on Chrome, or Edge if Chrome is restricted.

**Not in scope.** Fixing what fails: each failure kind goes to its owner. Map gaps are ours (`301.yml`, `csh.yml`). The server and page-script rules (`/dyno/`, `/products/`, the fallbacks, `#` handling) are Digital Platform's. Building `csh-301.yml` (Phase 61) waits on the CSH results: if the page script already handles the identifiers, it may not be needed. Live-site checks after go-live are a re-run with the live host.

**Time.** Server step and report about 2 h; CSH measurement about 1 h; browser step about 1 h. Runs: minutes for the scenarios, about 50 min for the full sample.

---

### Phase 87: One Structure for Data Virtualization's Five Help Systems, Drafted by AI — **Planned 2026-11-19; awaiting approval**

**Problem (user, 19 Nov).** Data Virtualization ships five help systems (Adapters, Business Directory, Deployment Manager, Studio = the user guides, Web UI). The tool laid each one out as its own TOC and put them side by side, which reads badly (measured on 8.9.0, 10,152 menu entries):
- five top-level entries all titled "Spotfire® Data Virtualization" (each system's Home page), and four "What's New" pages;
- a folder repeated below itself on 80 pages (`deployment-manager/deployment-manager/...`) and a name repeated in the first three levels on 74 (`business-directory/businessdirectory/business-directory/...`);
- 76 adapters in one flat list under a product-name title (Drill twice);
- wrapper titles copied from folder names ("BusinessDirectory", "SDV Web UI", "Whats New").

`config/reframe.yaml` can merge pages by depth or keep guides apart, but cannot restructure across help systems, rename folders or retitle parents.

**Plan.**
1. **AI draft per version** (8.9.0 first; 8.8.1/8.8.0 reuse it where their trees match). An agent reads the five TOCs and writes `reports/ai-grouping/tibco-data-virtualization-<version>.md` plus a plan file:
   - top-level sections in reading order (for example What's New; Getting Started and Installation; User Guide; Adapters; Business Directory; Deployment Manager; Web UI; Administration and Security; Client Interfaces and API; Reference; Troubleshooting), each with a title and a short folder name;
   - which existing subtree goes under which section;
   - wrapper entries to collapse (`deployment-manager/deployment-manager` → `deployment-manager`);
   - new parent groups where a list is too long, with a title and folder name (adapters by kind: relational databases, big data and NoSQL, cloud storage and files, SaaS and web);
   - retitles (each Home page, the four What's New pages named per component) and duplicates to drop (the second Drill entry);
   - **topics shared between help systems** (measured 19 Nov on 8.9.0: 110 titles appear in more than one system; 45 have identical text, 14 nearly identical, 51 differ): an identical copy is published once, and the other copy's old address redirects to it; a nearly identical pair is listed with its differences for a decision; a different pair with the same title ("Authentication" per adapter, "Introduction") stays, and its parent tells them apart. The Deployment Manager help (41 pages) repeats the titles of the Administration Guide's Deployment Manager chapter, but only 5 texts are identical, so the draft compares them page by page and recommends which to keep.
   No page's content changes. A page is only dropped as an identical duplicate, with a redirect, and only once the draft is approved.
2. **Review.** You approve or edit the draft before anything moves.
3. **Apply** with a new script, `scratch/restructure.py`, on the reframed workspace:
   - move each page to its new folder path;
   - write a short landing page for each new parent group (title plus the list of its children);
   - rewrite every link;
   - regenerate `toc.yml`;
   - record the new names in `rename-map.csv` and re-point `redirects.yml`, so `sync` rebuilds `301.yml` and a later reframe keeps the layout.
   Then `sync` to the repo.
4. **Japanese.** Re-run `scratch/dv_ja_mirror.py`. It reads `rename-map.csv` and the English menu, so the Japanese follows the new layout page for page.
5. **Checks.**
   - every page before is a page after (page counts per version unchanged);
   - every old address still redirects;
   - `validate` with 0 errors and the letter-case, spaces, heading and `<` checks;
   - `verify --skip-published` against the old site;
   - an AI review of the final menu for remaining repetition or odd titles.

**Scope.** Data Virtualization 8.9.0, 8.8.1, 8.8.0 (English and Japanese). Statistica is the same kind of problem (several help systems, one page per topic) and could follow with the same script, after DV.

**Time.** About a day: draft 1–2 h, script 3–4 h, apply and checks 2–3 h. It changes every published DV path, so the old URLs rely on the redirects; Digital Platform gets a note. The old site goes off 30 Nov.

### Phase 86: Data Virtualization in Japanese, from the Docs Team's Packages — **Approved 2026-11-19; in progress; DOCOPS-254**

**Problem.** Data Virtualization 8.8.0 and 8.8.1 have Japanese online help on docs.tibco.com only (6,917 pages, open-issues.md "Translated pages that are on the live site but not in any package"). The docs team has now supplied full product drops (user, 19 Nov): `cache/downloads/8.8.0-DOC-3/` and `cache/downloads/8.8.1-GA/`, each with `doc/html/en-US/` and `doc/html/ja-JP/`.

**Measured (19 Nov).** Japanese roots `BusDirHelp`, `DeployManHelp`, `StudioHelp`, `WebUI`; no `AdapterHelp` (the adapter guides are English only). 8.8.0: 111 + 45 + 2,999 + 53 = 3,208 pages; 8.8.1: 113 + 45 + 3,016 + 535 = 3,709. Total 6,917, the live site's count. One Japanese PDF per version.

**Plan.** The Phase 57 path, as for WebFOCUS:
1. **Package.** Zip each drop as it is and register it as the version's translated package: `docushift --locale ja-jp download --product tibco-data-virtualization --version 8.8.x --from-file <zip>` (lands in `families/ja-jp-…/`). Check first that its `en-US` tree matches the English package already converted; if it differs, only `ja-JP` is used.
2. **Convert.** `docushift --locale ja-jp convert` for both versions (a `!` command for the user). Output in `output/ja-jp-spotfire-data-virtualization/`, records in `cache/state-ja-jp.db`; `versions.csv` is not touched.
3. **Layout.** Translated trees are not merged (Phase 57), so the Japanese help is **one page per topic**, while the English 8.8.x help is grouped. The menu follows the Japanese package's own TOC. Pictures the Japanese build lacks are borrowed from the English build (`LOCALIZED_IMAGE_BORROWED`).
4. **Repo (user, 19 Nov): the English repo.** The Japanese help goes into `en-us-spotfire-data-virtualization-userdocs` as `ja-jp/tibco-data-virtualization/online-help/8-8-x/`, beside `en-us/`; no `loc-` repo. `--locale ja-jp sync` writes a `loc-` tree, so it syncs into a local scratch folder and the `ja-jp/` tree is moved into the English repo; `301.yml` targets are rooted at the repo, so `/ja-jp/...` holds.
   - **Found while converting (19 Nov):** the drops hold one Flare root per help system *inside* the language folder (`doc/html/ja-JP/StudioHelp`), so no root named a language and every one was left to the English run. `roots.container_locale`: a root takes its folder's language when that folder is not itself a root (a root nested in WebFOCUS's `html/ja-jp/` root stays the primary run's, Phase 57). Test in `test_roots.py`.
   - **Mirror the English layout (user, 19 Nov).** The Japanese pages are the same source topics as the English (`doc/html/ja-JP/X` and `en-US/X`), and the English 8.8.x was renamed, not merged (10,515 topics, 10,515 pages; `reframe.yml`). `scratch/dv_ja_mirror.py` places each Japanese page at the English page's new path from the English `rename-map.csv` (old path equal, or `BusDirHelp/` + the Japanese `BusinessDiirectory/...`): 8.8.0 3,151 of 3,203, 8.8.1 3,130 of 3,705; the rest stay under `unfiled/`. Pictures stay where they are and links are rewritten from each page's new place; `toc.yml` is the English menu with each entry's Japanese title, English-only entries (the adapter guides) dropped; `301.yml` rows re-pointed to the new paths. Checked by `validate` and a page-for-page path comparison with the English tree.
5. **Fixes.** The same as the English: R002 escapes, note labels, menu title, `301.yml` in the new shape for the Japanese old URLs (`docs.tibco.com/pub/tdv/8.8.x/doc/html/ja-JP/...`). Then `validate`, a local `verify --skip-published` against the Japanese live pages, and a hand-over note.

**Not in scope.** Grouping the Japanese help like the English; the English-only adapter guides; 8.9.0 (no Japanese edition).

**Time.** About half a day after approval (conversion of ~7,000 pages is the long step). The old site goes off 30 Nov.

### Phase 85: `verify` Waits Out a Refusal Instead of Calling the Page Missing — **Built 2026-11-19 (approved the same day); DOCOPS-383**

**Problem.** From about 19:30 on 18 Nov to 05:52 on 19 Nov, stg-docs.ibi.com answered about 2,000 of our requests with `429 Too Many Requests` or dropped the connection. Two ibi batches and the Spotfire batch were running, at 2 requests a second each, 6 threads per run. The checker treated each refusal as a page that is not served:
- `utils/http.build_session` retries a 429 three times with backoff 1.5 (about 10 seconds in all), then returns the 429;
- `Fetcher.get` **caches** that 429 as the page's answer, so a later run without `--refresh` reads it back;
- `published._page` turns any non-200 into `missing`.

10 ibi versions read `lost` only because of this (`reports/verify/triage-ibi2b-2026-11-19.md`); about 1,700 refusals sit in `cache/verify/`.

**Plan.**
1. **Never cache a refusal.** `Fetcher.get` caches 200, 3xx and 404/410 only. A 429, a 5xx or a dropped connection is returned to the caller and not written, like a network failure today.
2. **Wait it out, shared across threads.** On a 429, 503 or dropped connection after the session's own retries, the fetcher sets a cool-down every thread honours: `Retry-After` if the site sends one, else 30 s doubling to at most 5 min. It then retries the URL, up to 6 rounds (about 15 min at worst), and halves its own request rate for the rest of the run. Each cool-down is a line in the run's log.
3. **Report a refusal as "not checked", not "missing".** If a page is still refused after the rounds, `_page` records the new status `refused`, not `missing`. A new finding, `VERIFY_PAGE_REFUSED` (warning), lists those pages, and the version reads `issues`, never `lost`, on refusals alone. A refused **menu page** stops the version with `uncheckable` (existing status), so a version is never compared against nothing.
4. **Clear the stored refusals.** `scratch/purge_verify_refusals.py` (dry run first) deletes `cache/verify/` entries whose status is 429, 5xx or 0. Then the 10 affected versions are re-checked.
5. **Gentler defaults for staging.** `verify.rate_limit_per_second: 1` in `config/docsite.yaml` (verify's own floor; the docsite crawl keeps 2), `verify.max_concurrent_requests: 4`. The remaining ibi checks run **one batch at a time** (`SLOTS=1`).
6. **Tests:** a fake session answering 429 then 200 (retried, cached once as 200), always 429 (not cached, `refused`, finding raised, version not `lost`), `Retry-After` honoured, menu page refused (`uncheckable`).

**Not in scope.** Asking Digital Platform whether a rate limit was switched on and what rate is allowed (UAT row in the triage report). If they name a rate, it goes into step 5.

**Jira.** A sub-task under DOCOPS-338 (verify, Phase 77) when approved, or a note on DOCOPS-366 (checker false alarms).

**As built.** `fetch.Fetcher` (`REFUSED`, `_request`, `_cool_down`, `_retry_after`; a stored refusal is asked again), `Throttle.slow_down`, `published` status `refused` and `refused_images`, `VersionCheck.refused`, driver records `VERIFY_PUBLISHED_PAGE_REFUSED`, `config/docsite.yaml` verify keys passed through by `cli.verify`. 8 tests; suite green apart from the stale catalog guard `test_the_shipped_report_retires_the_measured_set` (fails before this phase too: 6 against 71). Re-checks: `cache/overnight/ibi2-fix.txt` (18 lines), then `ibi2-a`/`ibi2-b` resume, one slot.

**Order after approval.** Build and test (about 1.5 h). Purge, then re-check the 10 versions and Container Edition 1.2.2–1.3.3 (stored nothing when the disk was full). Then the 68 not started, in one slot. Then triage, applying `triage-ibi2b`'s YAML first.

### Phase 84: Streaming's Model Management Server Guide from Its Markdown — **Built 2026-11-18 (approved the same day); on `content-fix`; DOCOPS-381**

**Problem.** Streaming 11.2.0 and 11.2.1 ship a second manual in `html/mms/`, the Model Management Server (MMS) guide: 46 pages per version, made by Maven Doxia from Markdown. §5.6.1 set it aside as `foreign-generator`, and nothing converted it, the predecessor included. The old site publishes all 92 pages, and they are in its Coveo sitemaps for both versions. Our output has no MMS page, no `301.yml` row for one, and no link into one (no Streaming guide links to `mms/`). When the old site goes off on 30 Nov, the guide is gone. User, 18 Nov: it cannot be dropped, and it goes in Streaming's main menu.

**Source (measured 18 Nov).** The writers' repository, cloned to `cache/downloads/ep-streaming-web/ep-streaming-web/` (`master` is 11.3.0-SNAPSHOT). The guide is `documentation/public-documentation/src/site/`: `markdown/` plus `site.xml` (the menu). **Release tags `sb/releases/11.2.0` and `sb/releases/11.2.1` hold each version's text**, 45 `.md`/`.md.vm` files each. Only 11.2.1 has `release-notes/mms-110201.md`. The copy in `cache/downloads/ep-streaming-web/markdown/` is `master`, so it is not used.
- 39 `.md` files; links between pages already point to `.md`.
- 6 `.md.vm` files (Velocity templates, all in `installation/`): `${project.version}` (11.2.x) and `${installerVersion}` (pom `installer.version`, 1.4.0 / 1.4.1), plus `#[[###]]#` escapes for headings. Every other `$NAME` sits in a shell example and stays as written.
- Pictures: 127 PNG and 10 SVG under `markdown/images/`; 12 `.plantuml` sources, whose rendered pictures are taken from the published HTML.
- 46 published pages against 45 files: the extra one is `reference/openapi/artifact-manager/index.html`, which Doxia generates from an OpenAPI spec (one large page).

**Change.**
1. **Export per version.** `git archive <tag> documentation/public-documentation/src/site` into `cache/downloads/str-mms/<version>/`. Then render the 6 templates: fill in the two variables (values from the tag's pom) and turn `#[[…]]#` back into plain text. The other Velocity text stays as written. Check: no `${project.` or `${installer` left.
2. **Fit to the help's house style.** Use the same small Markdown pass `reframe` applies to converted pages (front matter title, note labels, picture paths), then copy the result under each version as the folder `mms/` (`output/en-us-tib-streaming/tibco-streaming/<version>/mms/`). Each page's title comes from its first heading.
3. **Menu.** One new top-level entry in each version's `toc.yml`, **"Model Management Server"**, after "Studio Reference". Its children follow `site.xml` (Overview, Installation Guide, User Tasks, Administration, Authorization and Authentication, Reference with Glossary, REST APIs and Release Notes). The menu builder reads `site.xml`, so the menu is not hand-edited and is rebuilt on every run.
4. **Redirects.** One `301.yml` row per page, from `…/pub/str/<v>/doc/html/mms/<path>.html` to `mms/<path>.md`.
5. **The OpenAPI page.** Not prose. Same treatment as the other API references (§6.3, DOCOPS-245); the menu entry links to wherever that puts it. *Open point for the user (below).*
6. **Checks.** `validate` on both versions: 0 broken links and pictures; menu and redirects resolve. Text check: each page's words against the published HTML (`verify`-style comparison, local). Spot-check 3 pages a reader would open: Installing MMS, AKS Installation, Release Notes.
7. **Publish.** On Streaming's `content-fix`, one commit per version. It goes to `wip` with Streaming in R3 (Thu 26).

**Scope guard.** No change to the DocBook engine or the rest of Streaming. `sfire-sfds` (Spotfire Data Streams) has no `mms/`, so it is not touched.

**Open point.** The OpenAPI page: (a) with the other API references (default), or (b) skipped, with the menu linking to the REST APIs index only.

**Effort.** About 1 day (DOCOPS-381, 1 SP): export and templates 0.25, house style, menu and redirects 0.5, checks and publish 0.25.

**As built (2026-11-18).** User: convert from the tags; OpenAPI page with the other API references.
- `scratch/mms_build.py` does Steps 1-5; `--publish` places the guide in the repo. **Re-run it after any `convert` of Streaming 11.2.0/11.2.1**: convert rewrites `toc.yml` and `301.yml` without the guide. Its blocks are marked, so a re-run replaces them.
- **Publish is targeted, not a `sync`.** A full Streaming sync would re-copy every page and undo the repo-only R002 fixes (`05f0c9f`). So `--publish` copies `mms/`, adds the marked menu block, and adds the redirects in the repo's served form.
- **House style added during checks:** underlined headings become `#`/`##`; the writers' hidden `<!-- -->` notes outside code are removed. `<a name>` markers become `<a id>`, and every `#fragment` is pointed at the heading's anchor, because the platform builds anchors from heading text only (`validation/references.py`; 26 links in 11.2.0, 21 in 11.2.1). Links to pages that were never published become plain text, and the 2 pictures that were never published are dropped. All of these are dead on the old site too.
- The 6 pages missing from `site.xml`'s menu (GKE, Synchronizing Artifacts, Usage, external storage in 11.2.0, the release notes) are listed last under their folder.
- `mms-sso-setup.md` keeps `kubernetes-installer-${installerVersion}.tgz`: it is a plain `.md`, and the live page shows the same.
- **Checks:** `validate` on the repo: 0 errors on both versions. Warnings: 17 (11.2.0) and 22 (11.2.1) `ANCHOR_MISSING`, 2 of them there before. The MMS ones are source typos and sections with no marker (`installation-0f-prerequisites`, the 11.2.1 release-notes index); each lands on the right page, as on the old site. Text against the live pages: 98% of words present. The remainder is the live pages' raw Markdown (the GKE list on the installation index shows unrendered there) and `<placeholder>` words in code that the word count reads differently.
- **Commits (`content-fix`, pushed):** userdocs `c163c7e` (11.2.0) and `98d5eef` (11.2.1) (184 files each); resources `b2e09ef` (`api-references/11-2-x/mms-artifact-manager/`). They go to `wip` with Streaming.
- Left: staging check after the `wip` push; the UAT row if anything shows wrong.

---

### Phase 83: Committed Paths in the Case the Links Use — **Built 2026-11-17 (approved the same day); DOCOPS-374**

**Problem.** A published link names a picture, a file or a page in a letter case the repository does not hold: BW Plug-in for AI 6.0.1 `user-guide/rag-palette/chunk-activity.md` links `../../resources/images/chunk-activity.png`, the repo holds `Resources/Images/chunk-activity.png`. Windows folds case, so `validate` passes; AEM does not, and serves a placeholder.

Measured 17 Nov on `origin/wip` (`git ls-tree` + `git grep`, never the disk; script and rows in `C:/tmp/case_audit/`):

| | Versions | Files | Links | of which: pictures in pages | other files in pages | `toc.yml` rows | `301.yml` rows |
|---|---|---|---|---|---|---|---|
| ibi | 85 | 3,114 | 17,307 | 16,219 | 0 | 544 | 544 |
| TIBCO | 64 | 181 | 4,151 | 417 | 10 | 1,862 | 1,862 |
| **Total** | **149** | **3,295** | **21,458** | 16,636 | 10 | 2,406 | 2,406 |

- Top products: ibi WebFOCUS client (9 versions, 10,232), ActiveSpaces EE (6 versions, 3,560, nearly all `toc.yml`/`301.yml` rows into `Installation/`, `Administration/`, `Concepts/`, `Security/`), ibi FOCUS (9, 3,224), Data Intelligence (5, 1,121), WebFOCUS Container Edition (13, 1,100), iWay Service Manager (2, 677), Reporting Server (9, 426), Open Data Hub (11, 336), 23 BW plug-ins (1-175 each).
- Page-to-page links in page bodies, measured separately: 746 more (Container Edition 365, ActiveSpaces 324, BW plug-ins 47).
- **Where the case differs:** a folder in 99.2% (`infoassist`/`infoAssist` 4,397, `securityadmin`/`securityAdmin` 3,765, `subsystems`/`Subsystems` 3,120, `resources`/`Resources` 2,743, `administration`/`Administration` 1,782 ...), the file name in 136, both in 32. **No collisions:** no repo holds two files that differ only by case.
- `verify` saw 14 versions / 2,660 because it checks only what staging has served; the census above is the full count.
- **Missing entirely (not this phase):** 3,781 links whose target is in no case at all — TIBCO 2,567 in 233 versions (1,955 `301.yml` rows), ibi 1,214 in 107 versions. Rows in `C:/tmp/case_audit/missing.csv`.
- `origin/content-fix` (where the fix ships): the same 9 repos, 21,456 links (bw-plugin 578 instead of 580).
- Spotfire DV and Statistica have no `wip` branch and were not measured.

**Cause.** Not the converter's links. The converter writes link and file in one spelling: `transforms/assets.py` `_on_disk` (Phase 52) spells an asset as the source disk does, and `reframe/packer.py` `asset_destination` lower-cases asset folders for the copy and the link alike, so the reframed tree is consistent (`reframed/.../6.0.1/resources/images/`). `sync` swaps that tree onto the repo, and the working tree on disk is right too (`.../6-0-1/resources/`). The case is lost at **`git add`**: every publish repo has `core.ignorecase=true`, so a path already tracked as `Resources/Images/x.png` (the first publish, or the predecessor's content of 6 Oct) keeps its index spelling when the disk now says `resources/images/x.png`, and a new file under that folder takes the folder's index spelling. `git status` stays clean. Every finding is an old folder spelling the index never let go of; that is why it is folders and never collisions.

**Change.**
1. **Publish step records case-only renames.** After `sync` places a version (and in any `git add` script under `scratch/`), the version folder is re-indexed from disk: `git rm -r --cached -q <folder>` then `git add <folder>`. Git then records `Resources/Images/x.png -> resources/images/x.png` as a rename; blobs are unchanged. A helper in `sync/` (`reindex_case(repo, folder)`) does it and reports the renames it made.
2. **R004 "Committed path differs in case from the file on disk"** (`src/docushift/repairs/r004_path_case.py`, DOCOPS-374, Phase 83). Unlike R001-R003 it does not rewrite text: R002 already sits in these pages, and a link rewrite would be undone by the next sync (the reframed tree spells `resources/`). It repairs the repo index.
   - **census:** per version, the links (`![]()`, `<img src>`, local non-page files, page links), `toc.yml` and `301.yml` targets that resolve only case-insensitively against `git ls-tree -r <ref>`. `Repair` gains an optional `scope="repo"` with `census_repo(repo, ref) -> {key: count}` and `apply_repo(repo, folders, dry_run)`; text repairs are unchanged.
   - **apply:** re-indexes each affected version folder as in (1) when the disk spelling matches the links; where it does not (a file on disk in neither spelling, a folder moved by Phase 80), it rewrites the link to the committed spelling instead and lists it. Idempotent: a second run finds nothing.
   - Tests in `tests/unit/test_repairs.py`: registered with ticket; a temp git repo with `core.ignorecase=true` and `Resources/Images/a.png` tracked, `resources/images/a.png` on disk and linked → census 1, apply records the rename, census 0, second apply no change; a target missing in every case is not counted; a page's text bytes unchanged.
3. **validate checks the committed tree, not the disk.** `validation/links.py` resolves by exact listing of the disk, which is right on disk and wrong in git. New error **`LINK_CASE_UNCOMMITTED`**: a link, `toc.yml` or `301.yml` target that exists on disk in its exact case but is committed (`git ls-files`) only in another case. The message names both spellings. Run by `validate` when the target is a git repo; R004's `confirm` is this code.

**Steps.** (1) `reindex_case` in `sync/` with tests; call it from `sync` after `_place`. (2) R004 with its census and apply, tests as above. (3) `LINK_CASE_UNCOMMITTED` in `validate`, with a test on a temp repo. (4) `repair census --repair R004` on the content-fix trees; compare with this table. (5) Apply on `content-fix` only (wip frozen): ibi container-editions, di-ism, focus, webfocus, wf-reporting-server; TIBCO activespaces, bw-plugin, data-management, tra. One commit per repo, renames only; `git diff --stat -M` shows 100% renames and no page text changed, so R002 and the other repairs on these pages stay. Then `validate` (0 `LINK_CASE_UNCOMMITTED`) and census 0. (6) Push with R2, in R2's chunks. (7) After any later sync of these versions, the R002 apply runs first and R004's census must read 0 (the sync-side fix makes it so); a version that shows R004 again is re-indexed before the push. (8) Confirm on staging with the BW Plug-in for AI 6.0.1 chunk-activity picture and one ibi FOCUS page; add the UAT row.

**Effort.** About 2 days: sync step and tests 0.5, R004 and tests 1, validate 0.25, apply and checks over 10 repos 0.25. No page text changes; the AEM paths of the affected pictures and of ActiveSpaces' four folders change case, which is what the links and menus already name.

**As built (2026-11-17), Steps (1)-(3).**
- `validation/committed.py`: the audit script's extraction and the case-only lookup against `git ls-tree -r <ref>` (or the index when no ref), shared by R004 and `validate`.
- `sync/reindex.py` `reindex_case(repo, folder)`; `sync_one` calls it after `_place` when the folder is in a git work tree under the target, and prints the renames. A folder git does not track yet is not staged; a tracked file `.gitignore` matches is added back by force.
- R004 (`scope="repo"`): `repair census --repair R004 [--ref <ref>]` reads the index by default, so a census right after an apply (staged, not committed) reads 0. `repair apply R004` stages; it writes `reports/repairs/apply-R004-<date>.csv` (one row per rename or respelled link).
- `LINK_CASE_UNCOMMITTED` (error): checked only in a version folder holding a file committed in another case, so the clean folders read no page twice.
- Left: Steps (4)-(8).

### Phase 82: Old-Site URL Rules per Version — **Built 2026-11-16 (approved the same day); DOCOPS-354**

**Problem.** `config/origin-urls.yaml` takes one URL template per product. Three published versions need a different rule from their sibling versions, so none can be declared, and their `301.yml` holds no page rows (every old page URL 404s after 30 Nov):
- Partner Management Portal 1.0.0 was served under `/emp/`, while 1.1.0 and 1.1.1 derive correctly under `/pub/`;
- BCTCM 6.2.0 needs `doc/bctcm/` (it ties with `doc/webclient/`), and a product-wide entry would write invented rows for 6.1.0 and 6.1.1;
- BCTCM 6.1.0 (and 6.1.1) has no version in its `zip_url` and serves two source roots at two addresses (`html/` under `doc/bctcm/html/`, `tib_bctcm_client/` under `doc/webclient/html/`).

**Change.** An entry may carry `versions:`, keyed by version, each a template or a list of rules:
```yaml
tibco-businessconnect-partner-management-portal:
  versions:
    "1.0.0": {template: "https://docs.tibco.com/emp/{folder_path}/doc/{path}", drop_segments: 1}
tibco-businessconnect-trading-community-management:
  versions:
    "6.2.0": {template: "https://docs.tibco.com/pub/{folder_path}/doc/bctcm/{path}", drop_segments: 1}
    "6.1.0":
      - {prefix: "html/", template: "https://docs.tibco.com/pub/bctcm/6.1.0/doc/bctcm/{path}", drop_segments: 1}
      - {prefix: "tib_bctcm_client/", template: "https://docs.tibco.com/pub/bctcm/6.1.0/doc/webclient/html/{path}", drop_segments: 1}
```
- A version listed wins over the product's own template; a version not listed falls back to the product template, then to derivation, exactly as today. An entry with only `versions:` declares nothing for the other versions.
- A rule list picks the first rule whose `prefix` the source path (after `drop_segments`) starts with; a topic no rule matches gets no row and is counted in `ORIGIN_PAGE_UNMAPPED`.
- A template with no `{folder_path}` is allowed (6.1.0's folder has no version). `ORIGIN_TEMPLATE_REJECTED` names a bad version entry.
- `origins.fingerprint` covers the version entry, so a change re-merges only that version.

**Steps.** (1) `origins.declaration` takes the version; parse and validate `versions:`, with unit tests for each case above, including that 1.1.0/1.1.1 and the other BCTCM versions keep their rows. (2) Declare the three, and prove each in memory against the cached sitemap (placed / total). (3) Re-merge the four versions (6.1.1 too, if it is published) and compare page lists with what is published. (4) Sync, keep only the `301.yml` files (a sync would undo R002 on the pages), commit locally, push with R2.

**Effort.** About half a day. No change to any published page.

### Phase 81: AI-Assisted Grouping for New Versions — **Built 2026-11-15; first candidate Flogo 3.0.2**

**Decision (user, 15 Nov).** Pages by menu depth (Phase 78), with the `depth:` entries drafted by an AI agent per chapter, is the **default for every newer and future version**. Older published versions keep their layout: correcting them is too expensive.

**The problem.** A pinned product laid out every version against the pin (`Reframer.pin_for`), so a new version could not have its own depth layout while its older versions stayed pinned. Flogo was pinned to 3.0.1 on 15 Nov so that 3.0.2 would not regroup the published versions; 3.0.2 should still get its own layout.

**The rule (built).** A version whose own policy (`policy.for_version(number)`) has `depth:` entries is laid out on its own: its pin is itself, whatever `pin_layout_to` or the automatic pin says. Every other version keeps its pin and its layout exactly; the reference it projects onto is packed with its own policy (Phase 78's `_reference_layout` key), so the new version's entries never reach it. A product with no pin at all is unchanged.
- `pin_for` applies the rule, so the layout, the refusal message and `reframe --dry-run`'s Pinned column all agree. `reframe_one` now writes `pin_for` into the policy for hand pins too; that only differs for a depth version, whose key changes anyway with its entries.
- Tests: a hand-pinned product with entries on its newest version (that version by depth; the pin and an older version byte-identical, policy keys unchanged); the same with an automatic pin; an unpinned product still reports no pin.

**The process for each new version.**
1. Convert the version.
2. An agent drafts `depth:` entries per guide and chapter, scoped to that version (`versions: ["<version>"]`). It measures chapter sizes with `scratch/ai-grouping/levels.py` (the method used for EMS) and follows Phase 78's criteria and `reports/reframe-rule-2026-11-12/ems-level-plan-draft.md`: a chapter is one page unless it is large, and then it is grouped one or two levels down; reference listings stay whole.
3. The draft goes to `reports/ai-grouping/<slug>-<version>.md` for review.
4. The approved entries go into `config/reframe.yaml`.
5. Reframe, compare with the draft, and publish.

Older versions are untouched: no entries are written for them, and they keep projecting onto their pin.

---

### Phase 80: Product Folder Names AEM Can Serve (50 Characters) — **Built 2026-11-14; apply pending; DOCOPS-372 (DOCOPS-346), decision D8**

**Why.** The AEM team says staging cuts a product's folder name after 50 characters (confirmed: `tibco-businessconnect-configstore-management-interface-protocol` is served at `/us/en/tibco-businessconnect-configstore-management-inter/...`). They are not expected to lift the limit.

Measured 14 Nov:
- **92 TIBCO products (250 published versions)** have longer folder names. This is most of DOCOPS-346's "not served" list.
- **Collisions:** 24 of them share a shortened folder in 8 groups (Apache Cassandra, Kafka and Pulsar all become `...-plug-in-for-apach`). In 7 groups they also share a version number, so one overwrites the other.
- Our redirects (`301.yml`, `redirects.yml`), help IDs (`csh.yml`) and cross-product links use the full name, so none of them reaches these pages.

Go-live blocker.

#### Decisions (proposed)

| decision | choice | why |
|---|---|---|
| **Where the short name lives** | A **publish name** per product, kept apart from the catalog slug. It is listed in `config/publish-names.yaml` (`slug: folder`); products not listed publish under their slug as today. | The slug keys the workspace, `state.db`, `versions.csv` and every report. Renaming it would move every tree for a URL concern. |
| **The names** | `reports/url-names/proposal-2026-11-14-v2.csv` (approved): **108 products**. The 92 over 50 characters, plus the 16 shorter BW plug-ins, so the whole family is `tibco-bw-plugin-...` (user, 14 Nov). For the 92: longest 50, no duplicates, none equal to another product's folder. A fixed list of word substitutions (`activematrix-businessworks-plug-in-for-` → `bw-plugin-`, `businessconnect-container-edition-` → `businessconnect-ce-`, `managed-file-transfer` → `mft`, `-enterprise-edition` → `-ee`, ...) applies to every name over 50; 9 names are picked by hand. Outside the BW plug-ins, **only names over 50 change**, so every other product already served keeps its address. | The site is not live, so no public URL changes; the old docs.tibco.com redirects are rebuilt to the new folders anyway. |
| **Who uses it** | Every writer and reader of a served address: sync's repo folder (`en-us/<folder>/...`), the served form of `301.yml`, `redirects.yml` and `csh.yml`, cross-product links, `verify`'s URL building, and the status page's links. The workspace (`output/`, `reframed/`) is unchanged. | One function, `publish_name(slug)`, used everywhere an address is formed. |
| **A guard** | `validate` raises a new error, `PUBLISH_NAME_TOO_LONG`, for a product folder over 50 characters or two products sharing a 50-character prefix. `catalog fetch` warns for a new product whose name would need an entry. | New products from the delta refreshes must not bring the problem back. |
| **Republishing** | Per product: `git mv en-us/<slug> en-us/<folder>` in its repo (history kept), then `sync` writes the changed redirect and help-ID files. One commit per family chunk (about 10 products), on `content-fix`, out with **R2 (Thu 19)**, spread out as R1. | The move is a rename, so git and the pipeline see renames, not deletes plus adds. |

#### Steps
1. `publish-names.yaml` from the approved proposal; `publish_name()`; used in sync, the redirect, help-ID and link writers, `verify` and the status page. Tests: a listed product publishes under its folder; an unlisted one is unchanged; `verify` builds the short URL; `validate` raises `PUBLISH_NAME_TOO_LONG`.
2. Dry run on one product per family, compared with today's tree: only the folder name and the served addresses differ.
3. Move and sync per family on `content-fix`, then `validate` (0 errors).
4. With R2; then `verify` the 250 versions (Batch 4).

*Effort: about 1.5 SP (build 1, apply 0.5). Exit: no published product folder over 50 characters; the 250 versions served at their new folders; old-site redirects and help IDs reach them.*

**As built (2026-11-14).**
- `config/publish-names.yaml`: the 108 approved rows, `slug: folder`. `ConfigManager.publish_name(slug)` (the folder, or the slug) and `catalog_slug(folder)` (the reverse, for readers of the repos). Checked on load (`PublishNamesError`, also in `publishing_problems`): a folder is lowercase letters, digits and hyphens, at most 50; no two products share one; none is another product's slug.
- Writers: `sync`'s product folder in both trees (so every doc-class, `archives/` and `api-references/`), and from it the rooted `301.yml` / `csh.yml` rows; the `301.yml` DAM paths; the product's `redirects.yml`, which also claims rows written under the slug, so a moved folder's rows are replaced, not doubled; `convert`'s API-reference links (the API prefix is part of convert's currency, so the 5 pages linking API trees of renamed products re-convert on the next `convert`); `reframe`'s `rename-map.csv` URL column (not in the merge's key: never published).
- Readers: `verify` finds the folder, looks the product up by its slug (`validation.tree.relabel`) and builds every staging URL and rooted prefix from the folder; `repair census/apply` key by slug and match paths by folder; `--product` on `validate`, `csh`, `verify` and `repair` takes the slug or the folder.
- Unchanged on purpose: `published_help_length` measures with the slug (never shorter), so converted and merged trees do not move; `validate` reports folder names (it reads the target, not the config). No cross-product links exist in the TIBCO repos (only `docs.tibco.com/products/<slug>` links to the old site).
- Guard: `PUBLISH_NAME_TOO_LONG` (validate, error), naming any folder served at the same address; `PUBLISH_NAME_MISSING` (catalog, warning) for an in-scope product over 50 with an eligible version and no entry (0 today).
- `scratch/move_publish_folders.py`: `git mv` per repo and locale, then rewrites the folder's map rows; dry run by default, `--family`, `--product`, `--apply`; never commits. Dry run 14 Nov: 105 products (3 BW plug-ins are not published), 172 moves in 19 repos, 25,384 files, 63,362 map rows. On a copy of BW Kafka, move then `sync` left only the folder name changed, apart from document rows `sync` was already due to add.
- Left: 8 published product folders over 50 are not in the list (9 folders, archives or documents only, nothing eligible); `validate` names them until they are removed or named.

### Phase 79: Backslash Escapes AEM Shows Literally — Repair R002 — **Built 2026-11-14; census and waves pending; DOCOPS-360**

**Why.** AEM's Markdown renderer does not read CommonMark backslash escapes in normal
text (code spans and fences are fine). Two kinds were confirmed on staging: `\<` shows as
`\<` (FTL `## GET persistence/clusters/\<clus_name>`), and `\\`, the escape for one
backslash, shows as `\\` (Foresight `Systems\\ArchiverDemo\\Archiver_Main`). Measured
13 Nov: about 11,600 prose `\\` on about 1,970 TIBCO pages, plus `\<` (FTL alone about
3,800). The converter already writes `&lt;` for new conversions (`fix/angle-brackets`).

**The rule** (`transforms/escapes.py`, shared by the converter and the repair):

| written today | becomes | staging |
|---|---|---|
| `\<` | `&lt;` | confirmed, FTL 7.3.0 test page (476383b) |
| `\\` before a letter, a digit, or a space with more text on the line | `\` | confirmed, Foresight 6.0.0 test page (53c7ee8) |
| `\\` before punctuation, at a line end, or at the end of the text | `&#92;` | **not confirmed**; one constant, `BACKSLASH_BEFORE_PUNCT` |

A plain `\` there would escape the next character (`\*` is an asterisk) or make the line
ending a hard break. Every other escape (`\*`, `\_`, `\[`, `\#`, `\|` ...) is unchanged.
Not touched: front matter, fenced and indented code, code spans, raw HTML blocks
(CommonMark's types 1, 2, 6, 7) and inline HTML tags. In raw HTML no escape is read, so
`\\` there is the source's text: BusinessWorks' `<span class="Code">\\</span> signifies to
split when a backslash`, EMS's `<code>'^.*_SERVER\\.tibco\\.com'</code>` in a raw table.

**Built.**
- `transforms/escapes.py`: `fix_markdown` (idempotent, line endings kept).
- Converter: `driver._render` applies it to every page body as it is written.
  `markdown.escape` still writes `\\` inside the walk, which relies on it (a backslash
  before a newline is always a break). `_CONVERTER_VERSION` is unchanged: trees already
  written are R002's job.
- `repairs/r002_escapes.py`: R002, `git grep -E` pattern `\\\\|\\<`, no confirm finding
  (none names a literal backslash on staging), ticket DOCOPS-360.
- Tests: `test_repairs.py` (rule, code, raw HTML, front matter, CRLF, a pipe cell,
  idempotence, the pattern in a real git repo), `test_converter.py` (a written page needs
  no R002).

**Measured 2026-11-14, read-only** (`detect` over the files `git grep` names; 24 TIBCO
repos, no Spotfire, no ibi): **5,511 files, 40,354 changes**: 28,602 `\<` and 11,752
`\\`, of which 2,058 take `&#92;`. Biggest: Data Management 6,330, Foresight 5,969,
iProcess 4,722 (734 `&#92;`), Streaming 4,150, BPM 3,838, FTL 3,829.

**Left:** confirm `&#92;` on a staging page (change the constant if AEM shows it raw);
`repair census`, then R002 in waves with R1/R2, as R001 was.

---

### Phase 78: Pages by Menu Depth: EMS 10.5.1 First — **Built 2026-11-13; apply pending; DOCOPS-367**

**Why.** Today's packing (R1) fills pages up to 3,000 words with runs of consecutive siblings. On 432 merged TIBCO versions, 40% of pages hold only some of a parent's children. EMS 10.5.1's 17 destination properties, for example, are split 10 + 7 across two pages. "All-or-nothing" sibling merging was measured and rejected: pages more than double (`reports/reframe-rule-2026-11-12/`).

The user's alternative: for selected products, **no word cap**. Each guide or chapter gets a **menu depth**, chosen by judgement. Every entry at that depth becomes one page holding everything below it, and each entry above it is a page of its own.

**User decisions (2026-11-12/13):**

| decision | choice |
|---|---|
| Where | **EMS 10.5.1 only**; older EMS versions keep today's layout and are handled later |
| When | **Before go-live**, out with R2 (Thu 19 Nov) |
| Depth | Set **by judgement** per chapter, no numeric limit |
| Administration Tool command listing (120 commands, 11,698 words) | **One reference page**, a heading per command |
| C reference | **One page per C type** where a chapter is split, never one per function |
| Installation | **One page** (1,940 words, as today) |

**The EMS 10.5.1 layout:** 214 pages, against 159 today; median 518 words; none holding only some of a parent's children.

- **Installation:** whole guide, 1 page.
- **User Guide, by section (depth 2):**
  - Messages, Destinations, Running the EMS Server
  - Using the EMS Administration Tool (the command listing one page), REST Proxy
  - Authentication and Permissions, JAAS Authentication Modules, FTL Stores
  - Developing an EMS Client Application, Monitor Server Activity, Fault Tolerance, Routes
- **User Guide, by subsection (depth 3):** Configuration Files, giving one page per `tibemsd.conf` parameter group and per other configuration file.
- **User Guide, whole chapters:** all the rest (Overview, Getting Started, Extensible Security, JNDI, the four interoperation chapters, TLS, the conversion page, Appendices A–C).
- **C and COBOL Reference, one page per C type (depth 2):** Messages, Connection, Connection Factory, Session, Administration.
- **C and COBOL Reference, whole chapters:** the other chapters, each under 5,000 words.
- **Measured:** 5 pages pass 5,000 words, each one reference unit: the command listing, `tibemsMsg`, `tibemsConnectionFactory`, the REST configuration reference, and FTL Stores' "Configuring and Deploying". No page spans two source directories (R4.2 holds unchanged).

**Design**

| decision | choice | why |
|---|---|---|
| **Policy shape** | `config/reframe.yaml`, under the product: `depth:` entries `{guide: <title>, chapter: <title>?, depth: N, versions: [...]}`. An entry without `chapter` sets the whole guide (`depth: 1` = one page). Matched on TOC titles, exactly. | The plan is written in titles, and a reviewer reads titles. `versions:` scopes it like Phase 76's `keep_separate`. |
| **Packing** | A node with a depth entry is laid out by the depth rule. Everything else keeps R1 unchanged (other guides, chapters with no entry, other products). R1.1, R1.3 and R4.2 still apply; R1.2's cap does not apply inside a depth entry. | The rule is opt-in per chapter, so the rest of the corpus cannot move. |
| **Older versions** | Unchanged. A version-scoped entry folds into the policy only for the versions it names (`for_version`). The pinned reference layout is computed with the caller's policy (`_reference_layout`), so 10.4.x–10.5.0 still project onto 10.5.1 packed by R1. The layout cache key gains the depth entries, as it did for `keep_separate`. | User: older versions later. Monday's re-conversions for DOCOPS-343/349 must not regroup them. |
| **A wrong entry fails loudly** | An entry naming no TOC node is `REFRAME_DEPTH_UNMATCHED` (error). That version is not merged, and its last merge stays. | A typo must not silently fall back to R1. |
| **Currency** | The depth entries are part of the policy digest only when present, as with `keep_separate_in`. | Adding entries for 10.5.1 must not mark any other product stale. |

**Steps**

1. `reframe/policy.py`: parse `depth:`; fold version-scoped entries in `for_version`; digest only when present. Tests: digest unchanged without entries; another version unaffected.
2. `reframe/packer.py`: `pack_by_depth` inside `pack`, with R1 for everything outside the entries. Tests:
   - whole chapter; by section; by subsection;
   - the command listing kept whole at depth 2;
   - an unmatched entry raises the finding;
   - a page spanning two directories still splits per R4.2.
3. `reframe/driver.py`: the layout cache key; `REFRAME_DEPTH_UNMATCHED` in the register (§7.5 row and count). Test: 10.4.4 pinned to 10.5.1 keeps its R1 layout when 10.5.1 has depth entries.
4. `config/reframe.yaml`: EMS's `depth:` entries for 10.5.1, as listed above.
5. Docs: `REFRAME-REQUIREMENTS.md` (R1 amendment: depth entries), `design.md`, `user-guide.md` (how to write a `depth:` entry).
6. **Apply to EMS 10.5.1:**
   - reframe 10.5.1;
   - compare against the 214-page plan;
   - `validate`: no new error;
   - check that `301.yml`, `csh.yml` and `redirects.yml` are rebuilt and every old URL has a row;
   - sync to `content-fix` as **one commit** (about 400 files);
   - out with R2, then `verify` on staging in Batch 4.

*Exit: EMS 10.5.1 published in the new layout and verified on staging; every other version's merged tree byte-identical to before; the suite and `ruff` pass.*

**As built (2026-11-13, steps 1–5; branch `feat/phase78-depth`).**

- **Policy.** `ReframePolicy.depth` (unscoped) and `depth_in` (scoped), `(guide, chapter, depth)` triples read from the product block only. `for_version` folds the scoped ones in, as Phase 76 does for `keep_separate_in`; both drop out of the digest when empty, so no existing key moves. An entry with no guide, a depth below 1 or an empty `versions:` is dropped.
- **Packer.** `pack(..., depth=)`; `depth_nodes` resolves entries to TOC nodes on exact titles. A named node goes to `_by_depth`: depth 1 = the whole subtree through `_collect` with no cap; deeper = the node alone, each child at one less (a child's own entry wins). `_collect` refuses a subtree containing a named node, so no ancestor swallows it, and R1's sibling loop never runs a named chapter together with its neighbours. A subtree spanning two directories, or holding a `keep_separate` topic, goes one level deeper (R4.2, 20e).
- **Driver.** `REFRAME_DEPTH_UNMATCHED` (error) before layout: the version fails and its last merge stays. The reference-layout cache key gains `policy.depth`.
- **Config.** 44 entries for EMS 10.5.1: Installation whole; 12 User Guide chapters at depth 2, Configuration Files at 3, the other 13 whole; 5 C chapters at 2, the other 12 whole. Two titles carry odd characters and are escaped in YAML: `REST\u00a0Proxy`, `XA\u2014External Transaction Manager`. All 44 match the converted 10.5.1 TOC; none apply to another version.
- **Measured (read-only, in-process, and a standalone run into `C:/tmp`):** EMS 10.5.1 **217 pages** (159 today): Installation 1, User Guide 150, C and COBOL Reference 61, five other top-level pages. Every chapter's count equals `levels.py`'s prototype at the chosen depth; the plan's ~149 and ~60 leave out the two guides' own landing pages (114 and 49 words, pages today too), and the remaining one-page gap to 214 is among the top-level pages, not in any chapter. Median 516 words. Five pages over 5,000: command listing 11,698, `tibemsMsg` 7,851, FTL Stores' "Configuring and Deploying" 6,439, `tibemsConnectionFactory` 5,590, REST configuration reference 5,013. No page spans two directories; no R4.2 split happened. The standalone merge passed its self-check; 46 rows of 10.5.1's `rename-map.csv` no longer lead a page (their URLs need redirect rows at apply time).
- **10.4.4 unchanged:** its projected layout (158 pages, every topic, level and name) and its policy key are identical to the current code's.

---

### Phase 77: Every Published Version Verified, Its Issues Logged, Fixes Later — **Built 2026-11-11; logging and waves pending; DOCOPS-338**

**Why.** The user, 2026-11-11: verify every published product, keep count of how many are
verified and how many are left, log what is found in Jira and report it. Problems are
**not fixed as they are found**: they are logged, and fixed later in their own phases.

**Measured 2026-11-11** (`versions.csv`): 821 published versions have a verify status.
TIBCO 583 (578 `not-verified`, 24 families; BW plug-ins 253, BusinessConnect 44,
Foresight 39, Streaming 29), ibi 200 (198 `stale` after re-publishing), Spotfire 38.

**User decisions (2026-11-11):** Jira holds **one sub-task per kind of problem**, listing
the products and versions it hits, with a dated note after each wave. A version whose
every problem is logged but not fixed reads **`logged`**, a new status. Order: **TIBCO
by family, newest version of each product first**, then ibi (re-run, stale), then Spotfire.

| decision | choice | why |
|---|---|---|
| **What "logged" is** | A new triage decision `logged`, `ticket` required: we know it, it is in Jira, it is to be fixed later. Outcome order: `lost` (an unlogged error) > `issues` (unlogged warnings) > `logged` (every finding triaged, at least one `logged`) > `explained` > `clean` | Keeps "still broken, fixed later" apart from "accepted" or "fixed elsewhere", so the count of what is left to fix is never hidden. Existing entries keep their decisions |
| **One Jira issue per kind** | A triage entry is the kind: its `code`, narrowed by `slug` / `path` when one code covers two different problems. Its `ticket` is the Jira sub-task. A new kind found in a wave is proposed as a sub-task (summary, products, versions, example), created after approval, then entered in the triage file as `logged` | The triage file already matches findings to decisions; making it the issue list keeps one source for "which Jira covers this finding" |
| **Logging needs no re-run** | `verify --retriage`: re-applies the current triage file to every version's latest stored findings (`state.db` `findings`, by run) and rewrites the statuses, `versions.csv`, the index and the issue list. No request is made | A wave can take hours of staging requests; logging its findings must not mean running it again |
| **The issue list** | `reports/verify/ISSUES.csv` and `.html`: one row per kind, from each version's latest run. Columns: kind (code + narrowing), Jira, decision, versions, families, findings, an example (version, page, message), first and last seen. Unlogged findings are grouped by code at the top, as the candidates for new Jira issues | What the report to Jira is written from, and what a fix phase starts from |
| **Progress** | `INDEX.html` opens with a table by BU and family: published, verified, left (`not-verified` + `stale`), and per outcome. `verify` prints the same totals for the wave's BU at the end | "How many verified, how many left" in one place, filterable in `versions.csv` as today |
| **A wave** | The user runs it (`!` command): `verify --target-dir ../tibco-docs-aem/ --bu tibco --family <family> --latest-only`, then the same with `--status not-verified` for the older versions. Streaming is left out until the AEM team answers. Then: the issue list is read; new kinds proposed for Jira; approved ones created and entered as `logged`; `--retriage`; a dated note on each Jira issue whose counts changed; a row in `docs/jira.md` "Verify waves" | One family per wave keeps a summary readable (Phase 58's rule); newest first covers what readers use most |
| **What is already found** | Logged as the first kinds, not fixed: broken anchor ids on 12 EMS pages (the fix planned above waits for a fix phase); the empty FTL page (AEM); heading link targets (`VERIFY_PUBLISHED_ANCHOR_DIFFERS`, AEM, sheet sent 2026-11-11); the shortened IBM i title; EMS SVG bytes; IBM i pictures | Same rule from the start |

**Steps**

1. `verify/triage.py`: the `logged` decision (ticket required). `verify/driver.py`: count
   logged findings apart; the outcome order above. `reporting/status.py`: `logged` passes
   through. Tests: each outcome; a logged error does not make `lost`.
2. `cli.verify --retriage`: latest run per version from `state.db`, re-triaged, statuses
   and reports rewritten, no fetcher. Test: a new `logged` entry turns `lost` into `logged`
   with no request.
3. `verify/report.py`: `ISSUES.csv`/`.html`; the progress table in `INDEX.html`; the
   end-of-wave totals. Tests: grouping by entry, unlogged by code, progress counts.
4. Docs: `user-guide.md` (the wave routine, `--retriage`, the two files), `design.md`
   (status order), `docs/jira.md` ("Verify waves" gains a Jira-issues column; an "Issue
   kinds" table: kind → Jira key).
5. Log the kinds already found (proposed to the user for Jira first), `--retriage`.
6. Waves, TIBCO family by family; then ibi; then Spotfire.

*Exit: every published version has a status other than `not-verified` or `stale`; every
finding of the latest runs is logged, explained or clean; each kind has a Jira issue with
its products and versions; the suite and `ruff` pass.*

**As built (2026-11-11, DOCOPS-338; steps 1–4).**

- `verify/triage.py`: the `logged` decision (ticket required, as `platform`), `decide` (the
  repair rule, shared) and `outcome`. `VersionResult.logged`. The stored `explained` count
  includes logged findings; the outcome tells them apart. `--status logged` selects them.
- `verify/issues.py` (new): `retriage`, `build`, `write`. A stored finding's path is turned
  back into the version-relative path triage matches on (`page_of`). The issue list covers
  versions whose result still stands: a `stale` version's findings are left out.
  `state.verify_findings`; `prune_findings` keeps each version's latest verify findings.
- `verify/report.py`: `progress` and `OUTCOMES`; `INDEX.html` opens with the progress table
  and links `ISSUES.html`. `cli.verify`: `--retriage` (no `--target-dir`, no fetcher), the
  issue list after every run, the progress table for the wave's BUs, `~` for `logged`.
- Tests: 6 in `test_verify.py`, 1 in `test_reporting_views.py`.
- **First `--retriage` (2026-11-11):** 0 statuses changed (4 triage entries). Progress:
  TIBCO 583 published, 5 verified, 578 left; ibi 200, 0 verified (all `stale`); Spotfire 38,
  3 verified. Issue list: 11 kinds, 10 not in Jira: TIBCO pilots (anchor ids differ 3
  versions; image broken 2; text diff 2; anchor missing 1; Streaming not served 1; 301 map
  missing 1; EMS text dropped / topic missing, local) and Spotfire Data Virtualization's three
  `lost` versions (TOC entries missing 10,510; moved 403).
- **Logged (2026-11-11):** DOCOPS-343–348 for the pilots' staging kinds, DOCOPS-271 for the
  missing `301.yml`; then, traced: EMS `users-guide/default.htm` (a real topic, "default"
  overflow policy) dropped by the Flare engine's stub rule, which skips every
  `default.htm` / `index.htm` wherever it sits, in EMS 10.4.0–10.5.1, DOCOPS-349; the
  REST Proxy "dropped" sentences were `verify` misreading `[ems.server_groups\[\]](…)`,
  **fixed before the waves** (user), DOCOPS-350: `text._LINK` lets link text hold escapes,
  1 test; `#Using` is a dead bookmark in the source, `source`. Left unlogged: Spotfire Data
  Virtualization (user: not now).
- **EMS wave (2026-11-11):** 7 of 66 versions are on staging; all `logged`. New: pages placed
  under a heading row (`page.md#anchor`) in `toc.yml` are dropped from the staging menu with
  the row, DOCOPS-351 (2,218 pages in 120 TIBCO versions sit so); the duplicated Appendix B
  rows of 10.4.0/10.4.1 pair crosswise, `accepted`.
- **FTL wave (2026-11-12):** 12 versions, all `lost`. Logged: escaped `\<` in headings
  shown as `\&lt;` with another id, DOCOPS-353 (AEM; 1,007 targets); FTL/eFTL 7.1.3
  `301.yml` with no page rows, DOCOPS-354; DOCOPS-351 again, some of those pages 404. Topics
  shared by several guides pair crosswise in the old TOC (`TOC_MOVED`, `accepted`); metric
  catalogs absent from the package and `#Assign` / `#Manually` dead bookmarks, `source`.
- **Fixed before the next wave (user), DOCOPS-352:** where staging leaves pages out of the
  menu, `toc.by_title` pairs the rest by position and a page was compared with another
  (FTL 7.1.0 Transport Bridge against "IPv4 and IPv6": 144 sentences, 11 images, 8 heading
  targets, all false). `published._page` now compares the served `h1#topic-title` with the
  page's own title (front matter `title:`, else `# `), one inside the other counting as the
  same (`same_title`: WebWorks serves "Appendix B Error Messages"); a page the menu points
  at its own address (`own_url`: its repo path under the version) is trusted whatever its
  title. On a mismatch the own address is tried, else the page is `unmatched` (its menu
  finding stands, nothing else). Measured on the cached pages of the 30 versions verified:
  2,139 pages, 39 mismatched (FTL 37, EMS 10.4.0 2), every one a real slip; no other. 1 test.
  FTL re-run (2026-11-12): 8 of 12 `logged`; 4 still `lost` on 22 targets of pages that
  share a title across guides ("Key-Value Maps" in Administration and Development), which
  the menu swapped and the title check cannot see. A title two page rows share is now read
  at the page's own address first, the menu's address the fallback. 1 test.
- **Scribe, BusinessEvents, Cloud wave (2026-11-12):** 8 versions; Cloud 4 of 5 `logged`/`clean`.
  Logged: pages served nearly empty (Scribe Tools, BE Domain Object Override) widen DOCOPS-344;
  text in angle brackets written unescaped, gone when shown, DOCOPS-360; links to headings
  with code written as dashes, DOCOPS-362; anchors the converter did not keep (figure, GUID
  bookmarks, headings with a code suffix), DOCOPS-363; BE pages under heading rows,
  DOCOPS-351. Accepted: Scribe pages listed under several parents (shown once on staging).
  **Fixed before the next wave, DOCOPS-361:** link targets and addresses with balanced
  brackets (`#GetChannels()`, MSDN `(v=vs.110)`) were cut at the first `)`, in
  `anchors._LINK` and `text._LINK`; and a target matching a served id in another case
  (`getchannels()`) is `differs`, not `missing`: a fragment is case-sensitive. 2 tests.

---

### Phase 76: A Topic's Own Heading Is Its Title, at Any Level — **Built 2026-11-09; runs pending; DOCOPS-336**

**Why.** Reported on TIBCO Activation Service 1.1.0 (*Activation Setup*): `# Step 1: Planning
for Activation` followed by `## Step 1: Planning for Activation`, and `###` → `#####` under
Step 2. `pages.shift_headings` (R2.1) takes a topic's first `#` as its title; a topic with no
`#` gets a heading synthesized from its TOC title, and every existing heading is moved by
`level - 1` as if it had been an H1's sub-heading. These topics start at `##`/`###`, so the
title appears twice and the levels below it skip.

**Measured (2026-11-09, read-only, `C:/tmp/reframe-audit/dup_exact.py`):** a heading followed
directly by a deeper heading with the same text on **6,414 of 175,793** reframed pages, in **42
products** — 8,303 pairs, 4,118 also skipping a level. ibi WebFOCUS Reporting Server 4,742,
WebFOCUS Client 494, Foresight Instream 248, Foresight Transaction Insight 219, Data
Virtualization 161, the other 37 products 550.

The same report asked why Steps 1–3 share one page and Steps 4–5 another. That is R1 as
written (Phase 28: *Activation Setup*'s subtree, ~3,770 words, is over `max_words` 3,000, so
its children group into runs of whole consecutive sibling subtrees). The user's answer:
split this product's steps with `keep_separate`, keep R1, and record the stricter rule
(siblings never share a page) and a higher cap in `open-issues.md` for later.

#### Decisions

| decision | choice | why |
|---|---|---|
| **A topic with no `#`** | Its **shallowest** heading level is the base. A heading that opens the topic at that level *is* the title when it is the only one there **or reads the same as the TOC title** (case and punctuation aside): moved to `level`, nothing synthesized. Its own section moves by `level - base`; later same-level sections by `level + 1 - base` | The source's own first heading is the title the writer wrote; the H1 path already prefers it over the TOC title. The title-match half was added after the pilot: without it 21 + 21 + 1 duplicates remained (an opening section that is the title, followed by sibling sections) |
| **A topic whose first heading is deeper than a later one, or that has no heading** | Synthesize from the TOC title as today, but shift the body by `level + 1 - base` | Keeps the title and removes the skipped level; measured in step 1 before relying on it |
| **Heading text differs from the TOC title** (`… (for Remote Activation)`) | The body's text wins, as it does for an H1 | Anchors follow the heading text (Phase 29); `toc.yml`, redirects and links are re-derived from it in the same run. Step 1 counts anchors that change |
| **Currency** | `_ALGORITHM` 7 → 8 | Without it a merged tree reads current while carrying the defect. `sync` does not gate on the policy key (only on the conversion build), so publishing is not blocked; and 310 of 329 merged versions are already on an older key, so the no-regrouping rule below already governs re-runs |
| **Activation Service steps** | `keep_separate` for this product, **1.1.0 only** (a `{path, versions}` entry, new here): Steps 1, 3, 5 (`planning-for-license-activation.md`, `generating-licenses.md`, `upgrading-your-tibco-products.md`). Steps 2 and 4 are then whole subtrees between separated units, so each lands on its own page *with* its children | Listing Step 2 or 4 would also split their children (a separated unit stops its subtree collapsing). 1.0.0 numbers its steps differently and is laid out on 1.1.0's pin, so an unscoped split moved its Step 1 sub-topics to a page named `step-2-deploying-…` and left its Steps 3–4 together. User chose (2026-11-09) to split 1.1.0 only |
| **Scoped `keep_separate`** | `ReframePolicy.keep_separate_in`, folded in by `for_version` before layout, currency key and pinned reference; the reference cache keys on the effective list | Without the fold, the reference version's split is projected onto every version. A version no entry names keeps the digest it would have had without them |
| **Published pages** | Activation Service 1.0.0/1.1.0 (synced 2026-11-05) is the one approved regrouping. Every other product: heading changes only; a re-run that splits, joins or renames a page is discarded (open issue, 5 Nov) | User decision 2026-11-05 and 2026-11-09 |

#### Steps

1. **Measure first, on a copy.** Build the change, re-run three products into scratch
   (`--input/--output`): Activation Service 1.1.0, one ibi WebFOCUS Reporting Server version,
   Foresight Instream. Report: duplicate pairs before/after (expect 0), skipped levels, page
   list identical to the published tree, anchors changed, and how many topics hit the
   "first heading not the shallowest" case. Stop and report if the page list moves.
2. `shift_headings` change; tests: `##`-first topic, `###`-first topic, deeper-first-then-
   shallower topic, no heading at all, H1 topic unchanged, word conservation (§6) still exact.
   `_ALGORITHM` 8.
3. `keep_separate` for `tibco-activation-service` in `config/reframe.yaml`; re-run both
   versions into scratch; check Activation Setup becomes 6 pages in 1.1.0 (parent + 5 steps).

**Built (2026-11-09).** `pages.own_heading` (shared with `driver._Source.headings`, so anchors
are predicted from the same rule), `shift_headings` offsets, `_ALGORITHM` 8, scoped
`keep_separate`. 9 new tests; full suite 2,458 passed, 1 failed — the same
`test_shipped_scope_lists_the_ebx_and_spotfire_products` failure recorded under Phase 75.
Pilot into `C:/tmp/reframe-pilot` (copies of the published trees, `--input/--output --force`):

| version | pages before → after | pages with a doubled heading | anchors changed |
|---|---:|---:|---:|
| Activation Service 1.1.0 | 17 → 20 (Steps 2, 3, 5 new; none removed) | 7 → 0 | 1 |
| Activation Service 1.0.0 | 16 → 16 | 7 → 0 | 3 |
| Foresight Instream 9.4.0 | 1,045 → 1,045 | 61 → 1 | 26 |
| WebFOCUS Reporting Server 9.3.8 | 3,020 → 3,020 | 505 → 1 | 7 new, 1 gone |

No page split, joined or renamed outside the approved Activation Service split. Every changed
anchor is a topic whose own heading words differ from its TOC row (e.g. Instream's "Copy the
guideline from EDISIM to Instream"); `toc.yml`, redirects and links follow it. The two
remaining duplicates are a source topic repeating its own heading one level down.
4. Docs: R2.1 as-built note in `REFRAME-REQUIREMENTS.md`, user guide if the heading rule is
   described there; open-issues entry (stricter grouping rule, higher cap). Commit.
5. **Runs (the user's, as `!` commands):** Activation Service, then the 42 products one at a
   time, each compared with the published pages before sync; ibi into `content-fix`.
   Re-measure with the audit script after each family. DOCOPS-336 dated notes; Done when all
   42 read 0.
6. **Products whose repo has moved past `reframed/` (added 2026-11-19, ibi DI/ISM first).**
   Since 16–18 Nov, `content-fix` carries fixes made in the repo only (R002 `&lt;`, help-menu
   titles without ™, `301.yml`, DOCOPS-374 case); `sync` would overwrite them. Measured on
   DI: 3–9 files per version differ between `reframed/` and the repo. So no `sync` for these:
   1. Copy the product's `reframed/` tree aside; user runs `reframe --product … --force`.
   2. `scratch/heading_patch.py old new repo` (read-only): page list must be identical (else
      restore the copy, stop); every `.md` hunk may change only heading and blank lines (else
      that file is listed, not patched); `toc.yml`/`301.yml`/`csh`/redirect changes (an
      anchor that moved) are listed, never applied. Prints doubled-title and skipped-level
      counts before/after per version.
   3. Same command with `--apply` on `content-fix`, all-or-nothing. Each heading change is
      placed only where its lines sit unedited in the repo (not `git merge-file`, which calls
      a removed title one line above an R002-fixed paragraph a conflict), and the result may
      differ from the repo copy in heading and blank lines only, else nothing is written.
      `git diff` reviewed before commit.
   Built 2026-11-19; tested on a stop case for each guarantee. DI baseline (repo, before):
   skipped levels 21/22/22/22/0 and doubled titles 70/4/4/4/5 for 1.0.0/1.1.0/1.2.0/2.0.0/2.1.0;
   the extra skips are `unfiled/` pages with the same `#` then `###` shape.
   4. User commits and pushes `content-fix`; `wip` later by PR (ibi freeze).

**Not in this phase:** changing R1 (stricter sibling rule) or `max_words` — recorded in
`open-issues.md` for a later decision.

---

### Phase 75: A Report Without Dates Keeps the Catalog's Retirement Dates — **Done 2026-11-06; DOCOPS-333**

**Why.** Support's 2026-11-05 end-of-support report has no `Retirement Date` column (the
2026-10-09 one had). `_read_eos_report` reads a missing column as "no date", so the
2026-11-05 catalog fetch blanked `retirement_date` on 2,180 versions. Statuses were applied
correctly (4 report rows added, 0 changed; SAP Solutions plug-in 8.6.0 newly retired), so
conversion is unaffected; only the dates were lost. The fetch is held uncommitted
(baseline e9498e1, backup `cache/backups/catalog-2026-11-05/`).

#### Decisions

| decision | choice | why |
|---|---|---|
| **A report with no date column** | A version the report lists keeps the `retirement_date` already in the catalog; status and source are still taken from the report | A missing column says nothing about the date. The user chose this over blank dates or waiting for a re-export |
| **A report with the column** | Unchanged: the report's date is written, blank included | A blank cell in a dated report is the report's answer |
| **A version the report no longer lists** | Unchanged: reset to `unknown` with no date | §3.11's reset rule; a kept date without a status would mislead |
| **Visibility** | New warning `EOS_REPORT_NO_DATES` once per `catalog fetch` / `catalog eos`, naming the report | The report changing shape is the finding; a silent fallback is how this was missed |
| **The 4 newly listed versions** | No date | Nothing to keep; filled when a dated report arrives |

#### Steps

1. `EosReport.has_dates`, set from the CSV header; `_resolve_release_status` keeps the row's
   date when it is false. Register and emit `EOS_REPORT_NO_DATES`.
2. Tests: no-date report keeps the date; dated report overwrites it; an unlisted version
   still resets.
3. Repair today's fetch without re-crawling: copy `retirement_date` back from e9498e1 for
   rows still sourced `eos_report` (not in the hand-edit record, so not pinned `manual`),
   then `catalog eos`; expect no further change. Diff against e9498e1 should show only the
   17 new versions, the 4 report rows, and gaps filled (44 ZIP links, 16 release dates).
4. Docs (architecture §3.11, user guide), commit, DOCOPS-333 note → Done.

**Result (2026-11-06).** Built and applied. 2,180 dates restored; `catalog eos` kept them and
warned `EOS_REPORT_NO_DATES` once. Against e9498e1 the catalog differs only by 17 new versions,
1 new product (`tibco-graphical-activespaces`), 44 ZIP links and 16 release dates filled, and
the 4 report rows. Retired-and-eligible 70 -> 71; the shipped-report guard re-baselined from
115, where it had stood since 2026-10-09 (the other 45 left through hand eligibility and
scope edits, no status change). Not fixed here: `test_shipped_scope_lists_the_ebx_and_spotfire_products`
already failed before this phase (130 scope rules, test expects 129).

---

### Phase 74: The Automatic Layout Pin Is Chosen Per Engine — **Done 2026-11-05; DOCOPS-332**

**Why.** Since Phase 42, a multi-version product with no `pin_layout_to` in `reframe.yaml`
lays out every version against the newest converted one (`Reframer._policy`). When that
version is Flare and an older one is DITA, the two share no topic paths. `project` then
treats every topic as new and packs it as a flat run by word count, ignoring the TOC
subtrees `pack` would respect.

Found on BW PDF plug-in 6.2.2 (DOCOPS-331, 2026-11-05). It was published 2026-10-14 with
11 pages; 6.2.3 (Flare) was converted 2026-10-21. A forced rebuild gave 8 pages, cut
mid-section, with 53 redirect targets moved. The user kept the published version.
Laid out on its own, 6.2.2 reproduces the published pages, `toc.yml` and `redirects.yml`
exactly (probe, `C:\tmp\pdfprobe`).

**Measured 2026-11-05.** 144 products have two or more eligible Flare or DITA versions; 34
of them mix the two engines, none with a hand pin. Most are BW plug-ins and Flogo
connectors.

#### Decisions

| decision | choice | why |
|---|---|---|
| **The automatic pin** | Chosen **per engine**: the newest converted eligible version of the same engine (else the newest eligible of it). A version alone in its engine is its own pin and is packed on its own | Projection only keeps boundaries when the versions share topic paths, which is a same-engine property |
| **Hand pins** | Unchanged: `pin_layout_to` in `reframe.yaml` applies to every version, whatever its engine | A writer's pin is an instruction, as Phase 42 says |
| **The note** | `REFRAME_LAYOUT_UNPINNED` names the pin per engine | So a writer can still freeze it |
| **Already published** | No republish in this phase. The other 33 mixed products are checked read-only (rebuild into a scratch folder, compare the page list with the published one) and reported | A layout that went live flat may now have readers; moving it back is the user's call |

#### Steps

1. `Reframer`: per-engine automatic pins; `pin_for(product, version)` used by the layout,
   the failure message, the note and the `--dry-run` "Pinned" column.
2. Tests: a mixed product's DITA version packs on its own and its Flare versions still
   project; a hand pin still wins.
3. Rebuild PDF 6.2.2, confirm it matches the published tree, re-sync (no change expected);
   drop the "don't sync PDF 6.2.2" rule.
4. Read-only check of the other 33 products; report.

**Result (2026-11-05).** Built (a0952c0). PDF 6.2.2 rebuilt to its published pages; its map
pushed (bw-plugin 62d5e854). Of 55 versions whose pin changes, 3 rebuild to their published
pages, 7 products have nothing converted, and 45 DITA versions (26 products) differ, but the old
rule does not reproduce them either: they were published by older merge logic. No merged
version becomes out of date through this change. Open for the user: 310 of 329 auto-pinned
merged versions already carry an older policy key, so a plain `reframe` would re-merge them.

### Phase 72: `301.yml` in AEM's New Shape — `"old": "new"`, Per Version, Assets Included — **Built 2026-11-04; pilot done, rollout pending; DOCOPS-324**

**Why.** The AEM team changed what they read (relayed by the user, 2026-11-04):

1. **Shape.** One `"old": "new"` line per redirect, like `csh.yml`, instead of a list of
   `from` / `to` / `status: 301` entries. Paths keep today's structure (Phase 68,
   repo-rooted `.md`).
2. **Per version only.** The product-level `301.yml`, assembled by `sync` from the version
   folders, has grown too large and is no longer wanted.
3. **Assets too.** Old URLs of PDFs, `.txt` and other documents get rows in the same
   version's `301.yml`. Their new side is a DAM path:
   `/content/dam/<bu>/<country>/<language>/<product-slug>/<doc-class>/<version>/<file>`.
   For example, `/content/dam/ibi/us/en/ibi-focus/user-guides/9-3-2/IBI_focus_9.3.2_compatibility_all_active_products.pdf`.
   Spotfire and TIBCO use `/content/dam/spotfire/…` and `/content/dam/tibco/…`.

**Measured 2026-11-04.**

- Published assets across both repo trees, as git-tracked files in `user-guides`,
  `release-information` and `reference-documents`: **5,611 PDF, 1,461 `.txt`**, 10 `.xlsx`,
  3 `.xls`, 1 `.docx`.
- The Coveo sitemap lists assets: 2,707 `.pdf` and 650 `.txt` in the first 401 cached files.
  It gives the old URL exactly. FOCUS 9.3.2's sample is listed as
  `https://docs.tibco.com/pub/focus/9.3.2/doc/pdf/IBI_focus_9.3.2_compatibility_all_active_products.pdf`.
- Published versions by BU: tibco 561, ibi 200, spotfire 38.

#### Decisions

| decision | choice | why |
|---|---|---|
| **The published shape** (user, 2026-11-04) | `"<full old URL>": "<new path>"`, one per line, quoted, sorted, under a short comment header as `csh.yml` has. The old side is the **full docs.tibco.com URL**. The new side keeps the **section anchor** (`page.md#section`) | The full URL is what readers bookmarked; the anchor lands them on the merged section, as today |
| **Where the change is made** | Only in what `sync` **publishes** (`rooted.origins_text`, which already rewrites every published `301.yml`). The `301.yml` in `output/` and `reframed/` keeps its list shape | The local file feeds reframe, `verify` and validate. Changing the published form alone touches one writer, not five |
| **No product-level `301.yml`** | `sync` stops writing it (`_write_origin_map`) and removes the one it wrote before, per product it syncs | AEM's request. Each version's file stands alone |
| **Asset rows** | For each document `sync` places in a doc-class folder, the old URL is the sitemap entry with the same file name in that version's page list (`origins.page_list`). The new side is the DAM path from the catalog `bu`, the folder's locale (`en-us` → `us/en`, `de-de` → `de/de`, `ja-jp` → `jp/ja`; user, 2026-11-04), the product slug, doc-class, version segment and file name. A document with no sitemap entry gets no row and is counted | The sitemap is the only source that does not guess; the file name is unique within a version's folder |
| **Which file holds the asset rows** | The version's `online-help/<version>/301.yml`, with the page rows | AEM's "the same `301.yml` for that version" |
| **PDF-only versions** (about 170) | **Held** (user, 2026-11-04: ask the AEM team where they read it). No asset rows written for them until answered | They have no `online-help` folder |
| **Readers** | One reader, `origins.read`, accepts both shapes. It is used by `verify` (Phase 60's redirect check and the live sample), `validate` (`artifacts.py`) and `rooted` | Published and local files differ in shape from now on; every reader has to take both |
| **Out of scope** | API reference trees in `-resources`; pictures inside help pages; TIBCO's 96 versions with no map (Phase 73: the DOCOPS-322 patterns, then per-version `drop_segments`) | Not asked for, or their own piece of work |

#### Steps

1. `origins.py`: `read()` for both shapes; the DAM path builder; asset rows from a version's
   placed documents and its sitemap page list.
2. `sync/rooted.py` + `sync/distributor.py`: publish `301.yml` in the new shape with the asset
   rows; stop the product-level map and remove a previous one; count assets without a row.
3. Readers: `verify/redirects.py`, `verify/live.py`, `validation/artifacts.py` through
   `origins.read`.
4. Tests:
   - the new shape round-trips;
   - a FOCUS-like version gets its PDF row with the DAM path;
   - a `de-de` folder gives `de/de`;
   - a document absent from the sitemap gets no row and is counted;
   - the product-level file is removed;
   - Phase 60's checks pass on the new shape.
5. Pilot: FOCUS 9.3.2 (`sync` as a `!` command), then `validate` and `verify`. Review the
   `301.yml` with the user before a wider run.
6. Rollout, the user's runs, family by family, on `content-fix`. It rewrites every
   published `301.yml` and deletes every product-level one.
7. Docs: `architecture.md` (the redirect artifact), `user-guide.md`, this entry's As built.

*Exit: FOCUS 9.3.2's `301.yml` has page and asset rows in the new shape and no
product-level file remains; Phase 60's check passes on it; the suite and `ruff` pass. Jira:
DOCOPS-324 under DOCOPS-96.*

#### As built (2026-11-04 to 05, approved 2026-11-04)

- **Steps 1–4 done** (`b6d5cc1`):
  - `origins.pairs` / `read_pairs` read both shapes; `dam_path`, `is_asset_target` and
    `asset_pairs` are the asset side.
  - `rooted.origins_text` publishes the sorted `"old": "new"` lines, assets included. A
    version with no row publishes no file; one with assets but no page map publishes the
    assets alone.
  - `distributor._asset_rows` uses the same router and de-duplication as `sync_documents`.
    It works on the primary locale only and records `SYNC_ASSET_UNMAPPED` (new, a note).
  - `_write_origin_map` now removes the doc-class file (`SyncStats.maps_removed`).
  - `verify/redirects` reads the version's file only. `_assets` checks every asset row
    against the published document and keeps it out of the page sample.
    `VERIFY_REDIRECT_MAP_INCOMPLETE` is retired, so the register stays at 137.
- **Tests:** the product-level tests are replaced; there are new ones for the shape, asset rows,
  removal and the asset check. Suite: **2,439 passed**, excluding the 2 catalog-count tests
  that already failed. `ruff` is clean on `src`.
- **Pilot, FOCUS 9.3.2** (`sync` by the user, 2026-11-05):
  - Only two files changed: `online-help/9-3-2/301.yml` was rewritten, and the product-level
    `online-help/301.yml` was deleted.
  - 1,902 rows. 1,882 are page rows, **identical to the old file's** apart from the shape.
    20 are asset rows; 20 of the version's 21 documents have one. `IBI_focus_9.3.2_license.pdf`
    is not in the sitemap.
  - The user's sample is exact:
    `…/doc/pdf/IBI_focus_9.3.2_compatibility_all_active_products.pdf` →
    `/content/dam/ibi/us/en/ibi-focus/user-guides/9-3-2/IBI_focus_9.3.2_compatibility_all_active_products.pdf`.
  - `validate`: 0 errors, with the same warnings before and after (598 `ANCHOR_MISSING`,
    already there).
  - The redirect check (`scratch/verify_toc_probe.py --target`, recording nothing) passes:
    10 of the 1,882 page rows sampled, no asset row unpublished.
- **Rollout size** (git-tracked, 2026-11-05):
  - ibi: 121 version maps to rewrite, 20 product-level maps to delete.
  - TIBCO: 385 version maps to rewrite, 146 product-level maps to delete.
- **Left:** the rollout, family by family; asset rows for PDF-only versions, which wait for AEM
  to say where their file lives.
- **Rollout, ibi** (2026-11-05; agents ran the `sync`, `scratch/check_301_rollout.py`, the
  commit and the push, one family at a time):

  | family | maps | asset rows | product maps removed | commit |
  |---|---|---|---|---|
  | wf-reporting-server | 9 | 120 | 1 | 5b7e7bbf |
  | di-ism | 11 | 121 | 4 | e19811a |
  | focus | 8 (+9.3.2 pilot) | 149 | 0 (pilot) | 4a339894 |
  | container-editions | 22 | 85 | 2 | e115cb2 |
  | webfocus | 43 + 2 new | 393 | 6 | d71782d0 |
  | loc webfocus (de, es, fr, ja) | 22 | — | 5 | 513f8fe3 |
  | loc wf-reporting-server (ja) | 5 | — | 1 | ea7db48 |

  **ibi done (2026-11-05).** On the remote: 0 product-level maps; 123 version maps, all in the
  new shape. The 2 new WebFOCUS maps (App Studio 9.3.8, DSML Services 9.3.8) hold document
  rows only.
  - **A crash, fixed mid-rollout** (`0cc3c99`): a version gaining a `301.yml` its published
    folder lacked raised `KeyError` in `_compare`. A regression test now covers it.
  - **The translated repos had never been re-synced since Phase 68.** Their `301.yml` and
    `csh.yml` still used version-relative paths. The check now compares in the rooted form
    (every row was the same page). The user chose, 2026-11-05, to commit the 20 `csh.yml`
    roots with the maps: same IDs to the same pages. Help IDs into `unfiled/` pages were
    dropped by Phase 68's rule (ja-jp RS 9.3.0: 99, 9.3.8: 155; WebFOCUS Client 9.3.0: 8).

- **Found in the rollout: `sync` deletes files added by hand to a version folder.** The
  container-editions re-sync re-copied WFCE 9.3.7 and 9.3.8 and removed 4 `*-pdf-toc.yml`
  files the user had committed by hand (`059c327`, 2026-10-26, a split-PDF test). Restored
  and kept (user, 2026-11-05); only the `301.yml` changes were committed. The next re-copy of
  those versions removes them again, so a way to keep hand-added files is **to be planned**.
  The check script now reads content changes (`git diff`), not `git status`, which also listed
  180 files rewritten byte for byte (a `core.autocrlf` artefact).

---

### Phase 70: DocBook Keeps Nested Sections in the TOC — **Done 2026-11-02; DOCOPS-317**

**Why.** Phase 58's new DocBook old-TOC reader found, on its first trial (TIBCO Streaming
11.1.3), **101 menu entries that the old site showed and `toc.yml` does not**. Every one is a
third-level section. For example, the old site lists "Linux systemd Support" and "Windows
Service Support" under "Operating System Service Management" in `admin/platform-specific`.
The published page has both headings and their markers. Only the menu entries are gone.

**Cause** (`engines/docbook._toc_node`). The children of an entry are built first. Then an
entry whose page is already placed (a "second sighting") that names a section of it returns
`NavNode(label, document, anchor)` **without the children it just built**. A section entry
is always a second sighting, because its page was placed by the entry above it. So
everything nested under a section is dropped, and no finding says so.

#### Decisions

| decision | choice | why |
|---|---|---|
| **The fix** | The second-sighting section node keeps its `children`, exactly as a first sighting does. Nothing else in the walk changes: the `filed` guard, the depth limit and the link graph stay as they are | A one-line cause. The guard exists to stop a part page's own TOC repeating the book's slice; nested entries are not that repeat |
| **Converter version** | `_CONVERTER_VERSION` 3 → 4, as every change to converter output is. `_restamp` keeps the other engines' trees current without re-converting them | Phase 34's rule. Only DocBook output changes |
| **Scope of the re-run** | The 8 published DocBook versions: TIBCO Streaming 11.1.0–11.1.3, 11.2.0, 11.2.1 and Spotfire Data Streams 11.1.0, 11.1.1. All 8 are unpacked on disk. Streaming is not merged (Phase 42's family block), so the run is `convert --force`, `sync`, `validate`, then `verify` | These are all the DocBook versions in the catalog |
| **Where it is published** | `en-us-tib-streaming-userdocs`, on `content-fix` (the TIBCO rule since 2026-10-30), after a fetch | As for every TIBCO fix |
| **Proof** | `verify` (the local half, with Phase 58's DocBook reader) shows no `VERIFY_TOC_ENTRY_MISSING` on the 8, against 101 on 11.1.3 today | The check that found it is the check that closes it |

#### Steps

1. `engines/docbook.py`: keep the children on the second-sighting section node. Bump
   `_CONVERTER_VERSION`.
2. Tests: a book TOC whose section entry nests two sub-sections keeps all three levels in
   `unit.nav`. A part page whose own `div.toc` repeats the book's slice still adds nothing.
3. Runs (the user, as `!` commands): `convert --force`, `sync` and `validate` for the 8
   versions, then `verify --skip-published` on them.
4. Publish: fetch, commit to `content-fix` in `en-us-tib-streaming-userdocs`, push.
5. Docs: this entry's *As built*; `architecture.md` §5.6.5 if it describes the walk.

*Exit: the 8 versions publish with the nested sections; `verify` reports no
`VERIFY_TOC_ENTRY_MISSING` on them; the suite and `ruff` pass. Jira: DOCOPS-317 under
DOCOPS-11.*

#### As built (2026-11-02, approved the same day)

- Steps 1–2 done. In `_toc_node`, the second-sighting section node is built with
  `children=children`. `_CONVERTER_VERSION` is 4.
- New test: `test_a_section_entry_keeps_the_sub_sections_nested_under_it`. It fails with the
  fix taken out. The part-page duplicate test still passes. Converter, DocBook and
  integration tests: 119 passed.
- `convert --dry-run` selects exactly the 8 versions (6 Streaming, 2 Spotfire Data Streams).
  `en-us-tib-streaming-userdocs` is on `content-fix`, clean and level with the remote
  (fetched 2026-11-02).
- **Runs (the user, 2026-11-02):** `convert --force`, `sync` and `validate` for both products.
  The re-sync changed 16 files: the 8 `toc.yml` (+236 lines each, +248 for 11.2.x) and the
  8 `apiguide/monitorapi.md`.
- **Verify** (`scratch/verify_toc_probe.py`, local, nothing recorded): **0
  `VERIFY_TOC_ENTRY_MISSING` on all 8** (101 on 11.1.3 before). 6 are clean. 11.1.1 of both
  products has 1 `VERIFY_TEXT_DROPPED` in `reference/javaproperties.md`, a misreading: the
  sentence is there, but a wrapped line inside a raw-HTML table starts "0) for tuple ids",
  and `markdown_text` strips it as a list marker. Left as a known limit.
- **Published:** only the 8 `toc.yml`, to `en-us-tib-streaming-userdocs` `content-fix`
  (`ecff12b`, fetched first). Exit met.
- **Not published: a note label the converter doubles.** The re-convert writes
  `> **Note:**` then the source's own `> **Notes:**` in `apiguide/monitorapi.md`. On 30
  October R001 (`callouts.fix_markdown`) made the source's own label the note's label (its
  run-in rule). `render` has no such rule, so any re-convert brings the double label back.
  The 8 changed `monitorapi.md` were left uncommitted, and the user restored them the same
  day. `output/` holds the doubled form, so the next sync of these products would publish
  it. Follow-up: Phase 71.

---

### Phase 71: The Converter Writes the Note Label R001 Does — **Done 2026-11-03; DOCOPS-318**

**Why.** Phase 70's re-convert wrote, in Streaming's `apiguide/monitorapi.md` (8 versions):

```
> **Note:**
> **Notes:**
```

The published page, after R001 (30 October), reads `> **Notes:**` alone. The two labelling
paths disagree:

- **`callouts.fix_markdown`** (R001, `fix-callouts`) turns `> [!NOTE]` into a label. When the
  first body line is an authored `**Word:**` whose word names an alert (`alert_for`, so
  `Notes`, `Remember`, `Fastpath`), that word *becomes* the label (the run-in rule).
- **`callouts.render`** (every engine, since Phase 56) always writes its own label first.
  DocBook passes a non-kind `h3.title` such as "Notes:" in as the first body line
  (`_admonition`, 96 corpus-wide by its own count), so it is labelled twice. Any engine
  whose body opens with such a label does the same.

So every published page R001 fixed this way **goes back to the doubled label on its next
re-convert and sync**. The local trees already hold it. A sample search (the Grep tool,
which skips git-ignored files, so the count is low) found 13 in ibi `output/` trees
(Container Editions, WebFOCUS de-de, FOCUS), as well as Streaming's 8. A full read-only count
over `output/` and `reframed/` was stopped on 2026-11-02 for lack of memory. Step 0
repeats it.

#### Decisions

| decision | choice | why |
|---|---|---|
| **One rule, in `render`** | When no `label` is passed and the body's first line is a run-in `**Word:**` (alone, or followed by text) whose word `alert_for` maps, that word is the label and the line leaves the body. This is `fix_markdown`'s rule, shared as one helper so the two cannot drift | The converter then writes what R001 publishes. A DocBook-only fix would leave the same gap in the other engines |
| **What stays a title** | A caption without a colon (`**Caution 2**`, `**Disclaimer**`), or with a colon but no alert word (`**Third-Party Software:**`), stays in the body as today | The same line `_RUN_IN` and `fix_markdown` draw. Numbered cautions must stay distinguishable |
| **The trees already converted** | `fix_markdown` also folds a `**Word:**` line that directly follows an existing `**Kind:**` label (the doubled form), so `fix-callouts` can repair `output/` and `reframed/` without a re-convert, as Phase 56 did | A re-convert of every affected version is far more work for the same text |
| **Converter version** | `_CONVERTER_VERSION` 4 → 5 | Phase 34's rule |
| **Published repos** | Expected to be unchanged: they already carry R001's form. `fix-callouts` runs over them too, and any change it makes is reviewed before a commit | Proves the converter, the local trees and the repos agree |

#### Steps

0. Measure (read-only, the user's run, or mine when memory allows): doubled labels in
   `output/` and `reframed/` by family, split into alert-word and title.
1. `transforms/callouts.py`: a shared run-in helper used by `render` and by `fix_markdown`'s
   marker branch; `fix_markdown` also folds the doubled form. Bump `_CONVERTER_VERSION`.
2. Tests:
   - `render` with a body opening `**Notes:**` gives one label `Notes`;
   - `**Caution 2**` and `**Third-Party Software:**` stay titles;
   - `fix_markdown` folds `> **Note:**` / `> **Notes:**` and is idempotent;
   - a DocBook note titled "Notes:" converts to `> **Notes:**`.
3. Runs (the user): `fix-callouts` over `output/` and `reframed/`, then over the published
   repos as a dry run. Expected: changes in the local trees, none in the repos.
4. Re-sync the 8 Streaming versions. `monitorapi.md` matches the published page, with no diff.

*Exit: no doubled label in `output/` or `reframed/`; a re-sync of Streaming changes nothing;
the suite and `ruff` pass. Jira: DOCOPS-318 under DOCOPS-11.*

#### As built (2026-11-02, approved the same day)

- **Steps 1–2 done.**
  - `callouts.run_in_label(line)` is the shared rule: an unquoted `**Word:**`, alone or
    with text, whose word `alert_for` maps.
  - `render` takes it as the label when no `label` is passed. An engine's own label still
    wins.
  - `fix_markdown` folds a run-in that directly follows a label it recognises, counted in
    the new `Fixed.folded`. `markers` is unchanged, so R001's census keeps its meaning.
    `fix-callouts` reports `markers + folded` as labels rewritten.
  - `_CONVERTER_VERSION` is 5.
- Step 0 (the full count) was not run: memory was short on 2026-11-02.
- **Tests:** 2 in `test_transforms.py` (render; fold, idempotent, a title kept) and 1 in
  `test_docbook.py` (a `Notes:` title becomes the label). The callouts, DocBook, DITA,
  WebWorks, Flare and repair tests: 495 passed. `ruff` is clean.
- **Checked on the real page:** `fix_markdown` on `output/` Streaming 11.1.3 and 11.2.1
  `apiguide/monitorapi.md` folds 1 label each and gives exactly the published file.
- **Runs (the user, 2026-11-03; my background runs were stopped twice for low memory):**
  `fix-callouts` dry run, then for real, over `output/` and `reframed/`; a dry run over both
  repo folders; `sync` of both Streaming products. The counts were printed in the user's
  terminal and are not recorded here.
- **Checked (read-only):**
  - The 8 Streaming `monitorapi.md` are **byte-identical** to their committed blobs
    (`hash-object --no-filters` = `HEAD:`), and `git diff` is empty. Git still lists them as
    modified: the blobs hold CRLF while `core.autocrlf=true`. Nothing to commit.
  - `fix_markdown` finds nothing left to fold in `output/` Streaming 11.1.3, Container Edition
    DSML 9.3.8 and FOCUS 9.3.8 `12rda91`, which held doubled labels before the run.
- Exit met. Phase 71 is done.
- **The published repos were not all clean** (the user's dry run, 2026-11-03: tibco 16 files,
  ibi 440). The split (`C:/tmp/repo_callout_split.py`, read-only) found **0 markers**: no R001
  leftovers. There were 90 doubled labels (`folded`) and 699 blank lines after a label, in 5
  repos converted before Phase 71 and never repaired.
  - TIBCO: Foresight 12 files (18 folded, 4 blanks), Scribe 4 (4 folded).
  - ibi: WebFOCUS 3 (3 folded), `loc-ibi-webfocus` 375 (65 folded, 615 blanks),
    `loc-ibi-wf-reporting-server` 62 (80 blanks).

  `fix-callouts` was run over those 5 (the user). All 456 changed files are exactly
  `fix_markdown(HEAD)` (`C:/tmp/check_fix_exact.py`), and nothing else changed. Committed and
  pushed on `content-fix` after a fetch: Foresight 0e80e0b, Scribe c6fcca1, WebFOCUS fed53feb,
  `loc` WebFOCUS 4221ba61, `loc` Reporting Server b9216cc.
- **Seen, not fixed:** some de-de WebFOCUS notes have an empty body, with their text published
  after the box as `## Hinweis: …`. Logged in `open-issues.md`.

---

## Carried-Forward Open Items

Technical items a finished phase recorded as *open, not fixed*. Product-level issues
live in [`open-issues.md`](open-issues.md), not here. The rows below are the findings
Phase 34 deferred at triage, each fragile but correct today; their full entries are in
`reports/review/`. Phase 34 closed the two older items (Phase 7's over-260 sync path,
Phase 21's stale merge). Closing an item means deleting its row.

| from | item | where |
|---|---|---|
| Phase 34 (R1–R3) | 14 fragile-but-correct items deferred at triage, theme M: R1-09, R1-10, R2-10, R2-12 – R2-18, R3-06, R3-09, R3-10, R3-13. Plus R2-09, a catalog check for the user (113 "unclassified" products already have a family typed in) | [reports/review/INDEX.md](../reports/review/INDEX.md) |
| Phase 34 (R4–R6) | 4 fragile-but-correct DITA/DocBook items deferred at triage, theme Z: R6-08, R6-10, R6-11, R6-13. Also deferred by decision: publishing non-English Flare builds to the `loc-` tree (Q, now planned as Phase 57), and converting a version that mixes two generators with both engines (T) | [reports/review/INDEX.md](../reports/review/INDEX.md) |
| Phase 34 (R7–R9) | 8 fragile-but-correct items deferred at triage, theme AI: R7-08, R7-10, R8-09, R8-10, R8-12, R9-06, R9-07, R9-08 | [reports/review/INDEX.md](../reports/review/INDEX.md) |
| Phase 34 (R10–R12) | 5 items deferred at triage, theme BF: R10-04 (all-archived products get no archives page), R10-07 (API link URL shape, unconfirmed), R10-08, R10-12, R11-10 | [reports/review/INDEX.md](../reports/review/INDEX.md) |
| flogo-connectors run, 2026-10-07 | `OUTPUT_COUNT_MISMATCH` false alarms: 43 Flare versions, 1 each. 9 are an unfilled What's New template (`WHATS_NEW_PLACEHOLDER`, not published by design), 34 Flare's sample `MicroContent/.../what-is-micro-content.htm` (a `GENERATED_DIRECTORIES` folder). Both are counted as converted documents but never written. Checked by diffing source topics against `output/` for HTTP 1.1.1, SNS 1.0.1, Kafka 1.3.1, VS Code 1.3.5 | run 629 |
| Phase 68 TIBCO run, 2026-10-30 | A merged link whose target contains parentheses (`Globalization-(G11n).md`) is not rewritten, so it points at the converted name: 5 links in Data Management (GDSN add-on 4.0.0, MDM 9.3.2/11.0.0/11.1.0). The pages' content is published | `scratch/tibco-validate-repos.log` |
| Phase 68 TIBCO run, 2026-10-30 | Broken links already on GitHub before the run, unchanged by it: iProcess Workspace (Windows) 550 into the unconverted `XPDLExtAttrSchemaDoc`, eFTL 7.1.0 6 to a Python API reference not in the package, ActiveAspects 4, OData for SAP S/4HANA 2, HIPAA Validator Desktop 9.2.0 1 image | `scratch/tibco-validate-repos.log` |
| Phase 34 (X1–X3) | 6 items deferred at triage, theme XJ: X1-09 (two sources for the docsite folder; 11 active rows disagree, needs the network to settle), X1-13, X1-14, X1-15, X1-16, X3-12 | [reports/review/INDEX.md](../reports/review/INDEX.md) |

---

## 7.5 The Findings Register (living)

*Phase 7 defined this table; it stays here, not in the archive, because every phase that adds a finding code adds its row, and `tests/unit/test_findings.py` fails when a registered code is missing from it. Code and CLI messages cite it as "planning.md §7.5".*

The concrete deliverable of §7.1: every deferred "report line" in the three documents, given a code. **A test asserts that every code emitted is registered and every registered code is reachable** — which is how a promise made in prose three phases earlier stops being able to quietly evaporate.

**Eight rows were added by Phase 5b** (marked ⁵ᵇ). They are the report lines `architecture.md` §5.1 asked for in prose and this table had not yet given a code; the reachability half of that test is what forced the last of them — `ALERT_LABEL_UNMAPPED` was unreachable against a closed callout vocabulary, and rather than delete the code the detection was widened to the open `div.note<Kind>` convention it was written for.

**Stage 6 netted two** (⁶ᶜ, ⁶ᵈ, ⁶ᵉ) — three added and `ARCHIVE_ALSO_LIVE` removed as unreachable once `sync/archives.py` was built and the condition turned out not to arise. **Phase 7b added seven** (⁷ᵇ), which is the largest single jump and not the register growing loosely: `validate` is the first command whose entire job is to raise findings, so its §7.4 and `design.md` §9.6 obligations had no codes for the plain reason that nothing had ever been written to emit them. **Phase 7c added none** (⁷ᶜ marks the row it *reached*, not a row it created) and took `NOT_YET_EMITTED` from two to **one**: `CSH_IDENTIFIER_DROPPED` fires, and only `DOC_REFERENCE_MISSING` is left, waiting on §10.7's class 2. A phase that closes a debt without opening one is the register working the way it was meant to. Four more followed one at a time — `CODE_LINK_FLATTENED` (⁸), `INDEX_UNLINKED` (¹⁰ᵇ), `WHATS_NEW_PLACEHOLDER` (¹¹ᵃ) and `OUTPUT_COUNT_MISMATCH` (¹³) — and the table grew past forty rows; it now carries every registered code, and a test counts them so this paragraph does not have to. The forty-second is `ZIP_URL_UNRESOLVED` (¹⁴ᵃ) — the register's **first `download` row**, in the phase that discovered the stage had never successfully run — and the forty-third `PUBLISHED_PATH_TOO_LONG` (¹⁵ᵈ), `sync`'s **first error**, added one phase later and deliberately at the opposite severity: the download code names a condition a user can fix with `--from-file`, and this one names a path nothing downstream can open. Three of those four were added to the code and not to this table, and the drift stood until Phase 13 came looking: `test_the_register_carries_every_row_of_7_5` pins the register's size against itself, which cannot see a missing row here. `test_the_published_table_carries_every_registered_code` now reads this file and asserts every registered code appears in it, so the next omission fails a test rather than waiting to be noticed.

| Code | Sev | Stage | Obligation | Specified in |
| :--- | :--- | :--- | :--- | :--- |
| `SCOPE_RULE_UNMATCHED` | warn | catalog | A `scope.yaml` rule matching no product | `design.md` §8.2.5 |
| `EOS_ALIAS_STALE` | warn | catalog | An alias naming a product the active report lacks | `design.md` §8.2 |
| `EOS_REPORT_NO_DATES`⁷⁵ | warn | catalog | The active report has no `Retirement Date` column; statuses applied, catalog dates kept | Phase 75 |
| `EOS_PRODUCT_EMPTIED` | warn | catalog | Retirement left a product with nothing to convert (11 products) | Phase 3.7 |
| `BATCH_NOT_ELIGIBLE` | warn | catalog | Tagged into a batch but not eligible | `design.md` §8.2.2 |
| `MIGRATE_SHEET_SLUG_UNMATCHED`²⁵ | warn | catalog | A migration-export slug matching no catalogued product (104 slugs, 410 rows, 91 marked migrate) | Phase 25 |
| `MIGRATE_ALIAS_STALE`²⁵ | warn | catalog | An alias naming a slug the active export lacks | Phase 25 |
| `MIGRATE_DECISION_CONFLICT`²⁵ | warn | catalog | `migrate_decision` disagrees with `convert_eligible` (376 versions; 458 on the first apply) | Phase 25 |
| `PUBLISH_NAME_MISSING` | warn | catalog | An in-scope product whose slug is over 50 characters has no `config/publish-names.yaml` entry, so AEM would serve it at a cut address | Phase 80 |
| `ZIP_URL_UNRESOLVED`¹⁴ᵃ | warn | download | No ZIP endpoint could be derived for an active version (7 of 35 sampled products); supply it with `--from-file` | Phase 14a |
| `PUBLISHED_PATH_TOO_LONG`¹⁵ᵈ | error | sync | A file's published path would exceed 260 characters; the tree is skipped rather than half-copied (API trees excepted since Phase 67) | Phase 15d |
| `PUBLISHED_PATH_LONG` | note | sync | An API reference published with paths over 260 characters, as shipped; count and longest | Phase 67 |
| `GIT_LONGPATHS_OFF` | warn | sync | Long API paths published into a git repository without `core.longpaths=true` | Phase 67 |
| `ZIP_CASE_DUPLICATE_SKIPPED`⁵² | note | extract | Two ZIP members differing only in letter case with the same CRC-32 and size; the second is not written. One package on 2026-10-14 (MFT z/Linux 8.1.0, a font) | Phase 52 |
| `CSH_SOURCE_EMPTY` | note | extract | CSH source present but empty — no `csh.yml` written | `architecture.md` §5.4.2 |
| `CSH_SOURCE_UNPARSED` | warn | extract | Source located but failed to parse; `_has_csh` still set | `design.md` §6.2 |
| `INVENTORY_PARTIAL`³⁴ | warn | extract | A directory in the extracted tree could not be read; the inventory columns are left blank, not the previous package's | Phase 34 (R3-04) |
| `ENGINE_UNKNOWN` | warn | convert | `auto`, or a named engine with no handler — skipped, not guessed | invariant 7 |
| `DOCSET_SKIPPED` | warn | convert | A file-named doc-set reaching the engine guard | `architecture.md` §5.2 |
| `NAV_NODE_DROPPED` | note | convert | A node with no page and no children — DITA's `lof`/`lot`/`ix` (first top-level node in 246 books), Flare's 7 childless headless nodes — or a Flare/WebWorks child that repeats its parent's page *and* bookmark exactly. A child pointing at a section of its parent's page is kept as `page.md#anchor` (Phase 34, R7-01) | Phase 5, Phase 34 |
| `OUTPUT_ROOT_MISSING`⁵ᵇ | warn | convert | Engine detected, no unit of work found — the 5 partial Flare outputs | `architecture.md` §5.1.1 |
| `CONTENT_MISSING`⁵ᵇ | warn | convert | A topic with no content container — reported, never guessed at | `architecture.md` §5.1.6 |
| `CONTENT_BODY_FALLBACK`³⁴ | note | convert | A Flare root whose skin writes no content container; its MadCap topics were converted from `<body>`, one row per root (10 Statistica roots, ~1,485 topics) | Phase 34 (R5-09) |
| `CONTENT_SOURCE_TOPIC` | note | convert | A Flare root shipping authored source topics: each converted from `<body>`, variables and conditions settled from the root's built topics, one row per root | Phase 41 |
| `TOC_UNREADABLE`³⁴ | warn | convert | A Flare root's `HelpSystem.xml` or declared TOC is missing or did not parse; or a WebWorks book's `files.js`, `toc.js`, `title.js` or `context.js` is present and unreadable, or (`files.js`/`toc.js`) yields no entries. Its topics are filed under Unfiled, or the book loses what that file named | Phase 34 (R5-12, R7-09) |
| `TOC_SUBPROJECT_UNPLACED`³⁴ | note | convert | A merged-project TOC node (`*.flprj`, 121 over 937 roots) marking where a sub-project's TOC goes; dropped, so the sub-guide loses its place in the parent's navigation | Phase 34 (R5-11) |
| `TOC_ORPHAN`⁵ᵇ | note | convert | Converted topics in no TOC entry, kept out of `toc.yml` and unmerged under `unfiled/` — 5.9% for Flare; left in an Unfiled node only when the version has no other TOC entry | `architecture.md` §5.1.4, Phase 43 |
| `ROOT_COPY_DROPPED` | note | convert | Unlisted pages of a secondary output root that copy a main guide's pages (a Flare target built from the whole project); dropped, their links, help ids and redirects pointed at the twin | `architecture.md` §5.1.4, Phase 54 |
| `TOPIC_LINK_DANGLING`⁵ᵇ | note | convert | A cross-reference to a topic this run did not produce; text kept, link dropped | `architecture.md` §5.1.3 |
| `ALERT_LABEL_UNMAPPED`⁵ᵇ | warn | convert | An admonition label outside the five kinds; rendered as NOTE | `transforms/callouts.py` |
| `ANCHOR_DROPPED`¹⁹ | warn | convert | A referenced anchor the engine kept and then did not emit; its links now dangle | `planning.md` Phase 19 |
| `LANDING_PAGE_EMPTY`⁵ᵇ | note | convert | A landing page with nothing past its hero — a stub was generated (4.5% measured) | `architecture.md` §5.1.5 |
| `TAIL_PAGE_MISSING`⁵ᵇ | warn | convert | No support or no legal page in the TOC — nothing is synthesized | `architecture.md` §5.1.5 |
| `ENGINE_ROOT_UNCONVERTED`³⁴ | warn | convert | A unit of work for a second convertible engine (a WebWorks book inside or beside a Flare root, as in BusinessConnect 7.4.0), in a version converted by another; not converted, one row per root naming the engine | Phase 34 (R4-02) |
| `LOCALIZED_TREE_SKIPPED`⁵ᵇ | note | convert | A localized subtree inside an English unit, not converted | `architecture.md` §5.1.9 |
| `LOCALIZED_ROOT_SKIPPED`³⁴ | warn | convert | An output root built for another locale (24 in the corpus: `ja`, `ja-jp`, `de-de`, `fr-fr`, `es-es`), not converted into this locale's tree; one row per root, naming its locale | Phase 34 (R5-01) |
| `LOCALIZED_UNTAGGED_ROOT_LEFT`⁵⁷ | note | convert | A localized run's root that names no language (`Release-Notes-93x`), left to the primary run; one row per version, naming the roots | Phase 57 |
| `LOCALIZED_SHARE_UNTRANSLATED`⁵⁷ | warn | convert | A localized version's pages whose body is identical to the English build's page of the same source name, counted with those that have no English counterpart; published as shipped (user, 2026-10-22). Also a count-0 row when the English version is not converted, so the share was not measured | Phase 57 |
| `LOCALIZED_IMAGE_BORROWED`⁵⁷ | note | convert | A file a localized build references but does not ship, copied from its English sibling root at the same path (user, 2026-10-22); one row per unit with the count | Phase 57 |
| `ASSET_ORPHANED` | note | convert | Unreferenced asset — 54.6% is normal for Flare | `architecture.md` §5.5.7 |
| `REFERENCE_UNRESOLVED` | **error** | convert | A reference producing neither link nor copy | invariant 13 |
| `ASSET_RENAMED_FOR_LENGTH`⁴⁹ | note | convert | An asset whose published path would pass 260 characters, copied under a shorter name in the same folder (cut, plus 8 hex digits of its source path); its link follows. One image in the corpus on 2026-10-09 | Phase 49 |
| `REFERENCE_PAGE_SEGMENT_DROPPED`⁴⁷ | note | convert | A reference naming a page as a folder (`a.htm/b.png`), resolved without that segment (Service Grid 3.4.3/3.4.4 only, 292 each) | Phase 47 |
| `CSH_UNRESOLVED` | warn | convert | Identifier matched no produced topic | Phase 6 contract |
| `CSH_AMBIGUOUS` | note | convert | Identifier claimed by 2+ doc-sets; first ordered doc-set wins | Phase 6 contract |
| `DOC_REFERENCE_MISSING` | warn | sync | Flare escape pointing at a document the ZIP never shipped (152) | `architecture.md` §5.5.8 |
| `VERSION_NOT_NUMERIC` | warn | sync | Non-numeric version string sorted last in `version.yml` (20 rows) | Phase 6 contract |
| `VERSION_UNDATED` | note | sync | Active version with no `release_date`; title loses its bracket (13) | Phase 6 contract |
| `METADATA_MISMATCH` | warn | convert | SuiteHelp `release-version` / `release-date` disagreeing with the catalog | Phase 6 contract |
| `DOCUMENT_UNREADABLE`⁶ᶜ | note | sync | PDF whose Info dictionary would not parse; titled from its filename | `design.md` §10.5 |
| `PUBLISH_BASE_URL_UNSET`⁶ᵈ | warn | sync | `api-references` placed with no `publish_base_url`; cross-tree links have no host | `architecture.md` §6.4 |
| `API_LINK_REWRITTEN`⁶ᵉ | note | convert | Link into an api-reference tree pointed at its published `-resources` URL | `design.md` §10.7 |
| `LINK_BROKEN` | **error** | validate | Relative link resolving to nothing | `design.md` §8.4 |
| `LINK_CASE_UNCOMMITTED`⁸³ | **error** | validate | A link, `toc.yml` or `301.yml` target on disk in its exact case but committed (`git ls-files`) only in another case; AEM serves the committed one. Only for a target in a git work tree; R004 re-indexes the folder | Phase 83 (DOCOPS-374) |
| `LINK_TO_UNFILED` | note | validate | A listed page links to an orphan under `unfiled/`, which AEM does not publish; listed in that version's `unfiled/inbound-links.csv` | Phase 43 |
| `PATH_TOO_LONG`³⁴ | **error** | validate | A published file whose absolute path under `--target-dir` exceeds 260 characters, measured as `sync` measures it; Windows readers cannot open it (longest today: 236) | Phase 34 (R11-06) |
| `API_PATH_LONG` | note | validate | `PATH_TOO_LONG` in an `api-references/` folder, published as shipped on purpose; one per folder | Phase 67 |
| `PUBLISH_NAME_TOO_LONG` | **error** | validate | A published product folder over 50 characters, which AEM serves cut short; the message names any other folder sharing its first 50 characters (one address for two products) | Phase 80 |
| `ANCHOR_MISSING`⁷ᵇ | warn | validate | A `#fragment` naming no heading in the file it resolves to (heading slugs only since Phase 29; an `id=`/`name=` attribute is not an anchor) | §7.4 |
| `ANCHOR_WRONG_HEADING`³⁴ | warn | validate | A same-page `#fragment` that resolves, but to an earlier topic's heading: a heading with the same title, renumbered `-N` by the merge, sits between the target and the link (R9-01; 3 in p35, all real) | Phase 34 (R11-02) |
| `ANCHOR_ID_SPLIT` | error | validate | An `<a id>` or `name=` value that spans lines; AEM drops the page after it (12 EMS pages, 10.4.0–10.5.1) | DOCOPS-343 |
| `LINK_EXTERNAL_DEAD`⁷ᵇ | warn | validate | An absolute URL that did not respond, under `--check-external` | §7.4 |
| `CSH_FRONTMATTER_MISMATCH`⁷ᵇ | warn | validate | `csh.yml` and a topic's frontmatter disagree about an identifier | `design.md` §9.6 |
| `CSH_ANCHOR_MISSING`³⁴ | warn | validate | A `csh.yml` anchor naming no heading on its page, so the Help button opens the page top instead of the section (318 in p35, R8-04's TRA 5.12.x markers). An anchor that only repeats its identifier stays `ANCHOR_MISSING` | Phase 34 (R11-03) |
| `TOC_ENTRY_DUPLICATED`³⁴ | warn | validate | Sibling `toc.yml` entries with one title opening different pages with identical bodies (frontmatter aside): the same page or guide published twice, as SFAS 1.2.0 and Streaming's `index.md`/`lvindex.md` are. One title on pages that differ is not reported | Phase 34 (R11-01) |
| `METADATA_INVALID`⁷ᵇ | **error** | validate | `metadata.yml` missing, unshaped, or with an empty `csg-product`/`csg-version` | `architecture.md` §6.2 |
| `DROPDOWN_INCONSISTENT`⁷ᵇ | warn | validate | `version.yml` disagrees with the version folders beside it | `architecture.md` §6.6 |
| `ARTIFACT_UNPARSED`⁷ᵇ | **error** | validate | An AEM YAML artifact that would not parse; its field checks were skipped | §7.4 |
| `SYNC_RESIDUE`⁷ᵇ | note | validate | A `.part` staging folder left by a sync that did not finish | §7.4 |
| `CSH_IDENTIFIER_DROPPED`⁷ᶜ | warn | validate | Present in the prior version, absent here (§7.6). One row per version; `count` is how many | this phase |
| `CODE_LINK_FLATTENED`⁸ | note | convert | Link inside a code block kept its words and lost its target; a GFM fence cannot hold one | Phase 8 |
| `ELEMENT_UNRENDERED`³⁴ | note | convert | Embedded media with no Markdown form (`iframe`, `video`, `svg` …); an absolute URL became a link, anything else kept only its fallback text. One row per version, counted by tag | Phase 34 (R8-13) |
| `FRAGMENT_RETARGETED`³⁰ | note | convert | Cross-references pointed at a heading instead of an inert `<a id>` the platform does not honour | Phase 30 |
| `FRAGMENT_UNPLACEABLE`³⁰ | warn | convert | A cross-reference naming an anchor with no heading behind it; left as written and will not resolve | Phase 30 |
| `REFRAME_GUIDE_NAME_REFUSED`⁶⁹ | warn | reframe | A guide name in `reframe.yaml` clashes with another top-level name or is not a valid page name; the guide kept its computed name | Phase 69 |
| `REFRAME_GUIDE_NAME_UNMATCHED`⁶⁹ | note | reframe | A guide name in `reframe.yaml` names no guide in this version | Phase 69 |
| `REFRAME_PATH_SHORTENED`⁶³ | note | reframe | Pages on a TOC chain that would publish past 259 characters took shorter names, the folders along the chain with them | Phase 63 |
| `REFRAME_PATH_TOO_LONG`⁶³ | warn | reframe | Pages still past 259 characters published with every name on the chain cut; `sync` will refuse the version | Phase 63 |
| `SYNC_DOCUMENT_SKIPPED`⁶⁴ | warn | sync | A file in a document folder was not published: an archive or installer, or 100 MB or more (GitHub's limit) | Phase 64 |
| `SYNC_ASSET_UNMAPPED`⁷² | note | sync | Published documents (PDF, txt, ...) whose old URL the docsite sitemap does not list, or lists twice, so the version's 301.yml has no row for them | Phase 72 |
| `SYNC_ORIGIN_NO_PAGE_ROWS`⁷² | warn | sync | The docsite sitemap lists the version's pages but its published 301.yml has no page row (documents only, or no file); every old page URL 404s until the tree is rebuilt | Phase 72 (DOCOPS-354) |
| `RENAME_MAP_APPLIED`²⁹ | note | reframe | Page names taken from `rename-map.csv` rather than recomputed, so a published URL does not move when a title is edited | Phase 29 |
| `RENAME_MAP_REFUSED`³⁴ | warn | reframe | A name in `rename-map.csv` that another page ends up holding; the computed name is kept, and each refused pin is named | Phase 34 (R9-05) |
| `RENAME_MAP_AMBIGUOUS`⁵⁰ | warn | reframe | A row in `rename-map.csv` for a source topic that leads more than one page, with no `page_key` to say which; no page takes the name, each row named | Phase 50 |
| `RENAME_MAP_UNMATCHED`³⁴ | warn | reframe | A row in `rename-map.csv` whose `old_path` no longer leads a page (a re-convert renamed the topic, or a boundary change merged it); its name is not used and the row is dropped from the rewritten map, each one named old -> new | Phase 34 (X1-07) |
| `RENAME_MAP_MISSING`³⁴ | warn | reframe | `rename-map.csv` is gone from a merged tree that had one (a failed or killed swap used to take it along); the names come from the copy `state.db` keeps, or are recomputed if none survives, and the message says which | Phase 34 (X2-02, X3-02) |
| `HEADING_LEVEL_NORMALIZED`²⁷ | note | convert | Headings renumbered to close a level the source skipped; depth and order unchanged. One row per version; `count` is how many | Phase 27 |
| `DEFINITION_TERM_RECOVERED`²⁷ | note | convert | Terms marked up as `class="dt"` rather than `<dt>`, retagged so they publish as terms instead of as prose | Phase 27 |
| `INDEX_UNLINKED`¹⁰ᵇ | note | validate | A published document no `index.md` links to — the reverse of `LINK_BROKEN` | Phase 10b |
| `WHATS_NEW_PLACEHOLDER`¹¹ᵃ | note | convert | What's New shipped as the unfilled MadCap template (167 of 648 roots); not published | Phase 11a |
| `OUTPUT_COUNT_MISMATCH`¹³ | warn | convert | Fewer Markdown files on disk than documents converted; two writes landed on one path | Phase 13 |
| `REFRAME_TOC_SCHEMA_UNKNOWN`²⁰ᵃ | error | reframe | No TOC adapter matches this version's `toc.yml`; refusing to merge a partly-understood tree | `REFRAME-INTEGRATION-PLAN.md` §4 Phase 0 |
| `REFRAME_LAYOUT_UNPINNED`²⁰ᵃ | note | reframe | More than one eligible version and no pin in `reframe.yaml`; laid out on the newest eligible version, chosen automatically (Phase 42) | `REFRAME-REQUIREMENTS.md` R1.4 |
| `REFRAME_PIN_UNAVAILABLE`²⁶ | error | reframe | `pin_layout_to` names a version whose layout cannot be computed; the versions pinned to it are refused rather than merged on their own boundaries | `REFRAME-REQUIREMENTS.md` R1.4 |
| `REFRAME_SELF_CHECK_FAILED`²⁰ᵇ | error | reframe | A §6 acceptance check failed; the merged tree was discarded rather than swapped in | `REFRAME-REQUIREMENTS.md` §6 |
| `REFRAME_LINK_UNRESOLVED`²⁰ᵇ | warn | reframe | Relative references pointing outside the converted tree, left as written; present before the merge | `REFRAME-REQUIREMENTS.md` R4, §8 |
| `REFRAME_TOPIC_UNTOCKED`²⁰ᵇ | warn | reframe | Topics absent from `toc.yml`, carried through unmerged and unreachable from navigation | `REFRAME-REQUIREMENTS.md` R3 |
| `REFRAME_REVIEW_QUEUED`²⁰ᶜ | note | reframe | Merged pages needing an editorial decision, listed in `review-queue.csv` | `REFRAME-REQUIREMENTS.md` R6 |
| `SYNC_MERGE_UNAVAILABLE`²⁰ᵈ | warn | sync | A product set to publish merged has no current reframed tree; it publishes nothing rather than falling back | §20d |
| `REDIRECT_SHADOWED`²⁰ᵈ | warn | validate | A redirect whose source path still exists in the published tree; a 301 loop where the two differ only in case | `REFRAME-REQUIREMENTS.md` R5 |
| `REFRAME_KEEP_SEPARATE_UNMATCHED`²⁰ᵉ | warn | reframe | A `keep_separate` path matches no topic in this version; the merge a writer meant to undo still happened | §20e |
| `REFRAME_DEPTH_UNMATCHED`⁷⁸ | error | reframe | A `depth:` entry names no guide or chapter in this version's TOC; the version is not merged and its last merge stays | Phase 78 |
| `ORIGIN_TEMPLATE_UNDECLARED`²² | warn | convert ³⁵ | No verified docsite URL template for this product, so no `301.yml` was written; a guessed origin URL redirects to a page that never existed | Phase 22 |
| `ORIGIN_SITEMAP_MISSING`³³ | warn | convert ³⁵ | No Coveo sitemap page list for this version and no declared template, so no `301.yml` was written | Phase 33 |
| `ORIGIN_URL_UNLISTED`³³ | note | convert ³⁵ | Converted topics whose origin URL the docsite sitemap does not list; a derived row is withheld rather than written unproven | Phase 33 |
| `ORIGIN_PAGE_UNMAPPED`³³ | warn | convert ³⁵ | Live docsite pages no `301.yml` row starts from (API reference, PDFs, help frames) — each a 404 at cutover unless redirected elsewhere | Phase 33 |
| `ORIGIN_TEMPLATE_REJECTED`³⁴ | warn | convert | A declared docsite URL template failed validation and was ignored; the version fell back to the sitemap, or wrote no `301.yml` without one | Phase 34 (R1-07) |
| `ORIGIN_PATH_TOO_SHORT`³⁴ | warn | convert | Converted topics whose source path is shorter than the template's `drop_segments`, so they have no `301.yml` row; counted per source | Phase 34 (R1-07) |
| `CONVERT_FINDINGS_IN_EARLIER_RUN`³⁴ | note | convert | A `current` version whose tree was built by an earlier run that recorded errors or warnings for it; names that run, so `report --run last` is not silent about a tree that still has them | Phase 34 (X3-11) |
| `REFRAME_FINDINGS_IN_EARLIER_RUN`³⁴ | note | reframe | The same for a `current` merged tree | Phase 34 (X3-11) |
| `VERIFY_TOPIC_MISSING`⁵⁵ | error | verify | An old TOC topic or converted topic with no published page and no recorded reason; the message carries the version's recorded drop counts | Phase 55 (A1) |
| `VERIFY_TEXT_DROPPED`⁵⁵ | error | verify | Whole sentences of an old page found nowhere on the page it became; the message quotes them | Phase 55 (A2) |
| `VERIFY_IMAGE_MISSING`⁵⁵ | error | verify | An old page's picture, matched by content hash, not referenced by the page it became, or referenced and not in the tree | Phase 55 (A3) |
| `VERIFY_TOC_ENTRY_MISSING`⁵⁵ | error | verify | An old TOC entry whose page has no toc.yml entry | Phase 55 (A5) |
| `VERIFY_TOC_MOVED`⁵⁵ | warn | verify | A toc.yml entry under a different parent than in the old TOC | Phase 55 (A5) |
| `VERIFY_TOC_ORDER`⁵⁵ | warn | verify | Siblings in a different order than in the old TOC, once per parent | Phase 55 (A5) |
| `VERIFY_TOC_TITLE_CHANGED`⁵⁵ | note | verify | A toc.yml entry titled differently from the old TOC's | Phase 55 (A5) |
| `VERIFY_TOC_UNCHECKED`⁵⁵ | note | verify | A version whose old TOC verify cannot read yet (engine other than Flare); its TOC structure was not compared | Phase 55, as built |
| `VERIFY_TOPIC_UNFILED`⁵⁵ | note | verify | Converted topics kept under unfiled/ (TOC_ORPHAN): in the tree, in no menu | Phase 55, known drops |
| `VERIFY_TOC_LOST`⁷⁷ | error | verify | More than half the pages the old TOC lists sit under unfiled/: the version's menu was lost in conversion | Phase 77 (DOCOPS-366) |
| `VERIFY_PUBLISHED_PAGE_MISSING`⁵⁵ | error | verify | A published page, or the version itself, not served by staging (non-200, or the home-page fallback) | Phase 55 (B1) |
| `VERIFY_PUBLISHED_PAGE_REFUSED`⁸⁵ | warn | verify | A published page, picture or the version's menu staging turned away (429, 5xx or no answer) after every wait: not checked, so not counted as missing; re-run | Phase 85 (DOCOPS-383) |
| `VERIFY_PUBLISHED_TEXT_DIFF`⁵⁵ | warn | verify | Sentences of a published page missing from what staging serves | Phase 55 (B2) |
| `VERIFY_PUBLISHED_IMAGE_BROKEN`⁵⁵ | error | verify | A page's image not on the served page, not served, or served with other bytes | Phase 55 (B3) |
| `VERIFY_PUBLISHED_ALT_DROPPED`⁵⁵ | warn | verify | An image whose Markdown alt text staging serves empty | Phase 55 (probe) |
| `VERIFY_PUBLISHED_CALLOUT_UNRENDERED`⁵⁵ | warn | verify | GitHub alerts AEM rendered with no label, counted per page; fix-callouts repairs them (Phase 56) | Phase 55 (probe) |
| `VERIFY_PUBLISHED_TOC_ENTRY_MISSING`⁵⁵ | error | verify | A toc.yml entry with no row in the menu staging serves | Phase 55 (B4) |
| `VERIFY_PUBLISHED_ANCHOR_MISSING`⁵⁸ | error | verify | A link target (toc.yml section row, 301.yml or a page link) into a served page with no heading for it | Phase 58 (staging pilots) |
| `VERIFY_PUBLISHED_ANCHOR_DIFFERS`⁵⁸ | warn | verify | A link target whose heading staging serves under another id; listed in reports/verify/anchor-targets.csv until the AEM rule is settled | Phase 58 (staging pilots) |
| `VERIFY_PUBLISHED_TOC_MOVED`⁵⁵ | warn | verify | A toc.yml entry the served menu shows under another parent | Phase 55 (B4) |
| `VERIFY_PUBLISHED_TOC_ORDER`⁵⁵ | warn | verify | Menu siblings in a different order than toc.yml, once per parent | Phase 55 (B4) |
| `VERIFY_PUBLISHED_TOC_TITLE_CHANGED`⁵⁵ | note | verify | A menu row titled differently from its toc.yml entry | Phase 55 (B4) |
| `VERIFY_LIVE_DRIFT`⁵⁵ | warn | verify | A sampled docs.tibco.com page holding sentences the downloaded copy lacks; updated since download, or not what was downloaded | Phase 55 (C) |
| `VERIFY_LIVE_UNCHECKABLE`⁵⁵ | note | verify | Sampled docs.tibco.com pages that answered with the sign-in page or an error | Phase 55 (C) |
| `VERIFY_REDIRECT_MAP_MISSING`⁶⁰ | error | verify | A version publishes no readable `301.yml` (no product-level map since Phase 72) | Phase 60 |
| `VERIFY_REDIRECT_UNMAPPED`⁶⁰ | error | verify | A live page of a published topic that no row starts from | Phase 60 |
| `VERIFY_REDIRECT_UNCONVERTED`⁶⁰ | note | verify | Live pages with no row that were never converted | Phase 60 |
| `VERIFY_REDIRECT_FROM_UNLISTED`⁶⁰ | warn | verify | A sampled row from a URL the sitemap does not list | Phase 60 |
| `VERIFY_REDIRECT_TARGET_MISSING`⁶⁰ | error | verify | A sampled row into a page or anchor the tree lacks | Phase 60 |
| `VERIFY_REDIRECT_WRONG_PAGE`⁶⁰ | error | verify | A sampled row's target holds under half the old page's text | Phase 60 |
| `VERIFY_REDIRECT_UNSERVED`⁶⁰ | error | verify | A sampled target staging does not serve, where it serves others | Phase 60 |
| `VERIFY_REDIRECT_NOT_ON_STAGING`⁶⁰ | note | verify | No sampled target served: the layout has not reached staging | Phase 60 |
| `VERIFY_REDIRECT_SAMPLED`⁶⁰ | note | verify | Rows checked and the seed that picked them | Phase 60 |
| `VERIFY_DOCUMENT_MISSING`⁶⁶ | error | verify | A document the package ships is not in its published doc-class folder | Phase 66 |
| `VERIFY_DOCUMENT_CHANGED`⁶⁶ | error | verify | A published document's bytes differ from the package's copy | Phase 66 |
| `VERIFY_DOCUMENT_UNLISTED`⁶⁶ | warn | verify | A published document the folder's `index.md` does not link | Phase 66 |
| `VERIFY_DOCUMENT_EXTRA`⁶⁶ | warn | verify | A file in a published document folder that `sync` would not place there | Phase 66 |

---

## Finished Phases

| phase | title | status | write-up |
|---|---|---|---|
| 1 | Architecture, Living Docs & Project Scaffolding | Complete, 2026-09-03 | [phase-01.md](history/phases/phase-01.md) |
| 2 | Catalog Migration to CSV, Catalog Manager & State Engine | Complete, 2026-09-03 | [phase-02.md](history/phases/phase-02.md) |
| 3 | Docsite Discovery Engine (`docs.tibco.com` API Client) | Complete, 2026-09-09 | [phase-03.md](history/phases/phase-03.md) |
| 3.5 | Product Scope Exclusions | Complete, 2026-09-09 | [phase-03.5.md](history/phases/phase-03.5.md) |
| 3.6 | Re-key the Catalog on `slug` | Complete, 2026-09-10 | [phase-03.6.md](history/phases/phase-03.6.md) |
| 3.7 | End-of-Support Exclusions | Complete, 2026-09-10 | [phase-03.7.md](history/phases/phase-03.7.md) |
| 3.8 | Publishing-Name Rework — `-userdocs` Repositories | Complete, 2026-09-10 | [phase-03.8.md](history/phases/phase-03.8.md) |
| 4 | Package Downloader & Extractor | Complete, 2026-09-11 | [phase-04.md](history/phases/phase-04.md) |
| 5 | Multi-Engine HTML -> GFM Conversion & Transforms | Complete, 2026-09-12 | [phase-05.md](history/phases/phase-05.md) |
| 6 | AEM Architecture Synthesis & Publishing Layout | Complete, 2026-09-15 | [phase-06.md](history/phases/phase-06.md) |
| 7 | CLI, Reporting & Verification Dashboard | Complete, 2026-09-16 | [phase-07.md](history/phases/phase-07.md) |
| 8 | The Code-Span Link Swallow | Complete, 2026-09-16 | [phase-08.md](history/phases/phase-08.md) |
| 9 | A Generated `toc.yml` Points at Pages, Not at Artifacts | Complete | [phase-09.md](history/phases/phase-09.md) |
| 10 | A Version With One Output Root Publishes At Its Version Root | Complete | [phase-10.md](history/phases/phase-10.md) |
| 11 | The Landing Page Keeps Its Product, Loses Its Portal | Complete | [phase-11.md](history/phases/phase-11.md) |
| 12 | An Extracted Tree Can Be Measured Without Its Package | Complete | [phase-12.md](history/phases/phase-12.md) |
| 13 | The Output Tree Is Counted Too | Complete, 2026-09-19 | [phase-13.md](history/phases/phase-13.md) |
| 14 | The Download Leg Has Never Run | Built, 2026-09-19 | [phase-14.md](history/phases/phase-14.md) |
| 15 | The Package Wrapper Is Not the Version Root | Built, 2026-09-19 | [phase-15.md](history/phases/phase-15.md) |
| 16 | The Converter Deletes the Targets Its Own Links Point At | Complete, 2026-09-19 | [phase-16.md](history/phases/phase-16.md) |
| 17 | WebWorks Rewrites Its Links in the Coordinate System It Does Not Publish In | Built, 2026-09-22 | [phase-17.md](history/phases/phase-17.md) |
| 18 | A Parent Product Publishes No Versions of Its Own | Built (18c–18d), 2026-09-23 | [phase-18.md](history/phases/phase-18.md) |
| 18e | The First DocBook Family Reaches Publication | Measured, 2026-09-23 | [phase-18e.md](history/phases/phase-18e.md) |
| 19 | A DocBook Admonition's Title Is Not Only a Label | Built, 2026-09-23 | [phase-19.md](history/phases/phase-19.md) |
| 20 | Reframe — A Flare Topic Is Too Small To Maintain | Built (20a–20f), 2026-09-24 | [phase-20.md](history/phases/phase-20.md) |
| 21 | A Passthrough Table Carries the Authoring Tool's Styling Into the Output | Built & verified, 2026-09-28 | [phase-21.md](history/phases/phase-21.md) |
| 22 | The Redirect Map Does Not Start Where the Reader Does | Built & verified, 2026-09-28 | [phase-22.md](history/phases/phase-22.md) |
| 23 | The Classes Went and Everything Else Stayed | Built & verified, 2026-09-28 | [phase-23.md](history/phases/phase-23.md) |
| 24 | The Row Stops One Stage Short | Built & verified, 2026-09-28 | [phase-24.md](history/phases/phase-24.md) |
| 25 | The Migration Verdict Nobody Can Read | Built & verified, 2026-09-28 | [phase-25.md](history/phases/phase-25.md) |
| 26 | The Layout Pin That Pins Nothing | Complete, 2026-09-29 | [phase-26.md](history/phases/phase-26.md) |
| 27 | Two Things the Source Says That the Markdown Does Not | Built, 2026-09-29 | [phase-27.md](history/phases/phase-27.md) |
| 28 | A Merged Page Was a Run of Siblings, Not a Subtree | Complete, 2026-09-30 | [phase-28.md](history/phases/phase-28.md) |
| 29 | The Filename Is the URL | Complete, 2026-09-30 | [phase-29.md](history/phases/phase-29.md) |
| 30 | Fifty Thousand Cross-References That Never Worked | Complete, 2026-10-01 | [phase-30.md](history/phases/phase-30.md) |
| 31 | Splitting WebFOCUS into Four | Complete, 2026-10-02 | [phase-31.md](history/phases/phase-31.md) |
| 32 | A Family Is a Human's Call | Complete, 2026-10-02 | [phase-32.md](history/phases/phase-32.md) |
| 33 | The Docsite Already Lists Every Page | Complete, 2026-10-02 | [phase-33.md](history/phases/phase-33.md) |
| 34 | A Modular Review of the Whole Tool | Complete, 2026-10-05 | [phase-34.md](history/phases/phase-34.md) |
| 35 | Every Published Version Carries Its Cutover Map | Complete, 2026-10-02 | [phase-35.md](history/phases/phase-35.md) |
| 36 | `toc.yml` Speaks html-to-md's Dialect | Complete, 2026-10-02 | [phase-36.md](history/phases/phase-36.md) |
| 37 | One Sheet for the Family Decision | Complete, 2026-10-04 | [phase-37.md](history/phases/phase-37.md) |
| 38 | Where Each Version Stands, on the Sheet | Complete, 2026-10-05 | [phase-38.md](history/phases/phase-38.md) |
| 39 | A PDF-Only Package Is Not Blocked | Complete, 2026-10-05 | [phase-39.md](history/phases/phase-39.md) |
| 41 | Flare Source Topics Shipped in the Output | Complete, 2026-10-06 | [phase-41.md](history/phases/phase-41.md) |

---

## 2. Validation & Testing Criteria
- **Catalog Merge Fidelity**: 100% preservation of manual edits and toggle states when fetching updates — *without* requiring the user to have flagged them.
- **CSV Round-Trip Fidelity**: A load-then-save cycle with no changes produces a byte-identical file (stable sort, fixed columns, normalized booleans/dates). No diff churn on repeat fetches.
- **Active vs Archive Segregation**: Archived versions are never auto-converted unless explicitly flagged.
- **Scope Exclusion Durability**: No version of an out-of-scope product is ever downloaded, extracted, converted or laid out — including versions first discovered after the exclusion was written. Excluded products remain fully catalogued and counted, and no slug is matched by anything looser than string equality.
- **Retirement Durability**: No version marked `Retired` by the active end-of-support report is ever downloaded, extracted, converted or laid out — including versions first discovered after the report landed. Absence from the report never retires anything, no product name is matched by anything looser than an exact slug or a reviewed alias, and a product left with no convertible version is named in the run report rather than quietly disappearing.
- **Package Source Transparency**: A manually supplied ZIP converts through exactly the same path as a downloaded one — no downstream stage branches on provenance, and no machine-local path appears in either CSV.
- **Unit Test Coverage**: >90% coverage on core transforms, engines, catalog, and state management.
- **Link & Asset Integrity**: Zero broken relative links or missing referenced assets in converted output. This is a structural guarantee, not a target: a relative asset link exists if and only if the asset was copied, because one resolution at emit time produces both (`design.md` invariant 13). Every reference that did not resolve is counted and named in the run report — the failure mode being designed out is the predecessor's, which loses 31.2% of its image links and logs nothing.
- **CSH Fidelity**: Every identifier in the source help map is either resolved in `csh.yml` or **named in the run report** — none is silently dropped. *(Reworded 2026-09-10: `csh.yml` is now a flat map with no `unresolved` key, so the report carries what the file no longer can. The guarantee is unchanged; only its location moved.)* Identifier text round-trips byte-exactly as a string, including case and digit-only values. The map is keyed on the identifier, the one key the corpus shows to be unique within a source.
- **Reporting Completeness**: Every finding code emitted anywhere in the tool is present in the §7.5 registry, and every registered code is reachable from at least one code path. This is the test that keeps a promise made in prose three phases earlier from evaporating — the register is only worth having if it cannot silently fall out of step with the code.
- **Exit-code Discipline**: `validate` exits non-zero if and only if the run recorded at least one `error`. A stage command exits non-zero when it did no work, and zero when it did its work and found problems — the two are different conditions and must not be conflated.
- **Version Drop-down Integrity**: Every `path` in a `version.yml` resolves to a sibling directory that sync actually wrote, and every version folder in that doc-class has exactly one entry — the file and the folders beside it are two views of one list, so neither can carry what the other lacks. Ordering is numeric-descending, so `10.4.0` precedes `9.3.0`. A hand-added entry survives a re-sync.
- **CSH Survives a Merge**: A merged tree's `csh.yml` resolves entirely against that tree — every path a page that exists, every fragment an anchor in it, every identifier listed in its page's frontmatter. The identifier **set** is exactly the converted map's: merging moves a Help button and never drops one, and a map the stage cannot parse fails the version rather than being written empty or copied stale. A version with no `csh.yml` gains no file.
- **Editorial Override Fidelity**: A path in `keep_separate` returns exactly the subtree it names to Stage 6's layout — every topic at or under it becomes its own page, nothing merges onto it from either side, and no page outside it changes except for links that now point at a topic's own page. Removing the path returns the merged tree byte-identically to what it was before. A path matching no topic is named in the run report rather than applied silently, and reordering the list is not a re-merge.
- **Redirect Map Integrity**: Every `to` in a published `redirects.yml` resolves to a file the target actually holds — these are the entries a reader is 301'd through, so a dangling one is an error. The map carries every merged version under its doc-class, not only the ones the run touched: a scoped `--version` re-sync leaves the other versions' redirects byte-identical. A hand-added redirect survives a re-sync. Paths are the served ones; an empty `publish_base_url` makes them tree-rooted rather than absent, because a map missing only its prefix is recoverable and a map never emitted is not.
- **Passthrough Carries Content, Not Presentation**: A table emitted as raw HTML carries no generated stylesheet class — on the `<table>` element itself as well as on every descendant, the case a scrub written as a descendant walk silently misses. Classes naming semantics the plain text has lost (`varname`, `MCXref xref`, the `note*` family) survive, because a later phase turns them into Markdown rather than discarding them. Layout attributes are not touched: they change rendering, and a cleanup that changes rendering cannot be verified by showing that nothing changed. A conversion run before and after the scrub produces byte-identical `toc.yml`, `csh.yml` and `redirects.yml`.
- **Origin Redirect Coverage**: Every converted topic of a product with a declared origin template has exactly one row in its version's `301.yml` — the row count equals the version's `output_map` count, so a drop anywhere in the three-way join fails the version rather than shipping a short map. The `from` is the live docsite URL the reader has today, verified against the real site before the product is declared, never inferred from another product's layout; a product with no declared template writes no file and is named in the run report. The doc-class map carries every version under it, not only the ones the run touched, and a hand-added row survives a re-sync.
