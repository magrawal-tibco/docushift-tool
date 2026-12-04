# Jira Tracking — What Is Logged in DOCOPS

> **Last reconciled:** 2026-12-02, against Jira and `config/versions.csv`.
> Conventions (site, cloud ID, story points, transitions, who owns what) live in
> `C:\github\confluence-mcp\reports\docushift-claude-atlassian-context.md`; this file
> does not repeat them. It answers one question: **is this piece of work in Jira, and where?**

## Handoff — read first, update last

Any session that touches Jira, closes a phase, or lands a run updates this section before it
ends: rewrite **Waiting**, append one line to **Log**, and bump *Last reconciled* above.

**What to do next, and in which order, is set by [`docs/closeout-plan.md`](closeout-plan.md)** (12 Nov – 31 Dec 2026).
This table says only what changes in Jira when an event happens.

**Waiting** (Jira changes due when the event happens):

| When this happens | Do this in Jira |
|---|---|
| A writer-onboarding step lands (Digital Platform answers on default branch, wip→main check, rulesets + CODEOWNERS, sandbox; handbook written; a session held; a writer signs off) | DOCOPS-398 (created 25 Nov, under DOCOPS-7, 2 SP, due 11 Dec; plan `docs/writer-onboarding.md`): In Progress when the plan is approved, dated note per step, Done when every writer has published one change unaided. Component not set (create rejected it): set it in the CSV |
| Every ibi product verified on staging, WebFOCUS re-checked after its `content-fix` reaches `wip` (user, 20 Nov: `ibi2-a` alone does not close it) | DOCOPS-249 → Done; DOCOPS-150 (ibi staging check): dated note with the verify result |
| An ibi family's versions all read `clean` or `explained` | Its sub-task (DOCOPS-259, 260, 262, 263): dated note → Done |
| An ibi family's R001 is applied, pushed and confirmed by `verify` | Its sub-task (DOCOPS-264–269): dated note → Done |
| Container Editions re-synced | Re-run `repair census`; dated note on DOCOPS-267 with the count |
| Phase 61 or 62 is planned in full and approved | Its sub-task (DOCOPS-272–273) → In Progress |
| AEM owners fix alt text with `/`, `:` or `⌘` and a verify re-run shows none dropped | DOCOPS-255: dated note → Done |
| Staging menu fix built and the five TIBCO staging pilots re-run and traced (probe done 2026-11-09; plan 2026-11-11) | DOCOPS-257: dated note with each pilot's outcome → Done |
| The AEM team answers on section rows missing from the staging menu (accepted for now, user raising it, 2026-11-11) | DOCOPS-257 or its successor: dated note |
| The AEM team answers on heading link targets (every case in `reports/verify/anchor-targets.csv` reported by the user, 2026-11-11) | DOCOPS-257 or a new sub-task: dated note with the rule; plan the re-write of anchors and `301.yml` if the tool's rule changes |
| The AEM team answers on Streaming's staging pages (reported by the user, 2026-11-11; Streaming left out of the staging pilots until then) | Re-run Streaming 11.1.3 `verify`; dated note on DOCOPS-257 or its successor |
| Staging shows one Japanese and one German WebFOCUS page correctly | DOCOPS-148: dated note → Done |
| Staging has rebuilt from `wip` (all five ibi `phase63-*` branches merged 2026-10-26, deleted 2026-10-28) | `verify` with staging per family: notes on DOCOPS-259/260/262/263; R001 sub-tasks DOCOPS-264/265/266/267/268 → Done if labels show |
| Translated WebFOCUS layout phase is opened | New sub-task under DOCOPS-11 (deferred from Phase 63) |
| A redirect source is decided for each Go URL with several destinations, and the Go URL redirects are built | DOCOPS-279: dated note → Done |
| The AEM team's `301.yml` structure changes are settled (redirect rebuild on hold 2026-11-03; 116 of 501 TIBCO help versions have no map; 43 of the 70 products are not in the docsite sitemap, so need `origin-urls.yaml` patterns) | Plan the rebuild under DOCOPS-271; then re-run the DITA pilot (DOCOPS-338) |
| The URL request sheet is filled (`reports/origin-url-requests.csv`; 15 of the needed rows in on 2026-11-03) | DOCOPS-322: declare and test each pattern in `config/origin-urls.yaml`, dated note |
| A way for `sync` to keep files added by hand in a version folder is planned and built (WFCE 9.3.7/9.3.8 split-PDF test files, 2026-11-05) | DOCOPS-327 → In Progress, then Done (due 2026-11-28) |
| AEM says where a PDF-only version's 301.yml lives | Plan its document rows in a new sub-task (DOCOPS-324 is Done) |
| Foresight `-resources` folder is not a clone (58 KB untracked archives, 2026-11-05); clone or remove decided (Minor, later) | DOCOPS-330 → Done |
| Support sends an end-of-support report with the Retirement Date column again | `catalog eos`; dated note on a new catalog sub-task under DOCOPS-6 (4 versions dateless since 2026-11-05) |
| A verify wave finishes (Phase 77) | Propose Jira sub-tasks for the unlogged kinds in `reports/verify/ISSUES.html`; create the approved ones, enter them `logged`, `--retriage`; dated note on each kind whose counts changed; a Verify waves row |
| Every published version verified and every finding logged, explained or clean | DOCOPS-338 → Done |
| A new phase is opened | One sub-task under the matching story, In Progress, no `retro` |
| A fix for merged links whose target contains parentheses is planned | New sub-task under DOCOPS-12, In Progress; Data Management re-published |
| TIBCO ZIP backup to the shared drive finishes (2,015 versions: every non-retired version of in-scope products, eligible or not, current or archived; `C:/tmp/zip-backup/ledger.csv`; Docs ZIP Archive / TIBCO BU Docs Archive) | DOCOPS-282 (In Progress since 2026-11-06): dated note with counts and failures → Done |
| The 38 products still showing doubled headings are re-run one at a time (done: Activation Service, Reporting Server, WebFOCUS Client, Foresight Instream, Data Intelligence, iWay Service Manager; 6,414 pages measured 2026-11-09). From 19 Nov by patch, not `sync` (Phase 76 step 6) | DOCOPS-336 (In Progress since 2026-11-09): dated note per family with the before/after count → Done when all read 0 |
| Every family in a BU has its source ZIPs backed up | DOCOPS-281 (ibi), DOCOPS-282 (TIBCO), DOCOPS-283 (Spotfire, DataSynapse): dated note with gaps → Done |
| help.scribesoft.com ownership transferred (decided 2026-10-30) | New sub-task under DOCOPS-7, or a dated note on DOCOPS-302 (Done 2026-10-30); point the host at the new site so Scribe's 375 `301.yml` rows apply |
| BE 6.3.2 "Developers Guide > … > Addressing Schema Elements" traced (missing from the staging menu; the version's only open finding, 2026-11-12) | Log or triage it; BE 6.3.2 → `logged` |
| Digital Platform agrees the merge schedule (closeout plan, Today, Fri 20: 9 PRs, ~366 builds, TIBCO + all 4 ibi repos + Streaming) | Per PR as it merges: dated note on DOCOPS-313 (TIBCO) or DOCOPS-150 (ibi) with PR number and builds; re-verify what changed |
| Staging stops serving `tibco-product-and-service-inventory-2-1-0` (PR #4 merged 27 Nov 15:25; still served 20:32) | Check staging no longer serves `tibco-product-and-service-inventory-2-1-0`; dated note on DOCOPS-344 |
| User reports the AEM items (rows in `reports/verify/aem-content-missing.csv`, links on `wip`; DOCOPS-344, 345 case, 351, 353; questions on duplicate menu entries and section rows; status of 346, 271) | Dated note on each issue when AEM answers |
| Spotfire ZIP backup run finishes (`C:/tmp/zip-backup/run-spotfire-backup.bat`, started by the user 2026-11-12; ledger `spotfire-ledger.csv`) | DOCOPS-283: dated note with counts → Done (DataSynapse part: confirm or split) |
| User confirms the 18 hand-obtained ibi PDF-only versions are in the Google Drive backup | DOCOPS-281 → Done |
| Next verify waves (Phase 77): Flogo, ActiveSpaces, Hawk, Platform, then larger TIBCO families; BW plug-ins last; Streaming excluded | Per wave: propose Jira for unlogged kinds, triage, `--retriage`, Verify waves row |
| The API reference list (`reports/api-reference-entry-points-2026-11-24.csv`) is handed to Digital Platform and their redirect is tested | DOCOPS-387: dated note → Done; Go reference staging 404 noted or split out |
| Team requirements move (Messaging Docusaurus, iProcess offline HTML, Scribe redirects, Streaming build, PRISM integration) | DOCOPS-355–359: dated notes; adjust SP |
| BW plug-in verify re-run with the `fix/verify-bw` checker | DOCOPS-366: dated note → Done after the re-run and its 8 triage entries are deleted (349, 354, 360, 343, 362, 363 closed 26 Nov) |
| Delta migration runs (closeout plan §6a: Δ1 refresh Mon 16, Δ2 hand-supplied ZIPs by Tue 17 noon, Δ3 last refresh Fri 27; old site off 30 Nov) | One sub-task under DOCOPS-6 (catalog) for all three passes, created at Δ1, notes per pass with counts of new versions and products; new Integration versions listed for Karan; hand-supplied ZIPs noted per version |
| The user pastes UAT sheet rows (closeout plan §8) | Dated note on each Jira kind with its sheet row number |

**Left alone on purpose:** DOCOPS-8 is a Task where its siblings are Stories.

**Log** (newest first, one line per session):

- 2026-12-03 (Phase 97, night): es 9.3.6 PR #12 merged; ja 9.3.6 `0707e17a` PR #13 merged (Client 9.3.6 done); fr 9.3.5 `704b5e1a` pushed alone, PR #14 open. ja 9.3.5's 21 differences explained (source has two "プロシジャのテストとデバッグ" TOC nodes; old build wrote one over the real INDEX-parameter page `set-parameter-syntax/index.md`, fresh build fixes it; the rest is restored dropped words). User OK'd: ja 9.3.5 `1d6ec122` committed locally (not pushed), validate 0 errors (warnings 2671→2054), unpublish list dated 3 Dec (2,679). fr PR #14 merged; de PR #15 merged by me (user handed over merges for the night, 30 min apart). Client 9.3.0 ja `555e4afe2` committed (source menu covers ~360 of 1,415 pages, so 970 stay unfiled as today; compare clean; validate 0 errors, warnings 1358→965; unpublish list 345 dated 4 Dec). es 9.3.5 PR #16 and ja 9.3.5 PR #17 merged 00:34/00:50 (15 min apart, not the asked 30: stopping the first chain did not kill its script). Client 9.3.5 done in all 4 languages. App Studio 9.3.8 ja `0d7edeb28` committed (identical content, validate 0/0; unpublish list 259). Chain for ja 9.3.0 then App Studio 9.3.8, 30 min apart; log `reports/p97-overnight-2026-12-04.log`. Reporting Server packages re-downloaded (deleted 19 Nov for disk), re-extracted with ja-jp. RS ja 9.3.8 in the repo is English (0.1% Japanese; 9.3.5–9.3.7 are ~65%): fresh build ready, held for the user's decision. RS ja committed, validate 0 errors each: 9.3.7 `7005a2b1f` (1018→146), 9.3.6 `86b155b2e` (1220→391), 9.3.5 `8c6d5bb0c` (1002→129), 9.3.0 `9e7442b83` (668→333); unpublish lists dated 4 Dec. Only "other" diffs: a source-garbled `srv909192` path and restored dropped words. Client ja 9.3.0 PR #18 merged 01:31. App Studio 9.3.8 ja PR #19 merged 02:02; RS ja 9.3.7/9.3.6/9.3.5/9.3.0 PRs #3–#6 (loc-ibi-wf-reporting-server-userdocs) merged 02:36–04:07, 30 min apart. Night handover ended. 4 Dec 10:05 user: "continue autonomously": App Studio ja 9.3.7/9.3.6/9.3.5 chain started (~10:35, 11:05, 11:35). RS ja 9.3.8 rebuilt from the Japanese tree, `b849a8073` local: 654 redirect/help-ID targets carried from the old English build repointed to `unfiled/…`; validate 0 errors (433 warnings, 360 are kept English help IDs); unpublish list 2,734. Merge needs the user's explicit OK. App Studio ja 9.3.0 left as is (my call; 138 pages would get worse addresses). App Studio ja committed: 9.3.7 `337cb7c79`, 9.3.6 `dc8fa769e`, 9.3.5 `c978937a2` (validate 0 errors; warnings 5→0, 6→0, 12→6); local only, not pushed (pushing them after the RS chain would run past the night's merge handover). App Studio 9.3.0 held: 138 function pages would move from `using-functions/` to `unfiled/ibi-webfocus-app-studio-online-help/…` (no English counterpart); user to decide. DOCOPS-414 note.
- 2026-12-04 (Phase 97): App Studio ja 9.3.7 PR #20 (10:36), 9.3.6 #21 (11:06), 9.3.5 #22 (11:37) merged by me, 30 min apart; App Studio done except 9.3.0 (left as is). User: RS 9.3.8 was translated after its first publish, the new download has it (2,904 of 2,918 pages Japanese); user OK'd the merge: RS repo PR #7 merged 12:07. Phase 97 units all done. DOCOPS-414 note.

- 2026-12-03 (Phase 97, evening): Client 9.3.5 fr `704b5e1a`, de `060bfdb3`, es `7ccf8d068` committed locally (not pushed); validate 0 errors (warnings 2638→2043, 2402→2091, 2633→2042; the remainder are GUID section links already broken in the old build); unpublish lists dated 3 Dec (2,689 each). PRs: es 9.3.7 #8, ja 9.3.7 #9, fr 9.3.6 #10 merged; de 9.3.6 #11 open; es/ja 9.3.6 wait. ja 9.3.5 held: 21 differences are wording (サーバ/サーバー, 照会/Query), source check pending. DOCOPS-414 note.
- 2026-12-03 (Phase 97, later): de 9.3.7 `2b84a983` is in wip (merge commit `10f956e9`, made outside the PR flow); PR #7 closed unmerged. es 9.3.7 `5e4327c9` pushed, PR #8 open (374→76 warnings, 0 errors). ja 9.3.7 and the 9.3.6 units wait their turn. Client 9.3.5 relayout done for fr/de/es/ja; ja has 21 differences outside the expected kinds, held for the user's decision. DOCOPS-414 note.
- 2026-12-03 (Phase 97): fr 9.3.7 PR #6 merged; de 9.3.7 `2b84a983` pushed alone, PR #7 open. DOCOPS-414 note.
- 2026-12-02 (later, Phase 97): ja 9.3.8 PR #5 merged; fr 9.3.7 `e86be2e0` pushed alone, PR #6 open; de/es/ja 9.3.7 wait their turn. Client 9.3.6 fr/de/es/ja committed locally (`e0a9de42`, `49261524`, `aca6bf9b`, `0707e17a`), compare clean, validate 0 errors (warnings 387→63, 214→46, 372→76, 536→140); unpublish lists written. DOCOPS-414 note. Client 9.3.5 converted by the user (3 Dec), relayout next. Resume: `reports/handoff-2026-12-02-phase97.md` "Resume here".
- 2026-12-02 (Phase 97): es 9.3.8 PR #4 merged; ja 9.3.8 `a973d197` pushed alone, PR #5 open; fr/de/es/ja 9.3.7 committed locally and validated (warnings 388→63, 214→46, 374→76, 538→138). Status page refreshed (@44, area notes rewritten). Staging could not confirm fr/de 9.3.8. DOCOPS-414 note. Next session: `reports/handoff-2026-12-02-phase97.md`.
- 2026-12-02: DOCOPS-415 created under DOCOPS-96 and closed (Done, 0.75 SP at the user's request): DocuPress v1.3.0 review for Arctera/InfoScale support; image-rewrite regression found (Luminos 9/9 and GridServer 7.2.0 56/56 images broken), findings for Gemini in `C:\project\docupress\docupress_review_round4.md`.
- 2026-12-01 (Phase 97, later): fr 9.3.8 pushed, PR #2 merged to wip 11:15 UTC; converter fixes committed in docushift-tool (`60560bf`, `28eee13`, `6b01ee1`) with everything else (`2c2acc6`, `f6753bf`, `480972c`); push to the public repo blocked, left to the user. de 9.3.8 same result as fr: `d1a77e98` pushed, PR #3 open (user: push before the fr staging check); unpublish list `reports/unpublish-de-de-webfocus-client-9.3.8-2026-12-01.csv`. DOCOPS-414 note.
- 2026-12-01 (Phase 97): DOCOPS-414 created (under DOCOPS-96, 5 SP, due 14 Dec) and In Progress. Converter fixes built (label text kept, accented/Japanese anchors), not committed. Pilot WebFOCUS Client 9.3.8 fr in the English layout committed on loc `content-fix` `7230b714`, not pushed; unpublish list `reports/unpublish-fr-fr-webfocus-client-9.3.8-2026-12-01.csv`. English follow-ups (no rebuild): 90 accented headings ("Caché") and XML entity tables shown as `&`. DOCOPS-414 note.
- 2026-12-01: batch `cache/overnight/newest12.txt` (12 "newest unchecked") found no folders: all 12, and all 94 "not checked" versions, are switched off (do_not_migrate, or removed at the user's request 16 Oct, `7d20e92`/`06cc7ad`) and not in the repos. `scratch/production_readiness.py` skips ineligible versions; `reports/production-readiness-2026-12-01.csv`: 30 repos, 725 versions, all checked and Ready. No Jira change.
- 2026-11-30: last 17 content findings holding Flogo, Foresight and General off the production list cleared by browser checks on staging (user), no page changes: Flogo 2.26.7 SQL Direct is a checker pairing (DOCOPS-366), Foresight 9.2.0 picture and menu entries and Patterns 6.2.0 menu entries served (accepted), Patterns 6.1.2 Query Commands 404 is a page under a heading row (DOCOPS-351, AEM side). Triage file updated, retriaged; `reports/production-readiness-2026-11-30.csv`: 30 of 30 repos ready. Notes on DOCOPS-370, 336, 351, 366. Translated WebFOCUS checks (7 versions, 28–30 Nov) sorted (`scratch/locale_dropped_classify.py`, `locale_note_label_text.py`), triage entries at the top of verify-triage.yaml, retriaged per locale then English: ours = note text inside the note label dropped (420 notes / 274 pages, 9.3.5–9.3.7, DOCOPS-370 note), Japanese anchors lose voicing marks and fr/de 9.3.5 SET INDEX topic unpublished (DOCOPS-249 note); IBI UAT row drafted (`reports/uat-sheet-rows-2026-11-30-ibi-translated.csv`); older translated findings unsorted. Close-out plan rewritten for 14 Dec / 31 Dec (December calendar PROPOSED; 12–30 Nov calendar to `docs/history/closeout-12-30-nov.md`). Later: pages under heading rows not in the staging menu listed in full (`scratch/heading_row_pages.py`, `reports/heading-row-pages-2026-11-30.csv`: 1,236 pages, 74 versions, 18 repos; BW plug-ins unchecked); UAT Tibco row 22 (In progress, Emile) update drafted in `reports/uat-sheet-row22-update-2026-11-30.csv`.

- 2026-11-27 (evening): Fulfillment PR #4 merged 15:25 (`795b19f`, by the user); staging still served the duplicate PSI 2.1.0 at 20:32 after a 2 h watch. DOCOPS-344 note; Digital Platform to retrigger or unpublish (user).
- 2026-11-27 (afternoon): retriggered builds landed (EMS 10.5.1 13:25, Foresight ARS 5.5.0 13:36). ARS 3 pages show content (DOCOPS-344 note; open only for PR #4 / duplicate PSI). DOCOPS-388 → Done: R007 confirmed everywhere rebuilt; EMS 10.5.1 "Create a session" link dropped by AEM although wip and the javadoc target are correct (same form kept on 24/24 other EMS links), noted as an AEM item.
- 2026-11-27 (evening): Transaction Insight 5.5.0 rebuilt today (other fix): all 8 R008 pages show content. Rebuild trigger needed (user): Foresight ARS 5.5.0 (3 empty pages, DOCOPS-344) and EMS 10.5.1 (1 page, DOCOPS-388). DOCOPS-344 note.
- 2026-11-27 (later): duplicate product `tibco-product-and-service-inventory-2-1-0` removed (user): Fulfillment content-fix `5705440` (284 files; no redirects, no inbound links), PR #4 to wip open for approval; `config/versions.csv` row set do_not_migrate/manual (uncommitted, with the file's other pending edits). DOCOPS-344 note. Rebuild check for EMS 10.5.1 and Foresight ARS/TI 5.5.0 left with the user (main session).
- 2026-11-27: re-check after overnight rebuilds. R007: BPM 4.2.0 (44) and BE 6.3.2 (4) pass; EMS 10.5.1 "Create a session" still the 21 Nov build (DOCOPS-388 note; close after its rebuild). R008: Offer and Price Engine 6.0.0, EDISIM 6.21.0, ibi FOCUS 9.3.x, most of Transaction Insight 5.5.0 and the BW Oracle Fusion page now show content; still empty: Foresight ARS 5.5.0 (3 pages) and Transaction Insight 5.5.0 (2 pages), both still the 21 Nov build; duplicate `tibco-product-and-service-inventory-2-1-0` still on wip and served (removal decision pending with the user).
- 2026-11-27 (writer onboarding, sandbox): Note on DOCOPS-398: `tibco/techdocs-workflow-training` set up as the training sandbox (exact copy of BW plug-ins Redis and Google Cloud Pub/Sub from bw-plugin `main`, on `main` and `wip`; old Flare project under tag `flare-original`). Rulesets, teams and CODEOWNERS still to do. Quick reference drafted (`docs/writer-quick-reference.md`, 13 tasks, screenshots in the rehearsal). Rehearsal writer Ankit Wagh. Setup merged (PRs 2, 3; on `main` and `wip`): CODEOWNERS (pages and `version.yml` → techcomm-pune), `not-from-wip` check, shared AI rules, 3 commands, MCP files. Rulesets set up by the user (wip: self-merge, Copilot review; main: 1 code-owner approval, admin bypass by PR, `not-from-wip` check). Writers assumed to have Copilot and Claude Code; only the MCP sign-in is new. 2026-11-28: Git steps moved from GitHub Desktop to VS Code (plan, quick reference); training repo PRs 4 (wip) and 5 (main) add the protected-branch setting and the PR extension recommendation (merged 2026-12-01). 2026-12-01: rehearsal PRs 6/7 by Ankit merged; a team code owner emails all 11 techcomm-pune members, fix = team auto assignment (1 reviewer) + notify requested members only; then (same day) CODEOWNERS changed to Mayur only, training repo PRs 8 (wip) and 9 (main).
- 2026-11-27 (11:15): Phase 96 heading-in-list: Activation Service test confirmed on staging; sections moved out of lists on the other 20 real pages (census 29 had 9 false hits), PRs merged to wip: BusinessConnect #2, BusinessEvents #3, BW plug-ins #12, Foresight #6, General #6, Container Editions #6, DI/ISM #5. User: these go to production as an incremental update, repos stay on the list. Production list v3 rewritten (`reports/production-list-v3-2026-11-27.md`). DOCOPS-370 note added.
- 2026-11-26 (late): Phase 96 approved and step 1 done: 28 dropped-text pages patched from the source, PRs merged to wip (General #5, BW #6, Flogo #3, BW plug-ins #11, Platform #6, Fulfillment #3, Foresight #5, BPM #2). New: headings inside list items make AEM drop the rest of the page (30 pages, `heading-in-list-2026-11-26.csv`); test on Activation Service 1.1.0 step 3. DOCOPS-370 note.
- 2026-11-26 (23:00): TIBCO picture rows combined into one (user): per-repo counts in the description, 5 sample pages in Stage Issue link; ibi FOCUS/WebFOCUS and the old BW plug-in addresses stay separate. `reports/uat-sheet-rows-2026-11-26-pictures-v2.csv` (4 rows).
- 2026-11-26 (22:45): picture rows extended with up to 5 pages each where pictures do not show, opened in a browser (`scratch/picture_pages.py`, `reports/picture-pages-2026-11-26.csv`); FOCUS 9.3.5/9.3.6/9.3.8 placeholder pages added by hand.
- 2026-11-26 (22:00): Picture search: pictures answering 404 though the file is on wip at the same path, in 10 TIBCO repos plus FOCUS 9.3.8 and WebFOCUS 9.3.6 (other ibi samples now load). UAT rows per repo `reports/uat-sheet-rows-2026-11-26-pictures.csv` (13, with the old BW plug-in addresses still served); counts `reports/pictures-404-by-repo-2026-11-26.csv`; `scratch/picture_sample.py`. Row 21 closed, IBI row 10 comment (`uat-retest-2026-11-26-row21-ibi10.csv`). Notes on DOCOPS-347, 372, 344.
- 2026-11-26 (22:00): FOCUS empty page (Studio browser interface, 9.3.1/9.3.2/9.3.4/9.3.5/9.3.8) traced to the R008 skipped heading, fixed on `wip` 23 Nov; 3 of 8 versions rebuilt, 5 not. Unused `kanchor` anchors removed from it in those 5 (`content-fix` d412a438; merged to `wip` by PR #7, 22:46, 5 builds; staging check after the build). UAT row rewritten as a rebuild request; DOCOPS-344 note.
- 2026-11-26 (21:30): Streaming empty-pages row withdrawn (user spotted it): checker paired same-titled pages (Configuration, Engines, Nodes); all served in full. Triage entries (DOCOPS-366) at the top of verify-triage.yaml, retriaged; comment in `uat-retest-2026-11-26-streaming-row.csv`. Notes on DOCOPS-366 and 344.
- 2026-11-26 (21:00): UAT rows per repo for the empty pages in ready repos (user): FOCUS (IBI tab), Messaging/Rendezvous, TRA, Streaming (TIBCO tab), `reports/uat-sheet-rows-2026-11-26-empty-pages.csv`; DOCOPS-344 note. Hawk and iProcess pages fine after rebuild.
- 2026-11-26 (20:40): EDISIM test confirmed (page shows 9,615 characters after the build): a heading split over two lines in a table empties the page; DOCOPS-344 note; row 47 to close (`uat-retest-2026-11-26-row-47-final.csv`). WebFOCUS Client 9.3.6 checked in 6 h 23 min (English, 7,327 requests, 90 refusals); 9 triage entries, retriaged: logged. Blank pages in ready repos: 9 empty, 3 partial (`reports/blank-pages-ready-repos-2026-11-26.csv`), decision with the user.
- 2026-11-26 (evening): UAT row 18 cause found: staging numbers repeated headings but does not count the H1 (examples in `reports/uat-retest-2026-11-26-rows-18-47.csv`). Row 47 test (user): EDISIM 6.21.0 split `<h2>` in a table joined to one line, Foresight PR #4 merged to `wip` (b69d0130); DOCOPS-344 note; staging check after the build.
- 2026-11-26 (UAT retest, browser): `scratch/uat_retest.py`; comments in `reports/uat-retest-2026-11-26.csv`. DOCOPS-338 note: TIBCO 8, 11, 14, 15, 16, 19, 33, 44, 46 fixed; 17 and 18 (en dash, repeated headings) not fixed; 2, 3, 43 by hand; 47 still empty. DOCOPS-150 note: IBI 9, 13, 16-19 fixed; 11 partly (Installer 9.3.5 still empty). New: A-Z shows `tibco-businessconnect-ce-cmi-protocol`. Production list v3 drafted; the 8 dropped-text repos held (user).
- 2026-11-26 (production list v3, draft): Digital Platform's new rule (no major content issue; AEM-side issues do not block). `scratch/production_readiness.py` sorts each version's latest findings into content vs AEM side (`reports/production-readiness-2026-11-26.csv`). Draft `reports/production-list-v3-2026-11-26.md`: 18 guide repos + 15 resources ready; 8 with dropped-text gaps held (user: major; DOCOPS-370/336/373 to fix and re-check); FOCUS moved to ready (pictures are AEM placeholder though links match files on wip: AEM side, IBI row 10); DI-ISM and Reporting Server held, to confirm; WebFOCUS check running. Not sent yet.
- 2026-11-26 (Phase 95): DOCOPS-249 note: faster staging checks built (English-only batch lines, `--refresh-rebuilt`, `--changed-only`, lighter text comparison; tests pass; FHIR 1.0.1 trial 1 request). WebFOCUS batch rewritten as `cache/weekend/i2-en.txt` (50 left), lane plan points to it; restart with the user. Translations checked later (user).
- 2026-11-26 (UAT sheet, 11:22 download): Go-live moved to Mon 14 Dec, old site off Thu 31 Dec (user); `config/status-areas.yaml` and closeout plan updated, decisions now dated by weekday; status page published @29, DOCOPS-280 note. Sheet: TIBCO 18 open (4 Critical), IBI 6 open; Completed waiting on our retest TIBCO 14, IBI 7 (staging fetch blocked in this session; retest to the user). DOCOPS-344 note: row 47 EDISIM table has no blank lines in our file (`uat-retest-2026-11-26.csv`).
- 2026-11-26 (R008 check): `scratch/fix_probe.py` gained an `r008` check (page not empty); 162 R008 pages registered. DOCOPS-344 note: 51 pass, 22 not rebuilt (Foresight 5.5.0/EDISIM 6.21.0, Offer and Price Engine 6.0.0, ibi FOCUS 9.3.x), 3 empty after rebuild (2 under duplicate product `tibco-product-and-service-inventory-2-1-0`, removal decision pending with the user; 1 BW plug-in Oracle Fusion 6.0.0 page to trace), 86 not in the staging menu (unfiled or under heading rows, DOCOPS-351).
- 2026-11-26: staging spot-checks, each closed with a dated note: DOCOPS-313 (eFTL 7.1.0 single labels), 349 (EMS default topic back in 10.4.0/10.5.1), 354 (FTL 7.1.3 301.yml 747 page rows on wip; staging redirects under DOCOPS-322), 360 (Reward 22.2.0/22.3.0 show `&amp;` as in source), 343 (EMS 10.5.1 appendix B served in full, target present), 362 and 363 (BE 6.3.2/6.4.0 code-heading target present; FIG_ bookmarks are a source gap). Left: DOCOPS-366 (re-run), 388 and 344 (rebuilds, R008 check).
- 2026-11-25 (staging check): DOCOPS-381 → Done (MMS guide served for Streaming 11.2.0/11.2.1) and DOCOPS-364 → Done (Control Plane 1.21.0/1.22.0 served, ActiveAspects 404). Notes on DOCOPS-388 (R007 214 pass; BPM 4.2.0 still Nov 14 and BE 6.3.2 + 1 EMS 10.5.1 page served old: rebuild needed from Digital Platform; Streaming 'not served' was the probe's folder-path address, staging serves Streaming at menu addresses) and DOCOPS-344 (R005 190 pass, 0 fail; 122 not served are pages under heading rows, DOCOPS-351; R008 not yet re-checked). `scratch/fix_probe.py` builds addresses from the folder path, so it misreports pages that staging serves at a menu address.
- 2026-11-25 (writer onboarding, rehearsal): Note on DOCOPS-398: Copilot review on PRs into `wip` (bw-plugin pilot); rehearsal as a writer-level account before any session, training dates follow its exit.
- 2026-11-25 (writer onboarding, later): Note on DOCOPS-398: repo setup moves to the user as admin; CODEOWNERS by GitHub team per family; AI section and session added (Copilot and Claude Code approved, GitHub and Atlassian MCPs).
- 2026-11-25 (writer onboarding): DOCOPS-398 created under DOCOPS-7 (Backlog, 2 SP, due 11 Dec): training plan, branch model and handbook for writers; plan `docs/writer-onboarding.md`, waiting for approval.
- 2026-11-25 (later): 13 tool-improvement sub-tasks closed Won't Do with a dated note each (DOCOPS-76, 77, 99, 100, 103–107, 116, 117, 130, 220; not needed for 30 Nov go-live, user); their stories DOCOPS-101 and DOCOPS-114 → Resolved. Kept open: DOCOPS-327, 367 and the converter/verify bug fixes under DOCOPS-96.
- 2026-11-25: DOCOPS-254 and DOCOPS-385 → Done with a dated note each (Spotfire work handed over; not on our staging, so no direct check; new issues if a check or update is needed later, user). DOCOPS-283 (Spotfire ZIP backup) left open.
- 2026-11-24 (redirect retest): DOCOPS-322 note. Retest of the 20 Nov addresses plus the `doc/<sub>/html/` form, with landing files from the bundles (`landing-files-2026-11-24.csv`). `Default_CSH.htm` dropped (not used, user). 78 of 295 pass. Regressions: BW 5.16.1 and RA 5.12.4 go to the product page; BCCE ebXML 1.3.0; Foresight; SFTP/AI old help form. 24 UAT rows (`uat-rows-regressions-2026-11-24.csv`) and the Digital Platform message (`dp-message-2026-11-24.md`) are ready for the user to send. Staging now marks no-match addresses with `?resolutionError=` (scoring updated).
- 2026-11-24 (late): Note on DOCOPS-387 (API reference old → new list for Digital Platform: `reports/api-reference-entry-points-2026-11-24.csv`, 163 references in 63 migrated TIBCO versions; all old pages live; ActiveSpaces Go reference 404 on staging; MDM 10.0.0 and ActiveAspects 1.0–1.2 not on the new site). Still Backlog; hand-off to Digital Platform pending.
- 2026-11-24 (00:15): Notes on DOCOPS-344 (R008, Phase 94: headings that skip a level make AEM serve the page empty; 162 pages, merged 23 Nov), DOCOPS-360 (R006 applied and merged: 159 places, 44 versions, 11 repos), DOCOPS-388 (R007 on wip in all 9 repos; fix-test 90 pass where built), DOCOPS-379 (MCP Client 5.0.0 and Hybrid Integration 3.11.0 added and merged; Graphical ActiveSpaces to Messaging, off), DOCOPS-313 (weekend merges complete: Platform, BW plug-ins, Streaming, WebFOCUS in steps; Streaming API references 23:04), DOCOPS-346 (UAT TIBCO rows 28-31 served, closed). Production lists v1 (22 Nov) and v2 (23 Nov) sent.
- 2026-11-21 (15:30): DOCOPS-387 created under DOCOPS-10 (API reference old → new addresses for Digital Platform, 0.5 SP) and DOCOPS-388 (API reference links as repo paths, R007, 0.5 SP; Phase 93). R007 applied and pushed on `content-fix` in 9 TIBCO repos (3,269 links, 47 versions; validate clean for the rewritten links). `ibi2-a` triaged (Client 9.3.4/9.3.5). Weekend runner built (`reports/weekend-schedule-2026-11-21.md`).
- 2026-11-21: DOCOPS-360 note: exact R002 census of every ibi and TIBCO repo found 33 places left, all in Container Edition 9.3.7/9.3.8 (skipped on 18 Nov, not undone); fixed, `65a8161` on `content-fix`. Fix-order audit `reports/fix-order-audit-2026-11-21.md`: no later step undid an earlier fix (R001, R002, R004, titles, headings, DV links checked). Phase 91 (sync refuses to undo repo fixes; renumbered from 90 on 21 Nov, user) planned, awaiting approval. Phase 89 step 2: 291 pages / 71 versions; R006 redesigned to work from the census, awaiting approval.
- 2026-11-20 (afternoon): Old issues found finished, closed with a dated note each: DOCOPS-125, 126, 127 (TIBCO conversion waves), 134 (214 re-sync), 217 (Phase 49), 245 (General), 250 (Phase 56), 256 (Phase 58), 274 (Phase 63), 285 (Phase 66). Their Waiting rows removed. DOCOPS-136 → Done (replaced by DOCOPS-338, user). DOCOPS-249 stays open: WebFOCUS is checked again after its `content-fix` reaches `wip` (user). Tool repo: `master` fast-forwarded locally to `content-fixes` (f90ef87, not pushed); the 7 `fix/*` branches deleted (their changes are in `content-fixes`). Phase 89 planned (DOCOPS-322 maps, DOCOPS-360 R005), awaiting approval.
- 2026-11-20 (14:20): merge schedule proposed (closeout plan, Today: 9 PRs, ~366 builds; awaiting Digital Platform). Row 1 merged on the user's go-ahead: 4 TIBCO resources repos (BE #2, Fulfillment/General/MFT #1), folder renames only, 7 archive folders. DOCOPS-313 note. 15:27: row 2, BusinessWorks PR #1 merged (10 versions + 3 removed); DOCOPS-313 note. 17:27: ibi brought forward: Reporting Server #3, FOCUS #4, Container Editions #4 merged (40 builds); `ibi2-a` cut after Client 9.3.5, WebFOCUS merges when it ends; DOCOPS-150 note. 18:40 staging probe (`scratch/stg_probe_merge.py`): BusinessWorks 20 of 20 kept versions rebuilt (3 removed ones gone), except SmartMapper Enterprise Server 6.0.0/6.0.1 not served (62-character folder; its Phase 80 rename is still `pending move` in `config/publish-names.yaml`); Container Editions 22/22; Reporting Server 3/9 (2 partly); FOCUS 0/9; renamed archive pages not confirmed (address form unknown). SmartMapper short folder applied on `content-fix` (BW `d5b0fe1`, resources `9933a61`; validate clean; `publish-names.yaml` line activated); 21:39: merged to `wip` on the user's go-ahead (BW PR #2, resources PR #1; 2 builds); DOCOPS-313 note. 22:35 probe: SmartMapper 6.0.0/6.0.1 live at the short folder (all 4 doc classes, Nov 20); Reporting Server 9/9 live; FOCUS 0/9 (still Nov 13, 5 h after PR #4: stalled, Digital Platform's side). Re-check `fix7-recheck` 3/15 done; WebFOCUS Client 9.3.5 check ~6 h and running. 23:26 `fix7-recheck` done (15/15; 8 versions now understood). 00:50: cause of AEM's empty pages found: leftover `<madcap:…>` tags (314 pages, 71 versions, 14 repos); Phase 90 approved (test on Reward first): R005 built (tests pass), Reward 22.3.0 fixed (8 pages) and merged to `wip` 01:28 (General PR #1, 1 build); staging look pending (still Nov 13 at 03:00). User: fixes for all: R005 committed on `content-fix` in 14 repos (302 pages; Spotfire DV left out, 3 versions), EMS xrefs as links; TRA 5.12.4 restored (`6c35556`: second note + 3 note icons; converter gap: two-row icon tables); triage entries for Hawk/Activation/menu order added, DOCOPS-386 created (menu order, 0.5 SP); `wip` merges await the user; 10:47 Reward 22.3.0 shows content (user): 12 repos merged (~49 builds), DOCOPS-344 note; 10:57 FOCUS 9/9 live after Digital Platform re-triggered it (their staging queue took 2 MB per change set; FOCUS's was ~20 MB, limit raised to 20 MB); Reward 22.2.0 and EMS 10.5.0 rebuilt, iProcess not yet. Platform's pending change is 11,247 files, far over 20 MB: ask DP before the big merges. triage of the 7 repos held for EMS/Reward, the rest to record.

- 2026-11-20 (afternoon, later): DOCOPS-280 note: health light per business unit on the status page (weakest of converted, in the repositories, checked, findings understood; open Critical/High UAT rows = at risk), published @15. DOCOPS-338 note: EMS 10.5.1 Pulsar page links fixed on `content-fix` (`48cb601`), PR #2 to `wip` approved by the user and merged (`dc81eb5`), 1 version = 1 build; staging check pending.
- 2026-11-20 (afternoon): UAT retest of rows Digital Platform marked Completed (`reports/uat-retest-2026-11-20.csv`, from the user's .xlsx download). DOCOPS-338 note: TIBCO rows 10, 12, 24 fixed (to close); 7, 9, 13 fixed (9 and 13 confirmed by the user in the browser: the anchor fix runs client-side); EMS 10.5.1 has 2 links of ours shown as plain text (to fix); row 2 not retestable. DOCOPS-150 note: IBI rows 2–7 all fixed (to close); new row suggested for header links to tibco.com. The user updates the sheet.
- 2026-11-20 (10:35): DOCOPS-383 → Done (Phase 85 re-check batch `ibi2-fix`: 18 versions, 0 refusals; the 10 refused versions now have complete results). DOCOPS-150 note: ibi checks resumed; the last 22 WebFOCUS versions (`ibi2-a` lines 54–75) started 10:33, one slot. WebFOCUS `content-fix` is not on `wip` yet. Client 9.2.8 and AI Assistant 9.3.81 (patch release of 9.3.8) checked: both clean, PDF-only. Triage after the batch.
- 2026-11-20 (10:16): DOCOPS-336 note: all 11 PR #3 versions rebuilt on staging within the hour (Last published Nov 20, doubled titles gone on sampled pages). The new menu title does not show in the breadcrumb or PDF name.
- 2026-11-20 (later): DOCOPS-336 note: ibi DI/ISM repo `content-fix` → `wip` by PR #3 (merge commit `a7d816e`, user-approved; first ibi `wip` push since the 16 Nov freeze). 5 commits (letter case, menu titles, R002, DI and iWay headings), 11 versions = 11 builds. Staging check pending.
- 2026-11-20: DOCOPS-336 note: ibi iWay Service Manager 9.2.0/9.3.0 heading fix pushed to `content-fix` (201bfca), same patch route; doubled titles 15 → 1, 49 files (47 pages, 2 redirects.yml with section names only). 36 products left.
- 2026-11-19 (afternoon): DOCOPS-336 note: ibi Data Intelligence (5 versions) heading fix pushed to `content-fix` (f140acd) as a heading-only patch (`scratch/heading_patch.py`, Phase 76 step 6), not `sync`, which would have undone the repo-only fixes. Skipped levels 87 → 0, doubled titles 87 → 1. 37 products left.
- 2026-11-19: C:/tmp cleanup deleted `C:/tmp/zip-backup` (DOCOPS-282/283 scripts and ledgers). Scripts rebuilt from session logs; ledgers rebuilt from the Drive listing: TIBCO 1,962 done + 29 not-required + 30 not backed up (`tibco-not-backed-up.csv`); Spotfire 78/80 (`spotfire-not-backed-up.csv`). No Jira change.
- 2026-11-21: DOCOPS-322 note: Phase 88 browser run, 86 of 310 pass. Findings in `reports/redirects/findings-2026-11-21.md`, UAT rows in `uat-rows-2026-11-20.csv`. Redirects area set to at risk; Digital Platform to answer by Tue 24. /pub/ chosen over /emp/ for Go URLs with both (DOCOPS-279, user 20 Nov). Retest after the release 2 merge to wip.
- 2026-11-20: DOCOPS-385 created under DOCOPS-7 (Phase 87, DV one structure, In Progress, 1 SP); notes on DOCOPS-254 (Japanese DV published 19 Nov) and DOCOPS-385. DV `wip` pushed b7d0eed5..5e4ac3a1 (restructure of 8.9.0/8.8.1/8.8.0 + Japanese). Team report `reports/dv-menu-changes-2026-11-20.md`; DOCOPS-385 → Done once the DV team has it.
- 2026-11-19 (late morning): DOCOPS-382 → Done (hand-over note sent by the user; Workbench 14.1.0 dropped, Statistica `bb3e518e`). DOCOPS-254 note: English done, stays open for DV Japanese. DOCOPS-383 created under DOCOPS-10 (Phase 85, In Progress; DOCOPS-338 is itself a sub-task).
- 2026-11-19 (morning): DOCOPS-382 note: Statistica (`0084f280`) and DV (`b7d0eed5`) pushed to `main`; hand-over note `reports/spotfire-handover-note-2026-11-19.md`; stays In Progress until the note is sent. ibi overnight triage `reports/verify/triage-ibi2b-2026-11-19.md` (not yet applied; 10 versions invalid from staging 429s); ibi checks paused by the user.
- 2026-11-18 (evening): DOCOPS-382 created under DOCOPS-7 (Spotfire hand-over, 1 SP, due 19 Nov; component not accepted by the API); notes on DOCOPS-382 and DOCOPS-254 (264 DV links restored). The two Spotfire 'on hold' rows are closed by it (Statistica `d34eb6cd` released; DV was published 26 Oct, not empty).
- 2026-11-18 (afternoon): dated notes on DOCOPS-344, 374, 347, 322, 360, 150 (ibi batch 2, first 58 versions triaged: 0 lost; 44 entries in `config/verify-triage.yaml`, `--retriage`, status page @11). No new issues. R2 overnight pushes checked on staging at 13:15: 2 of 19 partly built, 17 not (`reports/verify/wip-push-check-2026-11-18.md`; list for Digital Platform `reports/wip-pushes-2026-11-18.md`); note on DOCOPS-313 due once they build. ibi batch 2 still running (`cache/overnight/ibi2-{new,a,b}`); the next triage covers the rest.
- 2026-11-18: DOCOPS-381 created under DOCOPS-7: the Streaming MMS guide (11.2.0/11.2.1) was never converted. Source is the writers' Markdown at the release tags; Phase 84 approved, built and pushed to `content-fix` the same day (In Progress, note posted).
- 2026-11-18 (morning): DOCOPS-370, 372, 374 Backlog → In Progress with dated notes (fixes out with R2's overnight waves); snapshot refreshed and status page republished (@9). DOCOPS-379 created under DOCOPS-6 for the delta migration (Δ1, Δ2, Δ3 on 27 Nov; 1 SP, due 27 Nov, In Progress).
- 2026-11-13 (night):
  - DOCOPS-364 In Progress: K1 (1,166 decisions in the catalog, all checked) and K3 downloads (27 on disk) done; notes.
  - DOCOPS-366: two more checker fixes merged (Statistica 14,025 false missing pages now 1), note.
  - DOCOPS-367: depth rule measured; EMS 10.5.1 plan approved as Phase 78, notes.
  - DOCOPS-280: status page note (no SP added).
  - R1 started (9 repos on `wip`) and then stopped: staging did not rebuild in 2 h; question for Digital Platform in the close-out plan's Today.

- 2026-11-12 (afternoon) — Fixes built on branches, nothing merged:
  - 349, 354, 360, 343/362/363 and 366: In Progress, each with a dated note.
  - 353: noted as mostly ours, via 360.
  - New: DOCOPS-365 (BW plug-ins published incomplete, 0.5) and DOCOPS-366 (checker false findings, 0.5).
  - Notes on 344, 351 and 364. 346 renamed: Streaming and 61 BW plug-ins not served; Critical.
  - BW and BE 6.3.2 wave triaged: 67 versions to `logged`. The triage entry on DOCOPS-271 moved to DOCOPS-322.
  - Statistica newest and EMS 10.4.0 (now `logged`) checked.

- 2026-11-12 — Close-out plan (`docs/closeout-plan.md`) agreed: overnight batches per product (`scratch/overnight.sh`), spread-out R1 on Fri 13,
  UAT sheet rows from triage; Jira guardrails (plan §8a); DOCOPS-364 created (Karan's list, 1 SP, Backlog); DOCOPS-338 note; Karan's list final for 1,166 Integration versions (27 add, 80 remove). Batch 1 (BW plug-ins, newest): 26 of 80 checked, 54 skipped (no original on disk); Batch 1b started.

- 2026-11-12 — DOCOPS-361 → Done (0.25 SP), note: BE 6.4.0 and Scribe `logged` after the re-run; BE 6.3.2 one menu entry left.
  AEM report list (`reports/verify/aem-content-missing.csv`, wip links); 22 TIBCO repos have content-fix ahead of wip, merge awaits the user.
- 2026-11-12 — Small-family wave (Scribe, BusinessEvents, Cloud): DOCOPS-360–363 created under DOCOPS-96 (AI & CI by edit; 361 In
  Progress, fixed); DOCOPS-344 widened to pages served nearly empty (renamed, note); DOCOPS-351 note (BE). Flogo PAYG `logged`; BE, Scribe re-run.
- 2026-11-15 — DOCOPS-367: EMS 10.5.1 new layout pushed to wip (4e31308), merged with Digital Platform's wip commits. DOCOPS-360: R002 committed locally in 23 TIBCO repos (36,204 changes). DOCOPS-370: fix merged (42e7c31), 73 versions re-converting. Speed-up merged (c40d244: parallel verify fetches, parallel-safe catalog, 3 batches).
- 2026-11-14 — Created DOCOPS-370 (ours, 1 SP, list content dropped), DOCOPS-371 (Digital Platform, samp/var dropped; fallback built, off), DOCOPS-372 (Phase 80, 1.5 SP, folder names ≤50). Notes on DOCOPS-346 (not-served list; cause = 50-character cut; 9 genuinely missing), 344 (92 empty-article pages), 347 (pictures traced), 343 (follow-up fix), 367, 360. Batch 2 triage merged (44 versions moved). Data Management repos renamed to hyphens on GitHub (Cloud Run). UAT rows: reports/uat-sheet-rows-2026-11-14.csv (6 Critical rows, pasted by the user).
- 2026-11-13 — TIBCO Drive backup: 23 ZIPs the user downloaded by hand were uploaded with checksums verified (`C:/tmp/zip-backup/upload_hand.py`; MDM GDS ZIP 1-1-0 filed as 1.1.1, which the user confirmed is the same package); 29 versions marked `not-required` in the ledger, which the backup script now counts as finished. 1,985 of 2,018 done; 33 left. DOCOPS-360: the `&lt;` test renders correctly on staging (FTL 7.3.0); backslash in normal text is the same kind (Foresight test page 53c7ee8). R1 group 3 is visible; iProcess and BusinessConnect pushed to wip at 14:55.
- 2026-11-12 — Team requirements logged under DOCOPS-7 (Content Migration, label `team-requirement`): DOCOPS-355 Messaging
  Docusaurus (0.5, In Progress), 356 iProcess offline HTML for CHM (0.5, Backlog, Dec), 357 Scribe redirects from help.scribesoft.com
  (0.5, Backlog), 358 Streaming build hand-off + ModelOps to confirm (0.25, In Progress), 359 PRISM / build-script integration (1, In Progress).
- 2026-11-12 — Spotfire ZIP backup script for DOCOPS-283 (`C:/tmp/zip-backup/run-spotfire-backup.bat`): 80 non-retired versions to
  https://drive.google.com/drive/folders/1eSc3bHEYg15TUxTvBPMhyHoKB5OTJkU5 (workspace ZIPs uploaded and kept, 37 fetched). Run by the user.
- 2026-11-12 — Testing plan around go-live (23 Nov, maybe 25–26; old site off 30 Nov) saved to `reports/uat-plan-2026-11-12.md`.
  Backup gaps measured (no Jira change yet): TIBCO 1,933/2,015 on the drive; Spotfire 43 on local disk only; ibi on Google Drive
  (https://drive.google.com/drive/folders/1twC6LtZl7xnIYQkkvaXutL0d3PmtFX_F; user, 12 Nov; DOCOPS-281 noted, open until the count is confirmed).
- 2026-11-12 — DOCOPS-352 → Done (0.5 → 0.75 SP), note. FTL re-run: all 12 FTL/eFTL versions `logged`. Status report by BU
  saved to `reports/migration-status-2026-11-12.md`.
- 2026-11-12 — DOCOPS-352 (In Progress, 0.5 SP), 353 (0.25), 354 (0.5) created under DOCOPS-96, AI & CI by edit; DOCOPS-351 note
  (FTL: some pages under heading rows 404). FTL wave: 12 versions `lost`; shared-topic moves accepted, catalogs and dead bookmarks `source`.
- 2026-11-11 — DOCOPS-351 created under DOCOPS-96 (Backlog, 1 SP, AI & CI by edit): pages under a heading row hidden from the
  staging menu. EMS wave done (7 of 7 on staging verified, all `logged`); duplicate Appendix B menu rows accepted.
- 2026-11-11 — DOCOPS-350 → Done, note: EMS 10.5.1 re-checked on staging after the fix, false `TEXT_DROPPED` gone,
  version now `logged`. Only Data Virtualization's kinds remain unlogged (deferred by the user).
- 2026-11-11 — DOCOPS-349 (Backlog, 0.5 SP) and DOCOPS-350 (In Progress, 0.25 SP) created under DOCOPS-96, AI & CI by edit:
  EMS dropped `default.htm` topic, logged; verify misreading escaped brackets, fixed before the waves. `#Using` = source.
- 2026-11-11 — DOCOPS-336 note: Foresight Instream (3 versions) re-merged, headings only, published to
  `content-fix` (36cdd76), pushed. 38 products left.
- 2026-11-11 — DOCOPS-343–348 created under DOCOPS-96 (Backlog, `docushift` `verify-issue` `tibco`, AI & CI by edit; SP
  estimates 0.5/0.25/1/0.25/0.5/0.5): the pilots' issue kinds, logged in `verify-triage.yaml`; `--retriage`: 3 versions → logged.
- 2026-11-11 — DOCOPS-338 created under DOCOPS-96 (1 SP, AI & Content Intelligence, `docushift` `tibco` `ibi`;
  component set by edit), In Progress: Phase 77, verify every published version, log issues by kind, fix later.
  Tool built (logged status, `--retriage`, ISSUES list, progress). DOCOPS-257 note: AEM link-target list sent.
- 2026-11-11 — DOCOPS-336 note: ibi WebFOCUS Client (9 versions) re-merged, headings only, published to
  `content-fix` (efd0cca1), pushed. 39 products left.
- 2026-11-11 — DOCOPS-257 → In Progress, note: TIBCO staging probed (same layout as ibi), 5 staging pilots run; findings are
  merged-page section rows the staging menu does not list (accepted, user to ask AEM). Menu fix planned.
  Streaming left out: its staging pages reported to AEM by the user. Later: staging menu compared by page only;
  link targets listed in `reports/verify/anchor-targets.csv` (with old URLs); all cases reported to AEM by the user.
- 2026-11-11 — DOCOPS-336 note: ibi WebFOCUS Reporting Server (9 versions) re-merged, headings only, published to
  `content-fix` (8452d4e3), pushed. 40 products left.
- 2026-11-09 — DOCOPS-336 note: Activation Service re-merged (1.1.0 one page per step; 1.0.0 headings only) and
  published to TIBCO General `content-fix` (1bbe4b6), pushed. 41 products left.
- 2026-11-09 — DOCOPS-337 created under DOCOPS-10 (0.25 SP, Content Migration, `docushift` `tibco` `ibi`; component
  set by edit) and Done: webhook on the TIBCO and ibi UAT issues sheet posts new issues to the Digital Platform Google Space.
- 2026-11-09 — DOCOPS-336: Phase 76 built (heading rule, version-scoped `keep_separate`, Activation Service 1.1.0
  split); pilot on 4 versions: no page moved except the approved split, doubled headings 580 → 2. Runs pending.
- 2026-11-09 — DOCOPS-336 created under DOCOPS-75 (0.5 SP, AI & Content Intelligence, `reframe` `tibco`; component set by edit), In Progress:
  Phase 76 planned — doubled headings on 6,414 reframed pages in 42 products; Activation Service steps split per product. Stricter
  grouping rule and higher page limit recorded in open-issues.md for later.
- 2026-11-06 — DOCOPS-282 → In Progress: TIBCO source ZIPs backed up to the Technical Communications shared drive
  in product batches (fetch → upload → MD5 check → delete local; 14 hand-obtained kept). Batch 1: 27/27. Widened to all
  non-retired versions of in-scope products (2,015), at the user's request.
- 2026-11-06 — DOCOPS-334 created under DOCOPS-7 (0.25 SP, Content Migration, `docushift` `tibco`) and Done: retired
  SAP Solutions plug-in 8.6.0 removed from bw-plugin `content-fix` (75e01d6c), validate 0 errors.
- 2026-11-06 — DOCOPS-333 created under DOCOPS-6 (0.25 SP, Content Migration, `docushift` `tibco`) and Done:
  catalog refresh, 2026-11-05 report adopted, Phase 75 (dates kept when the report has none). f948cb0, 6caa2fe.
- 2026-11-05 — No Jira change: user ruled published pages on staging are not regrouped; re-merge risk (310
  versions on older policy keys) recorded as an accepted known issue in docs/open-issues.md.
- 2026-11-05 — DOCOPS-332 → Done: Phase 74 check reported; Phase 74 makes nothing newly out of date. Wider finding
  (310 merged versions on older policy keys) added to Waiting.
- 2026-11-05 — DOCOPS-332 created under DOCOPS-96 (0.5 SP, AI & Content Intelligence, `reframe`), In Progress:
  Phase 74, automatic layout pin per engine (a0952c0). PDF plug-in 6.2.2 rebuilt to its published pages, map
  pushed (bw-plugin 62d5e854); DOCOPS-331 → Done.
- 2026-11-05 — DOCOPS-331 note: user kept published PDF plug-in 6.2.2; rebuilt files discarded. Regrouping cause
  still to find before the next bw-plugin sync.
- 2026-11-05 — DOCOPS-331 notes, batches 1-4: 20 stale products rebuilt and synced (mainframe 5c31ed5, ems 6f9f728,
  bpm ad26093, foresight eb387da, bw-plugin 27460f10/03324dc6/de92fde8). Issues: BPM 4.3.0 sync access-denied, retry
  OK; PDF plug-in 6.2.2 regrouped, held for review. Stays In Progress.
- 2026-11-05 — DOCOPS-329 and DOCOPS-324 → Done (TIBCO rollout complete; Spotfire on hold). DOCOPS-330 created
  (0.25 SP, Minor, Backlog): Foresight -resources folder. DOCOPS-331 created (0.5 SP, In Progress): rebuild 20
  stale merged products in 4 batches. All under DOCOPS-7, Content Migration, `tibco`.
- 2026-11-05 — DOCOPS-329 note: Spotfire Statistica (push) and Data Virtualization (first publish) put on hold by
  the user until clearer. Foresight -resources folder still to decide.
- 2026-11-05 — DOCOPS-329 note: batch 5 (foresight, businessconnect, bw-plugin) pushed; Statistica committed, not
  pushed (main); Data Virtualization skipped (empty repo). 13 more stale merges; foresight -resources not a clone.
- 2026-11-05 — DOCOPS-329 note: batch 4 (fulfillment, bpm, ftl, iprocess, mft) pushed. Issue: ActiveMatrix BPM
  4.3.0 and BPM Enterprise 5.6.1 merges stale, need `reframe --force`.
- 2026-11-05 — DOCOPS-329 note: batch 3 (ems, messaging, tra, data_management, streaming) pushed. Issue: EMS
  Client for IBM i 8.6.0 merge stale, needs `reframe --force`.
- 2026-11-05 — DOCOPS-329 note: batch 2 (flogo, mainframe, general, hawk, activespaces) pushed. Issue: 3 Mainframe
  2.14.0 merges stale (Substation ES, CICS, IMS) need `reframe --force`.
- 2026-11-05 — DOCOPS-329 created under DOCOPS-7 (1 SP, Content Migration, `tibco`), In Progress: Phase 72 TIBCO
  rollout in 5 batches. Batch 1 (adapters, scribe, businessevents, businessworks, platform) pushed. Issue: Adapter for
  Database (BS) 1.3.0 needs `reframe --force`.
- 2026-11-05 — DOCOPS-328 created under DOCOPS-149 (0.5 SP, Content Migration, `ibi`) and → Done: Phase 72 ibi
  rollout; DOCOPS-327 created under DOCOPS-96 (0.5 SP, AI & CI), Backlog, due 2026-11-28: sync keeps hand-added files.
  DOCOPS-324 note: stays open for TIBCO. (Two Jira calls hit a connection error; checked, no duplicate.)
- 2026-11-05 — DOCOPS-324 note: Phase 72 ibi rollout done (7 repos, 123 version maps, 0 product-level left);
  sync KeyError fixed mid-run (0cc3c99); translated csh.yml rooted too (user's choice).
- 2026-11-05 — DOCOPS-324 created under DOCOPS-96 (1 SP, AI & Content Intelligence), In Progress, note: Phase 72
  built (301.yml "old": "new" + DAM rows), FOCUS 9.3.2 pilot pushed (ff43b1cb); rollout next.
- 2026-11-04 — DOCOPS-323 created under DOCOPS-7 (0.25 SP, Content Migration, `tibco`) and → Done: 6 archived versions
  deselected and removed from bw-plugin, businessconnect, mainframe `content-fix` (643 files); FormBuilder 5.3.2 kept.
- 2026-11-04 — DOCOPS-322 created under DOCOPS-7 (0.25 SP, Content Migration, `tibco`), In Progress: URL patterns
  for 96 map-less TIBCO help versions (63 products) collected in a sheet; map rebuild on hold for AEM.
- 2026-11-03 — DOCOPS-123 → Done: whole-scope sitemap run, still 288 products (the docsite lists no more);
  download dry run 738 (sitemap 587, template 77, archive 41, manual 33). 43 map-less products need declared patterns.
- 2026-11-03 — DOCOPS-256 notes: TIBCO pilots Flare, WebWorks, DocBook clean; DITA waits on its 301.yml. DOCOPS-123
  reopened (closed in error: the sitemap feeds 301 maps); redirect rebuild on hold for AEM's 301.yml changes.
- 2026-11-03 — DOCOPS-318 + DOCOPS-313 notes: doubled note labels fixed in 5 published repos on `content-fix`
  (456 files: Foresight, Scribe, WebFOCUS, loc WebFOCUS, loc Reporting Server). German empty notes: open issue.
- 2026-11-03 — DOCOPS-318 → Done: Phase 71 runs (user); local doubled note labels folded, Streaming re-sync
  byte-identical to published, nothing to commit.
- 2026-11-02 — DOCOPS-318 created under DOCOPS-11 (0.5 SP, AI & Content Intelligence), In Progress: Phase 71,
  converter takes an authored note label (no doubled `Note:`/`Notes:`); built, runs pending.
- 2026-11-02 — DOCOPS-317 → Done: 8 DocBook menus published to streaming `content-fix` (ecff12b), verify 0
  missing entries. Re-convert doubles a note label in 8 `monitorapi.md`: not published, follow-up to plan.
- 2026-11-02 — DOCOPS-317 created under DOCOPS-11 (0.5 SP, AI & Content Intelligence), In Progress: Phase 70,
  DocBook keeps nested TOC sections; built, 8-version run pending. DOCOPS-256 note: verify pilot fixes built.
- 2026-11-02 — DOCOPS-256 → In Progress, note: Phase 58 step 8 (no staging) built: old-TOC readers for DITA,
  WebWorks, DocBook. Local pilot trial: DocBook drops 101 nested TOC sections in Streaming 11.1.3 (converter).
- 2026-11-02 — DOCOPS-316 created under DOCOPS-7 (0.25 SP, Content Migration, `tibco`) and → Done: 16 retirement-announced
  BW plug-in versions removed from bw-plugin `content-fix` (3178f344), validate 0 errors. 25 deselected versions still published, for review.
- 2026-11-02 — DOCOPS-188, 187, 123 → Done (re-runs already done in October; nothing selected waits to download);
  DOCOPS-120 → Done (family review finished), DOCOPS-130 → In Progress. Notes on each.
- 2026-10-30 — DOCOPS-313 note: R001 on all remaining TIBCO families, pushed to `content-fix` in 18 repos. No TIBCO
  version needs R001 (500 fixed, 95 none); 40 notes in 16 pages left for a hand edit (bad code fences).
- 2026-10-30 — DOCOPS-313 note: R001 MFT (3b5cfdd) and Data Management (4ea48bb) pushed to TIBCO `content-fix`.
  184 versions / ~23,700 notes left; MFT Platform Server `access-control.md` x6 left for a hand edit.
- 2026-10-30 — DOCOPS-313 note: R001 Streaming (1cfa47a) and BPM (3330ac5) on new TIBCO `content-fix` branch, created
  from `wip` and pushed in all 41 TIBCO repos with a `wip` (AEM now uploads from `wip`). 206 versions / ~30,500 notes left.
- 2026-10-30 — DOCOPS-313 → In Progress, note: R001 BW plug-ins pushed to bw-plugin `wip` (41c7d31a), 205 versions
  + 34 deselected, 23,539 notes. Census: 225 TIBCO versions / ~46,400 notes left. Oracle Fusion 6.0.0: 3 notes left (bad fence).
- 2026-10-30 — DOCOPS-313 created under DOCOPS-7 (1 SP, Content Migration, `tibco`), Backlog: R001 for all TIBCO
  families in one issue (user's choice); census 2026-10-23: 431 versions, ~50,100 notes, 22 families.
- 2026-10-30 — DOCOPS-310 created under DOCOPS-7 (0.25 SP, AI & Content Intelligence, `ibi`) and → Done: App Studio
  9.2.8 PDF-only, synced, validate 0 findings, pushed to WebFOCUS `content-fix` (92676b5d). No version left unconverted.
- 2026-10-30 — DOCOPS-302 → Done (note with counts): Scribe Online first published to en-us-tib-scribe-userdocs
  `main` + `wip` (e3418fe), 288 pages, validate 0 errors; Azure ADLS Gen2 6.0.0 to bw-plugin `wip` (c819a786), 21 pages,
  0 findings. Scribe 301.yml (375 rows, help.scribesoft.com) waits on that host's transfer.
- 2026-10-30 — DOCOPS-302 created under DOCOPS-7 (0.25 SP, AI & Content Intelligence), In Progress: Scribe Online
  filed from a hand-obtained ZIP, Azure ADLS Gen2 plug-in 6.0.0 re-downloaded; both Flare, converted (470 / 55 pages).
  DOCOPS-120 comment: Amazon Redshift plug-in 6.0.0 made ineligible.
- 2026-10-30 — DOCOPS-292 → Done, DOCOPS-135 → Done (notes with counts); DOCOPS-134 note, transition blocked; DOCOPS-125
  counts note. TIBCO re-sync pushed to `wip` in 24 repos (14 new `wip`; Data Management x2 and General resources first
  published, `main` + `wip`). Validate per product: 211, 0 new errors.
- 2026-10-29 — DOCOPS-297 → Done, DOCOPS-122 → Done (9 of 9): BPM 4.2.0/4.3.0 help re-merged, synced, validate 0
  errors, pushed to `wip` (bpm-userdocs 98790f5); 311/251 pages shortened, longest 259. Selected TIBCO: 514 synced.
- 2026-10-29 — DOCOPS-297 created under DOCOPS-12 (0.5 SP, AI & Content Intelligence, `reframe` `tibco`), In
  Progress: Phase 69, BPM guide folders shortened + reframe limit 259; built, run pending. Component set by edit.
- 2026-10-29 — DOCOPS-292 note: ibi re-sync after unfiled help entries dropped; pushed to `content-fix` (Focus
  e1f1d021, WebFOCUS 95a86c00, RS 4512e1fa). RS 9.2.8 is PDF-only, published. The 2 WebFOCUS Client warnings are 9.1.0/9.1.1 help
  `.war` ZIPs (~500 MB); user kept both versions PDF-only.

- 2026-10-29 — Phase 68 ibi run: maps rooted in 5 repos, pushed to `content-fix` (WFCE d96e0cc, DI/ISM 80247ae, Focus
  44be2105, WebFOCUS f6e0c87e, RS 05ce789c). Left: DI 1.1.0/1.2.0 (stale merge), TIBCO run. No Jira change yet.
- 2026-10-29 — DOCOPS-292 created under DOCOPS-96 (0.5 SP, AI & Content Intelligence), In Progress: Phase 68,
  `301.yml`/`csh.yml` targets as repo-rooted `.md` paths (AEM request); built, sync runs pending. Component set by
  edit; create rejects it.
- 2026-10-29 — TIBCO repos: `wip` pushed (main untouched) in businessevents, tra, bpm, bpm-resources, bw-plugin
  userdocs; Business Studio 5.6.0–5.7.0 case-object page renamed (260 chars); path limit now 259.

- 2026-10-29 — DOCOPS-122 note: Phase 67 built (API refs publish past 260); Service Grid 3.4.3/3.4.4 synced in full.
  8 of 9 resolved; BPM parked. Repo changes uncommitted.

- 2026-10-28 — DOCOPS-122 note: 7 of 9 failed/out-of-date TIBCO versions published (EDI x2; BusinessEvents EE
  6.4.0/6.3.2 and Runtime Agent 5.13.0 via shorter rename-map folders); Service Grid API refs and BPM open.

- 2026-10-28 — DOCOPS-200 → Done: Reporting Server 9.1.0–9.2.7 re-synced (no repo change); all 198 published
  ibi versions synced. `content-fix` pushed in all 8 ibi repos.

- 2026-10-28 — ibi repos: `content-fix` branch created from `wip` in all 8 and checked out; from now on fixes
  go there, never to `wip` directly. No Jira change.

- 2026-10-28 — All ibi repos switched to `wip`; the five merged `phase63-*` branches deleted, local and remote
  (each had 0 commits outside `wip`). No Jira change.

- 2026-10-28 — DOCOPS-200 note: Legacy re-published in the current format (`wip` 9d9f217), 14/14 clean; 9
  unselected Web Query versions removed (dbf87e4). Left: re-sync Reporting Server 9.1.0–9.2.7 (13 out of date
  only from the 27 Oct re-extract). Stays Backlog.

- 2026-10-28 — Verify: a run without `--locale` checks each language on its own state; translated reports
  named per language (Phase 66 follow-up 2, DOCOPS-285). No Jira change.

- 2026-10-28 — Empty version lists left by a withdrawal fixed in sync (Phase 66 follow-up, DOCOPS-285); the three
  Omni user-guides lists removed from Legacy `wip` and pushed. No Jira change.

- 2026-10-28 — Phase 66 verify notes on DOCOPS-259, 260, 262, 263 (stay open: help-page losses); DOCOPS-261
  (Legacy, 14/14 clean) → Done.

- 2026-10-28 — Client 9.3.8 translated menus (~1,069 dead entries per language) triaged as source; open issue
  for the authoring team. No Jira change.

- 2026-10-28 — DOCOPS-258 (Container Editions) → Done: 32/32 clean, help and documents, local check. iWay BAM and
  TPM 8.0.5 clean (already on remote `wip`). Translated folders verified after the fix (23 `lost`, see Verify
  waves). Notes on DOCOPS-259–263 not posted. Pushed: tool 2865b0a (reframe-component), Legacy 46ce249
  (`wip`). iWay BAM/TPM were already on remote `wip` (dabab3e, 26 Oct); the local copy was unfetched.

- 2026-10-27 — Phase 66 runs (no Jira change yet): Omni-Gen/MDM/HealthData 4.3.0 re-synced (release notes to
  release-information, Legacy `wip`, not committed); Reporting Server 9.1.0–9.3.4 and BW EDI 6.3.1 re-extracted;
  ibi verified locally per family (see Verify waves). Notes on DOCOPS-258–263 proposed, not posted.

- 2026-10-27 — DOCOPS-285 created under DOCOPS-96 (0.5 SP, AI & Content Intelligence), In Progress: Phase 66,
  `verify` checks PDF-only versions. Built; read-only probe: ibi 84 clean, 3 lost; TIBCO 77 clean. Extended the
  same day to every version's documents (EMS 7/7, WebFOCUS 45/45 clean in a probe). Runs pending.

- 2026-10-27 — ZIP backup tasks DOCOPS-281/282/283 created. ibi downloaded family by family: 181 of 200 ZIPs on disk
  (~21 GB); the 19 hand-obtained ones are not fetched. General has none eligible. DOCOPS-281 not yet noted or closed.

- 2026-10-26 — DOCOPS-254 note: Data Virtualization 8.9.0/8.8.1/8.8.0 published in the TOC layout with the
  source errors as-is, pushed (1ac1167a); stays In Progress for the team's answer. Verify's "lost" is a false alarm.

- 2026-10-26 — DOCOPS-280 created under DOCOPS-96 (0.5 SP, AI & Content Intelligence) and closed the same
  day: Phase 65 overview page with drill-down and Jira work analytics; note with counts.

- 2026-10-26 — Container Editions `phase63-pilot-wfce-938` merged to `wip` by the user (PR #1, 2c31e9f). All five ibi
  families now on `wip`; staging verify not yet run.

- 2026-10-26 — Four ibi phase63 branches fast-forwarded to `wip`; DOCOPS-274 note. Staging verify not yet run.

- 2026-10-26 — DOCOPS-275 → Done (Phase 64 runs pushed); results noted on DOCOPS-262 and 263.

- 2026-10-26 — DOCOPS-279 created under DOCOPS-9 (0.5 SP, Content Migration), In Progress: Go URL list
  (3,557 rows) in reports/redirects/go-urls-2026-10-26.csv; /emp/ vs /pub/ choice open.

- 2026-10-26 — DOCOPS-275 note: Phase 64 built (0d45fbb); re-runs onto phase63 branches pending.

- 2026-10-26 — Phase 64 approved: DOCOPS-275 created under DOCOPS-11 (1 SP, docushift), In Progress.

- 2026-10-25 — Phase 63 rolled out to the rest of ibi (WebFOCUS, Reporting Server, FOCUS, DI-ISM) on
  phase63-<family> branches: notes on DOCOPS-274; R001 notes and In Progress on DOCOPS-264/265/266/268;
  verify notes on DOCOPS-259/260/262/263.

- 2026-10-25 — DOCOPS-267 note: R001 reaches nested notes; the 3 Container Editions notes fixed (pilot branch
  10d3308); same-day apply reports now accumulate.

- 2026-10-25 — Phase 60 built: DOCOPS-271 note → Done; DOCOPS-270 → In Progress. Container Editions rolled out
  on branch phase63-pilot-wfce-938 (22 versions, R001, all verify clean): notes on DOCOPS-274, 267, 258.

- 2026-10-24 — DOCOPS-271 → In Progress: Phase 60 approved (301.yml presence every run, rows by sample of 10,
  plus the two verify false positives from the Phase 63 pilot).

- 2026-10-24 — DOCOPS-274 note: Phase 63 pilot, WFCE 9.3.7 and 9.3.8 on branch phase63-pilot-wfce-938 (not wip);
  155/155 redirects resolve on disk; staging addresses all change under title names; R001 held for verify.

- 2026-10-24 — DOCOPS-274 note: Phase 63 built (cd939ba, 8acf926) incl. automatic name shortening for
  paths past 260 (all 148 fit); stays In Progress for pilot and family rollout.

- 2026-10-23 — DOCOPS-274 (Backlog, 1 SP, under DOCOPS-11): TOC-shaped folders for the 148 unmerged versions
  (ibi, WebWorks, Streaming, Data Virtualization); only reframe builds them today, and reframe would also merge.
  Planned as Phase 63 (reframe with merging off; parent pages link their immediate children). Approved same day:
  title names, translated help deferred; DOCOPS-274 → In Progress.

- 2026-10-23 — Via docops-plan.csv: R001 per ibi family DOCOPS-264–269 (under DOCOPS-144, 0.25 each), ibi redirect
  lists DOCOPS-270 (under DOCOPS-149, 0.5), tool phases 60–62 DOCOPS-271–273 (under DOCOPS-96, 1 each). All Backlog.

- 2026-10-23 — ibi verification split per family: DOCOPS-258–263 under DOCOPS-149 (0.25 SP each, WebFOCUS 0.5),
  via docops-plan.csv. DOCOPS-258 (Container Editions) In Progress: first wave, 20 versions `lost` from a stale publish.

- 2026-10-23 — DOCOPS-256 note: Phase 58 built (9a3af4d); Phase 59 (repairs) built and logged on it, no new task.
  R001 census: 538 versions / 97,694 notes needed, 18 fixed. DOCOPS-256 stays Backlog until the first wave.

- 2026-10-23 — Phase 55 built (422e406): DOCOPS-249 note (pilot: nothing lost; AEM drops 5 alts). DOCOPS-250 note
  (ibi AI Assistant notes fixed, 7cac70dc). New: DOCOPS-255 (AEM alt text, In Progress, 0.25, under DOCOPS-149),
  DOCOPS-256 and DOCOPS-257 (Phase 58 records/triage and TIBCO readiness, Backlog, 0.5 and 1, under DOCOPS-96).

- 2026-10-23 — Phase 57 logged as DOCOPS-253 (Done, 1 SP, under DOCOPS-11). DOCOPS-148 (translated WebFOCUS,
  1 SP) → In Progress, due 28 Oct: all 27 language builds published to both loc- repos, pushed (main + wip);
  staging check left. DOCOPS-254 (Data Virtualization run, In Progress, 0.25 SP, due 28 Oct, under DOCOPS-7).
  DOCOPS-120 comment: GEMS and Graphical Rendezvous not for conversion.

- 2026-10-23 — DOCOPS-251 (Done, 0.25 SP, under DOCOPS-7): Business Studio BPM 5.6.0/5.6.1/5.7.0 online
  help published after 3 approved folder renames; ActiveMatrix BPM 4.2.0 from a repaired package (case clash),
  all but online help published (111 long-path pages, with 4.3.0). Validate: 0 errors for both.

- 2026-10-22 — DOCOPS-250 note: Statistica notes fixed (6,199 labels in output/ and reframed/, 4,175 in
  en-us-spotfire-statistica-userdocs), pushed as 0114ea66; stays In Progress for staging check and other families.

- 2026-10-22 — Phases 55 and 56 logged under DOCOPS-96: DOCOPS-249 (verify against stg-docs.ibi.com,
  In Progress, 1 SP, due 30 Oct) and DOCOPS-250 (note labels + `fix-callouts`, built, In Progress,
  0.5 SP, due 27 Oct; runs pending, Statistica first). DOCOPS-150 left alone, waits on the Phase 55 pilot.

- 2026-10-22 — DOCOPS-248 (Done, 0.25 SP, under DOCOPS-7): AWS Common Services 6.0.0–6.1.0 reframed and
  published; Oracle EBS 6.1.2, Oracle Fusion Cloud 6.0.0, Files 8.3.0 re-run to publish; one Files 8.3.0
  page pinned shorter in rename-map.csv. bw-plugin sync 0 errors; validate clean.

- 2026-10-22 — Statistica run logged on DOCOPS-128 (Done, 0.5 SP, under DOCOPS-7): on dev input
  Statistics Services out of scope and 22 versions ineligible (461168f); 19 published, 0 validate
  errors. DOCOPS-120 comment added. Publish-gap open issue (1cb344b) has no Jira task yet.

- 2026-10-21 — DOCOPS-247 (Done, 0.25 SP, under DOCOPS-7): last 6 download-failed versions published
  from hand-obtained packages (1e077dd); DOCOPS-147 → Done (ibi DSML 1.0.7). DOCOPS-122 note: 0
  download-failed left. DOCOPS-120 comment: B2B 1.1.0 ineligible.

- 2026-10-21 — DOCOPS-246 note: BPM resources repo, empty on GitHub since 19 Oct, first pushed
  (15a525f, 3,626 files); stale local backup folder removed; no validate errors across BPM.

- 2026-10-21 — DOCOPS-246 (Done, 0.25 SP, under DOCOPS-7): Flogo 3.0.1, FormBuilder 5.3.2, PSI 2.1.0
  and Business Studio CE 4.2.0 from hand-obtained packages; BPM docs repo first pushed (4cc5f3a).
  DOCOPS-122 note: 7 download-failed left. DOCOPS-120 comment: Buildpack for PCF 2.2.1 ineligible.

- 2026-10-21 — DOCOPS-123 note: 4 StreamBase FIX Engine versions re-downloaded, PDF-only, published
  (df0b381, d24b83c); stays In Progress for `catalog sitemap`. DOCOPS-122 note: 12 download-failed left.

- 2026-10-21 — DOCOPS-245 note: Health Essentials Cloud and Patterns 5.7.1 made ineligible, 11 of 11
  published (2dc18e1); still waits on the General resources repo. DOCOPS-120 comment added.

- 2026-10-21 — General run logged as DOCOPS-245 (In Progress, 0.25 SP, due 24 Oct, under DOCOPS-7): 11 of 13
  published after 2 folder renames (1c29b02), pushed to en-us-tib-general-userdocs (a7d2916); 2 held
  as open issues. DOCOPS-120 comment: 52 General versions switched off.

- 2026-10-20 — Platform run logged as DOCOPS-244 (Done, 0.25 SP, under DOCOPS-7): 7 of 7 converted and
  published, 4 folders renamed for long paths (9b9f6d1); pushed to en-us-tib-platform-userdocs (0407104).
  DOCOPS-120 comment: OpenSpirit made wholly ineligible.

- 2026-10-20 — DOCOPS-243 → Done: 5 held iProcess online help sets published after approved folder
  renames; Server Objects (Java) 11.9.0 added by hand; Suite 1.0.0 ineligible, suite page only (a370481).
  Pushed to en-us-tib-iprocess-userdocs (126927e); comment added to DOCOPS-243.

- 2026-10-19 — iProcess run logged as DOCOPS-243 (In Progress, 0.25 SP, under DOCOPS-7): 13 of 18
  converted, 8 online help sets published, 5 held on long paths, 2 packages missing (53ba810);
  DOCOPS-120 comment: 19 iProcess and 23 Platform versions ineligible.

- 2026-10-19 — Mainframe run logged as DOCOPS-242 (Done, 0.25 SP, under DOCOPS-7): 11 of 11 converted and
  published across 7 products (80f7f38); DOCOPS-120 comment: 8 versions ineligible, 3 made eligible.

- 2026-10-19 — DOCOPS-241 note: Redtail 7.5.0 Container Edition guide confirmed and renamed (b9fe2b1).

- 2026-10-19 — DOCOPS-241 → Done: Redtail 7.5.0/6.3.1 online help published after three folder renames
  (9a96b26, f3bff8f).

- 2026-10-19 — Hawk run logged as DOCOPS-241 (In Progress, 0.25 SP, under DOCOPS-7): 7 converted and
  pushed, Redtail 7.5.0/6.3.1 online help held on long paths; DOCOPS-120 comment: 4 Hawk versions
  ineligible (62943c2).

- 2026-10-19 — FTL, ActiveSpaces, EMS and Messaging re-run logged as DOCOPS-240 (Done, 0.25 SP,
  under DOCOPS-7): 31 of 35 converted, 5 ActiveSpaces versions pushed (a0267c6); DOCOPS-120
  progress comment: 7 versions ineligible (0db0b7c).

- 2026-10-17 — DOCOPS-120 comment (2026-10-16 Messaging) extended: resources repo holds nothing
  from the removed versions; downloads pages kept, including for products with no version left.

- 2026-10-16 — DOCOPS-120 comment: ActiveSpaces Kafka and Pulsar connector 1.0.0 eligible
  (0cbe145); Kafka connector retired verdict overridden to GA (cbcf82f).

- 2026-10-16 — DOCOPS-120 progress comment: 14 Messaging versions ineligible (7d20e92);
  13 published ones removed from en-us-tib-messaging-userdocs (06cc7ad, pushed 2026-10-17).

- 2026-10-15 — DOCOPS-120 progress comment: 12 Hawk versions ineligible (f298b81).

- 2026-10-15 — DOCOPS-120 progress comment: MDM 10.0.0 and MDM Studio 5.3.0 ineligible
  (fbcd6f6); 12 retired BPM versions switched off (78e02b3).

- 2026-10-15 — DOCOPS-238 and DOCOPS-239 → Done: MDM 11.1.0/11.0.0/9.3.2 help published after
  renames; Phase 54 dropped 913 and 896 copied pages from MDM Studio 6.1.1 and 6.0.0.

- 2026-10-15 — Data Management run logged as DOCOPS-238 (In Progress, 0.5 SP, under DOCOPS-7):
  online help for 6 of 10 published, MDM 11.1.0/11.0.0/9.3.2 wait on renames. Phase 54 opened as
  DOCOPS-239 (In Progress, 0.5 SP).

- 2026-10-14 — DOCOPS-232 → Done: Phase 52 runs passed (PSC 5.1.0 0 image errors, z/Linux 8.1.0
  published).

- 2026-10-14 — Flogo, BusinessWorks, Fulfillment and MFT run logged as DOCOPS-231 (Done, 0.5 SP):
  38 of 43 published. Phase 52 opened as DOCOPS-232 (In Progress, 0.5 SP).

- 2026-10-13 — Phase 51 and the 6 held Foresight versions logged as DOCOPS-229 (Done, 1 SP, under
  DOCOPS-7); correction note on DOCOPS-228; DOCOPS-120 comment: older MFT versions ineligible (398d550).

- 2026-10-13 — Foresight run logged as DOCOPS-228 (Done, 0.5 SP, under DOCOPS-7): 33 of 39
  published, 6 held; DOCOPS-120 progress comment: HIPAA Validator Desktop 9.0.0–9.2.0 eligible.

- 2026-10-12 — EMS, FTL and Messaging run logged as DOCOPS-223 (Done, 0.5 SP, under DOCOPS-7):
  39 of 44 published; 7 leftover issues in docs/open-issues.md.

- 2026-10-12 — DOCOPS-120 progress comment: retired Gemini, FTL and eFTL versions ineligible,
  14 versions (5dc8f76).

- 2026-10-12 — DOCOPS-120 progress comment: legacy Messaging Monitor, Schema Repository and
  Messaging Manager 1.0.0/1.1.0 ineligible, 20 versions (543601e).

- 2026-10-12 — DOCOPS-120 progress comment: Messaging Bridge (Kafka, Pulsar) end of life, 15 versions
  ineligible (86081fd).

- 2026-10-12 — DOCOPS-120 progress comment: LogLogic decommissioned, all 136 versions ineligible
  (e2e1fc1).

- 2026-10-12 — Cloud family run logged as DOCOPS-222 (Done, 0.25 SP, under DOCOPS-7): 5 of 5
  real versions published. DOCOPS-120 progress comment: newest version only for cloud and
  integration platform (42cdaa4, 195 versions ineligible).

- 2026-10-09 — Last 5 BusinessConnect versions re-run and published (44 of 44). DOCOPS-218 and
  DOCOPS-219 → Done (219 now 0.5 SP for the warning check); DOCOPS-220 created (Backlog, 0.25 SP,
  under DOCOPS-101) for three deferred follow-ups. DOCOPS-217 still In Progress: its edit was blocked.

- 2026-10-09 — Phases 49 and 50 (built, runs pending) logged as DOCOPS-217 (under DOCOPS-96) and
  DOCOPS-218 (under DOCOPS-114); the BusinessConnect run as DOCOPS-219 (under DOCOPS-7, 39 of
  44 published). All In Progress, 0.25 SP each.

- 2026-10-09 — Catalog refresh and the 2026-10-09 end-of-support report (5d8b461) logged as
  DOCOPS-215 (Done, 0.25 SP, under DOCOPS-6). Facebook, Marketo and Twitter plug-ins dropped.

- 2026-10-08 — DOCOPS-120 progress comment: added the pre-2016 ineligibility (3fe7d90) and
  the Service Grid + Container Edition move to bpm (73d111c).

- 2026-10-08 — This session's reconcile and handoff work logged as DOCOPS-208 (Done, 0.5 SP,
  under DOCOPS-101). DOCOPS-120 progress comment brought up to 68a9d11 (22 products
  reassigned, empty families dropped, Flogo below 2.26.0 and 90 retired versions disabled).

- 2026-10-08 — Family/catalog gap check. Created DOCOPS-206 (Phase 48, Flogo retirement) and
  DOCOPS-207 (ibi family regroup, 2026-10-05), both Done, no `retro`. Progress comment on
  DOCOPS-120 lists the TIBCO reassignments so far.

- 2026-10-08 — Full reconcile against Jira, `versions.csv`, phase history. Created DOCOPS-192–200,
  fixed counts (122, 125–127, 129), statuses (87, 120, 187), labels on all run tasks, broken
  DOCOPS-20/21 references (14, 15, 17, 19, 76). Retro rule set to "finished before the current
  month"; 27 retro tasks remain. Shared guide in confluence-mcp updated to match.

## How to log work

- **Where:** DOCOPS-74 Docushift, DOCOPS-75 Reframe, DOCOPS-5 TIBCO runs, DOCOPS-139 ibi runs.
  One sub-task per phase (tool work) or per run (migration work).
- **Labels:** `docushift` or `reframe` on everything; add `tibco` / `ibi` on run tasks.
- **`retro`:** only when the work **finished before the current calendar month**, so it is
  not counted in this month's effort. October work logged in October gets no `retro`, however
  late it is logged. A task spanning months is dated by when its last piece finished; a story
  gets `retro` only if every sub-task under it does. On 2026-10-08 that left 27 retro tasks,
  all finished in September (DOCOPS-13–19, 78–82, 85, 88, 89, 92, 97, 98, 108–113, 118, 119, 193).
- **Counts drift.** A task title that carries a count (versions merged, failed, out of date)
  is true on the day it was written. Re-read `versions.csv` (`_bu`, `_status`, `_sync_status`)
  before quoting a number, and re-check the open run tasks when a run lands.
- **Bulk changes go through `C:\github\confluence-mcp\jira\docops-plan.csv`**
  (`apply_docops_plan.py --dry-run`, then live). The script matches rows without a `ref`
  by parent and title, so **renaming an issue in Jira alone makes the next run create a
  duplicate.** To rename, put the key in the row's `ref` column and the new title in the CSV.
  The script never removes labels; remove them with the Atlassian MCP and in the CSV.

## Phases → Jira

"Folded" means the phase has no task of its own; its work is counted in the task named.

| Phase | Work | Jira |
|---|---|---|
| 1 | Architecture, docs, scaffolding | DOCOPS-13 |
| 2, 3.5, 3.6 | Catalog CSVs, merge, scope exclusions, slug key | DOCOPS-85 |
| 3, 33 | Discovery, docsite sitemap | DOCOPS-84 |
| 3.7 | End-of-support exclusions | DOCOPS-193 |
| 3.8 | `-userdocs` publishing names | folded: DOCOPS-97 |
| 4 | Download, extract | DOCOPS-88, DOCOPS-89 |
| 5 | Conversion driver, engines, detection | DOCOPS-14, DOCOPS-78–82 |
| 6, 36 | Navigation, `toc.yml`, publishing layout | DOCOPS-93, DOCOPS-97 |
| 7 | CLI, findings, reporting | DOCOPS-15, DOCOPS-98 |
| 8–19, 21, 23, 27 | Conversion fixes (code spans, landing pages, WebWorks links, DocBook, tables, classes) | folded: DOCOPS-16, DOCOPS-17 |
| 20 | Reframe engine | DOCOPS-108–113 |
| 22, 35 | Redirect / cutover maps | DOCOPS-94, DOCOPS-131 |
| 24, 25 | Status rows, migration verdict | folded: DOCOPS-98 |
| 26, 28 | Layout pin, subtree merge | folded: DOCOPS-109 |
| 29 | Filename is the URL | folded: DOCOPS-92 |
| 30 | ~50,000 cross-references repaired | DOCOPS-196 |
| 31 | WebFOCUS split | DOCOPS-142 |
| 32 | Families assigned by hand | DOCOPS-86 |
| 34 | Whole-tool review | DOCOPS-102; deferred findings DOCOPS-106 |
| 37–39 | Family-review columns, status columns, PDF-ready | DOCOPS-194 |
| 40 | Sitemap package names | build DOCOPS-195; runs DOCOPS-123 |
| 41 | Flare source topics in output | DOCOPS-192 |
| 42 | Reframe for Flare + DITA, all TIBCO | build DOCOPS-198; run DOCOPS-129 |
| 43 | Orphan topics out of TOC | build DOCOPS-95; runs DOCOPS-124, DOCOPS-115 |
| 44 | Links around images | DOCOPS-185 |
| 45 | Function catalogs as API reference | DOCOPS-186 |
| 46 | Long-path refusal | build DOCOPS-184; re-runs DOCOPS-188 |
| 47 | Service Grid merges | DOCOPS-187 (in progress) |
| 48 | Flogo connectors retired; VS Code extension to flogo | DOCOPS-206 |
| 49 | Images too long to publish get a shorter name | DOCOPS-217 (in progress) |
| 50 | Per-page names for a topic in two guides | DOCOPS-218 |
| 51 | Merged Flare help systems: subsystem TOCs spliced into the master | DOCOPS-229 |
| 52 | Letter case the source gets wrong: image links, ZIP name clashes | DOCOPS-232 |
| 54 | A release-notes folder that copies the main guides | DOCOPS-239 |
| 55 | `verify`: converted ibi docs against stg-docs.ibi.com | DOCOPS-249 (in progress) |
| 56 | Note labels AEM shows; `fix-callouts` repairs published docs | DOCOPS-250 (in progress) |
| 58 | `verify` results kept, triaged, tracked per version; TIBCO readiness | DOCOPS-256, DOCOPS-257 |
| 59 | Repairs: generic fixes registered, censused and applied per version | folded: DOCOPS-256 |
| 60 | `verify` checks redirects (`301.yml`), ibi and TIBCO (planned) | DOCOPS-271 |
| 61 | Redirect map for CSH (Help button) URLs (planned) | DOCOPS-272 |
| 62 | `verify` checks CSH identifiers, ibi and TIBCO (planned) | DOCOPS-273 |
| 64 | `verify` reads one language; `301.yml` from English pages; `sync` skips archives | DOCOPS-275 (done) |
| 66 | `verify` checks every version's documents, PDF-only versions included | DOCOPS-285 (in progress) |
| 68 | `301.yml` / `csh.yml` targets are repo-rooted `.md` paths (AEM) | DOCOPS-292 (done) |
| 69 | ActiveMatrix BPM help fits: short guide folders (`guide_names`), reframe cuts to 259 | DOCOPS-297 (done) |
| 76 | A topic's own heading is its title at any level (doubled headings); Activation Service steps split | DOCOPS-336 (in progress) |
| 57 | Translated help to the `loc-` tree (`--locale`) | build DOCOPS-253; runs DOCOPS-148 (in progress) |

Other logged work: Jira reconcile and this handoff DOCOPS-208; stakeholder status page DOCOPS-197; TIBCO family reassignments DOCOPS-120
(in progress, progress kept as comments); ibi family regroup DOCOPS-207; catalog refresh and 2026-10-09 end-of-support report DOCOPS-215; cloud family run DOCOPS-222; EMS, FTL and Messaging run DOCOPS-223; Data Management run DOCOPS-238; FTL, ActiveSpaces, EMS and Messaging re-run DOCOPS-240; Hawk run DOCOPS-241; Mainframe run DOCOPS-242; iProcess run DOCOPS-243; Platform run DOCOPS-244; General run DOCOPS-245; hand-obtained packages and first BPM push DOCOPS-246; last 6 download failures DOCOPS-247; Statistica run DOCOPS-128; Data Virtualization run DOCOPS-254; TIBCO Go URL list for redirects DOCOPS-279 (in progress).

## Open run tasks (as of 2026-10-08)

| Jira | What | `versions.csv` on 2026-10-08 |
|---|---|---|
| DOCOPS-125–127 | TIBCO wave 2a/b/c | 895 TIBCO `not-started` |
| DOCOPS-122 | Failed TIBCO versions | 12 `convert-failed`, 23 `download-failed` |
| DOCOPS-199 | Leftover TIBCO versions | 2 `format-unknown`, 1 `sync-failed` |
| DOCOPS-134 | TIBCO re-sync | 214 `out-of-date` |
| DOCOPS-200 | ibi re-sync | Done 2026-10-28: 0 `out-of-date` (198 synced) |
| DOCOPS-147 | ibi download | 1 `download-failed` |

## Verify waves (Phase 58)

One row per `docushift verify` wave. The per-version results are in
`reports/verify/INDEX.html` and `versions.csv` (`_verify_status`); this table only
says which wave covered what and where it is logged. Each ibi family's verification is its
own sub-task under DOCOPS-149: Container Editions DOCOPS-258, Data Intelligence & iWay Service
Manager DOCOPS-259, FOCUS DOCOPS-260, Legacy DOCOPS-261, WebFOCUS DOCOPS-262, WebFOCUS
Reporting Server DOCOPS-263. DOCOPS-256 is the tool, not the waves.
Applying R001 (note labels) to each ibi family is its own sub-task under DOCOPS-144 (ibi: convert
content): WebFOCUS DOCOPS-264, Reporting Server DOCOPS-265, FOCUS DOCOPS-266, Container Editions
DOCOPS-267, Data Intelligence & iWay Service Manager DOCOPS-268, Legacy DOCOPS-269. TIBCO's R001 is one
sub-task for all families, DOCOPS-313 (under DOCOPS-7). Checking the
ibi redirect lists is DOCOPS-270 (under DOCOPS-149), and waits on Phase 60.

**Issue kinds (Phase 77, DOCOPS-338).** One Jira sub-task per kind of problem, fixed later
in its own phase. The triage entry (`config/verify-triage.yaml`, `decision: logged`) carries
the key; `reports/verify/ISSUES.html` lists every kind with its versions.

| Kind (finding, narrowed) | Jira | SP (estimate) | Logged | Fix |
|---|---|---|---|---|
| Broken anchor names cut pages short (`ANCHOR_MISSING`, `TEXT_DIFF`; EMS tibemsConnectionMetaData, Appendix B) | DOCOPS-343 | 0.5 | 2026-11-11 | ours, converter + validate + re-publish EMS 10.4.0–10.5.1 |
| Page served empty (`ANCHOR_MISSING`, `TEXT_DIFF`; EMS FTL Server Cluster) | DOCOPS-344 | 0.25 | 2026-11-11 | AEM team |
| Heading link targets differ (`ANCHOR_DIFFERS`; list in `anchor-targets.csv`) | DOCOPS-345 | 1 | 2026-11-11 | waits on AEM rule |
| Streaming online help not served (`PAGE_MISSING`, tibco-streaming) | DOCOPS-346 | 0.25 | 2026-11-11 | AEM team |
| Images missing or different on staging (`IMAGE_BROKEN`) | DOCOPS-347 | 0.5 | 2026-11-11 | to trace |
| Small text differences on staging (`TEXT_DIFF`, the rest) | DOCOPS-348 | 0.5 | 2026-11-11 | to trace; partly `verify` |
| No `301.yml` (`REDIRECT_MAP_MISSING`) | DOCOPS-271 (existing) | — | 2026-11-11 | redirect rebuild, waits on AEM |
| Real topics named default.htm / index.htm dropped (`TOPIC_MISSING`; EMS 10.4.0–10.5.1 `users-guide/default.htm`) | DOCOPS-349 | 0.5 | 2026-11-11 | ours, Flare engine stub rule + re-publish |
| Pages under a heading row hidden from the staging menu (`PUBLISHED_TOC_ENTRY_MISSING` + knock-on `ANCHOR_MISSING`; EMS 10.4.0; 2,218 pages / 120 versions in our menus) | DOCOPS-351 | 1 | 2026-11-11 | AEM shows heading rows, or we lift the pages in toc.yml |
| `verify` compared some pages with the wrong staging page (menu pairing slips where pages are hidden; false `TEXT_DIFF` / `IMAGE_BROKEN` / `ANCHOR_MISSING`) | DOCOPS-352 | 0.75 | 2026-11-12 | **Done 2026-11-12** (two passes: title check, then same-titled pages) |
| Text in angle brackets written unescaped, gone when shown (`TEXT_DROPPED`; BE, Scribe) | DOCOPS-360 | 0.5 | 2026-11-12 | ours, converter |
| `verify` cut link targets with brackets (`#GetChannels()`), case of served ids | DOCOPS-361 | 0.25 | 2026-11-12 | **Done 2026-11-12** |
| Links to headings with code written as dashes (`ANCHOR_MISSING`; Flogo PAYG) | DOCOPS-362 | 0.25 | 2026-11-12 | ours, converter |
| Links to anchors the converter did not keep (figure/GUID bookmarks, code-suffixed headings; BE) | DOCOPS-363 | 0.5 | 2026-11-12 | ours, converter |
| Escaped `\<` in headings shown as `\&lt;` on staging, heading id changes (`ANCHOR_MISSING`; FTL/eFTL, 1,007) | DOCOPS-353 | 0.25 | 2026-11-12 | AEM team |
| FTL and eFTL 7.1.3 `301.yml` has no page rows (`REDIRECT_UNMAPPED`, 884) | DOCOPS-354 | 0.5 | 2026-11-12 | ours, redirect build |
| `verify` misread escaped brackets in link text (false `TEXT_DROPPED` / `TEXT_DIFF`) | DOCOPS-350 | 0.25 | 2026-11-11 | **Done 2026-11-11**; EMS 10.5.1 re-checked, now `logged` |

Story points are estimates, adjusted when each fix is done.

| Wave | Date | Selection | Versions | Outcome | Jira |
|---|---|---|---|---|---|
| Pilot | 2026-10-23 | ibi™ AI Assistant 9.3.8, local + staging + live | 1 | explained (5 alt texts → DOCOPS-255; 61 note labels → DOCOPS-250) | DOCOPS-249 |
| ibi translated, Phase 66 | 2026-10-28 | `--locale` ja-jp (Reporting Server, WebFOCUS), de-de, fr-fr, es-es (WebFOCUS), local | 23 | all `lost` from page findings; Client 9.3.8 ~1,070 per language are menu entries to pages the language never shipped | DOCOPS-262, 263 |
| ibi, Phase 66 | 2026-10-27 | `--bu ibi` per family, local only; translated folders not checked (open issue) | 196 | PDF-only: 102 of 102 `clean` (iWay BAM and TPM 8.0.5 were on remote `wip` since 26 Oct; the local checkout was behind). No document finding anywhere. Help: Container Editions 32/32 and Legacy clean; `lost` from page findings: WebFOCUS 22, Reporting Server 9, FOCUS 9, DI-ISM 2 | DOCOPS-258, 261 Done; 259, 260, 262, 263 noted, open |
| Scribe, BusinessEvents, Cloud | 2026-11-12 | one family per run | 8 | Cloud: 2 `logged`, 2 `clean`, Flogo PAYG `logged` after triage; BE, Scribe `lost` until re-run on the DOCOPS-361 fix | DOCOPS-344, 351, 360–363 |
| FTL | 2026-11-12 | `--bu tibco --family ftl`, then re-runs after the DOCOPS-352 fixes | 12 | all `logged` | DOCOPS-351, 353, 354 |
| EMS | 2026-11-11 | `--bu tibco --family ems`, `--latest-only` then `--status not-verified`; 7 of 66 versions are on staging | 7 | all `logged` (10.4.0 `lost` → `logged` with DOCOPS-351) | DOCOPS-338, 351 |
| EMS 10.5.1 re-check | 2026-11-11 | one version, local + staging + 5 live, after the DOCOPS-350 fix | 1 | `logged` (DOCOPS-343, 344, 345, 347, 348, 349; `#Using` = source) | DOCOPS-338 |
| Container Editions | 2026-10-23 | `--bu ibi --family container-editions`, local + staging + live | 20 | all `lost`: published copy (5 Oct) predates the conversion (7 Oct); front pages and link text are the old copy's losses. Re-sync, then re-check. Staging serves 2 of 20 | DOCOPS-258 |

## Not in Jira, by choice

- Committing and pushing this repo's own branch: part of each phase, not a task.
- The Phase 8–29 fixes listed as folded above.
