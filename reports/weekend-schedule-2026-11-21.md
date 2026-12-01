# Weekend schedule to production: Sat 21 – Mon 23 Nov 2026

Go-live Fri 27 Nov; old site off Mon 30 Nov. Digital Platform (DP) asks which repos can move to production. A repo is **ready** when all our fixes are on `wip`, staging has built them, and a staging check made after that finds every problem understood (clean, explained, or logged in Jira). Spotfire (Statistica, Data Virtualization) is handed over separately and is not in this plan.

## Rules for the weekend

- **Fixes before merges.** Each push builds every version it touches once, so any fix still to come for a repo goes onto `content-fix` before that repo's merge, never after it.
- **Merges:** by PR only, one at a time. The four oversized repos (Platform, Streaming, BW plug-ins, WebFOCUS) go in FOCUS-sized steps (Phase 92, `scratch/stepwise_merge.py`, at most 12 MB of page text per step). Each step is merged about 45 min after the previous one, once its build has started; the run stops at the first stuck build.
- **Checks:** at most one batch per staging site at a time, so 2 at once (stg-docs.tibco.com and stg-docs.ibi.com). Overnight runs are started by the user (`!` commands).
- **Production list to DP:** in three versions (v1 Sat, v2 Sun, v3 Mon). Each repo appears once it is ready, and each list says what changed since the last one.

## Where each repo stands (Sat 12:50)

| Group | Repos | Versions | What is left |
|---|---|---|---|
| **A. Ready** | ibi Legacy | 14 | Nothing (checked against our files only; not served on staging differently) |
| **B. Fixes on `wip`, every finding understood; re-check only** | Adapters, Cloud, FTL, Scribe, Mainframe, Messaging, MFT, Foresight, Hawk, BusinessEvents, ActiveSpaces, EMS, TRA, General | 152 | Re-check on staging after today's rebuilds (EMS, TRA, General, Foresight, Hawk, Messaging, MFT, BE merged 10:47) |
| **C. On `wip`, open findings to triage** | BPM, iProcess, Fulfillment, Flogo, Data Management, BusinessWorks; ibi DI/ISM, FOCUS, Reporting Server | 175 | Re-check, triage, fix where ours |
| **D. Merge pending** | Container Editions (1 PR), BusinessConnect (1 PR), Platform (4 steps), Streaming (9 steps), BW plug-ins (5 steps), WebFOCUS (8 steps); BW plug-ins and Streaming resources | 393 | Merge, rebuild, check, triage |

## Schedule

### Saturday 21

| Time | Lane | What | Who |
|---|---|---|---|
| 13:00 | Housekeeping | Triage the 2 `ibi2-a` versions (Client 9.3.4/9.3.5); then purge `cache/verify/` pages from before 20 Nov (about 103 GB; disk has 21 GB free) | Claude; purge is a `!` command (approved) |
| 13:30 | Fixes | **Decide R006** (entity names shown as their character, 291 pages in 71 versions; session 26, awaiting approval). If yes, it is applied before the group-D merges so those versions build once | User decides; Claude applies |
| 14:00 | Merges | Container Editions (2 builds), BusinessConnect (43), BW plug-in and Streaming resources | Claude |
| 14:00 | Checks | **R1 (TIBCO):** group B, 152 versions, about 6 min each, ~15 h, ends Sun ~05:00 | User starts |
| 14:00 | Checks | **I1 (ibi):** DI/ISM, FOCUS, Reporting Server, Container Editions: 96 versions, ~20 h (Reporting Server ~40 min each), ends Sun ~10:00 | User starts |
| 15:00 – 18:00 | Merges | Platform steps 1–4 (24 builds) | Claude |
| 18:00 | List | **Production list v1 to DP:** group A now; group B to be confirmed Sun morning | User sends |
| 18:00 – Sun 01:00 | Merges | Streaming steps 1–9 (12 builds), then the zero-diff PRs for Platform and Streaming | Claude, or an unattended runner (user starts) |

### Sunday 22

| Time | Lane | What | Who |
|---|---|---|---|
| 07:00 | Triage | R1 results. Each repo with everything understood → ready | Claude |
| 09:00 | List | **Production list v2 to DP:** group B | User sends |
| 08:00 – 13:00 | Merges | BW plug-ins steps 1–5 (237 builds) + zero-diff PR | Claude |
| 10:00 | Triage | I1 results (ibi) | Claude |
| 11:00 – 18:00 | Fixes | Fixes for anything R1/I1 found that is ours; merged in the next slot | Claude, user approves |
| 13:00 – 20:00 | Merges | WebFOCUS steps 1–8 (47 builds) + zero-diff PR | Claude |
| 14:00 | Checks | **R2 (TIBCO):** group C (78) + Platform, Streaming, BusinessConnect (79): 157 versions, ~16 h, ends Mon ~06:00 | User starts |
| 20:00 | Checks | **I2 (ibi):** WebFOCUS (90 versions). Client takes hours per version: scope to decide (below) | User starts |

### Monday 23

| Time | Lane | What | Who |
|---|---|---|---|
| 07:00 | Triage | R2 results | Claude |
| 09:00 | List | **Production list v3 to DP:** groups C and D as ready | User sends |
| Day | Checks | **R3:** BW plug-ins, 228 versions | User starts |
| Day | Triage, fixes | I2 as it finishes; last fixes | Claude |
| Tue 24 | List | Final list; anything not ready by then is named with its reason | |

## Decisions needed

1. **R006 (entity names)**: approve before the group-D merges, or leave it for after go-live (then those versions build twice).
2. **Merge pace**: about 45 min apart, each after its build starts (as above), or another pace agreed with DP.
3. **WebFOCUS check scope.** A full staging check of WebFOCUS Client takes 6–8 h per version (9.3.4: 351 min, 9.3.5: 466 min), so all 90 versions will not finish this week. Recommendation: check the 9.3.x versions of each product (35) on staging, and 9.1–9.2 against our files only (as now).
4. **The list's meaning for DP**: confirm that "ready" as defined above is what they need, or whether "content final on `wip`" is enough for them to start moving while our checks finish.

## Not in this plan (after go-live)

- Phase 91 (`sync` never undoes repo fixes): not needed while no syncs are run.
- DOCOPS-386 (menu order within a section), the converter gap behind the TRA fix (two-row icon tables), iProcess Workspace for Windows' 275 broken links (they predate this week).
- Spotfire Data Virtualization: the same MadCap tags in 3 versions (separate hand-over, on `main`).

## Decided (user, Sat 21 Nov ~13:00)

- Schedule approved, **to run autonomously**: a monitor keeps everything on plan and keeps the runners from crossing each other.
- **Dropped builds:** a merge whose versions show no update at all, not even partly, after about 4 hours is treated as dropped (Digital Platform's queue drops stuck builds after a few hours). It is re-triggered once; a second drop stops that lane and alerts.
- **Two kinds of testing:** a **fast fix-test** right after each merge shows on staging (only the pages a fix changed, minutes) and the **full check** of every line (`verify` batches, hours).
- **R006 before merges:** session 26 builds and applies it on `content-fix` and writes `cache/weekend/r006-done.txt`; the merge runner holds R006's repos until that file says DONE.
- **WebFOCUS: all 90 versions on staging** (it will run past Monday; Client takes 6–8 h a version).
- **"Ready" = checked on staging** after the fixes are built, every finding understood.
- **User restarts the machine first (13:20) to free memory.** Nothing runs across the restart.

## Autonomy design (to build after the restart)

| Part | What | How it runs |
|---|---|---|
| Merge lane | `scratch/weekend_runner.py --lane merges`: one merge at a time from `cache/weekend/merge-queue.csv` (single PRs, Phase 92 steps). After each: probe staging every 15 min; next merge once the build has started and at least 45 min passed; no update after 4 h → dropped → one re-trigger (a small commit on `wip` touching the dropped versions' `metadata.yml`), then stop and alert. State: `cache/weekend/state.json`, log `cache/weekend/merges.log` | User starts it with `nohup` (survives this session) |
| Check lanes | `--lane checks-tibco` and `--lane checks-ibi`: run `cache/weekend/checks-*.txt` batches in order through `scratch/overnight.sh`, each only when its repos' merges are live in `state.json`. One batch per staging site | User starts with `nohup` |
| Fast fix-tests | `scratch/fix_probe.py`: for each fixed page (MadCap 310, TRA 2, EMS links 4, SmartMapper, R006 pages), fetch it on staging and check the fixed text is there | Run by the monitor once a merge is live |
| Monitor | This session, hourly (cron), reads `state.json`, the logs and batch summaries; checks the runners are alive and on schedule, that no other session pushed to `wip` or started a batch, triages finished batches, re-builds the production list, and reports | Claude Code scheduled task |
| One writer per thing | Locks in `cache/weekend/.lock-*`; only session "main" merges to `wip`; session 26 only commits R006 on `content-fix` | Rule |

## Resume after the restart (in order)

1. Reopen this session ("main"), and session 26 if it is needed for R006.
2. Purge old check pages: `python scratch/purge_verify_cache_before.py 2026-11-20 --apply` (about 103 GB; disk had 21 GB free).
3. Triage `ibi2-a` (Client 9.3.4/9.3.5).
4. Claude builds the runners, fix-test and queue files, dry-runs them, and gives the `nohup` commands; then sets the hourly monitor.
5. New find: the resources repos hold **uncommitted** API references since 17 Nov (ActiveSpaces 5.1.2/5.2.1, Streaming 11.1.4); commit them on `content-fix` and add them to the merge queue.
6. Correction to Phase 92: GitHub's PR view of `content-fix` → `wip` will still list files after the steps (it compares with the old common base). The real proof is that merging changes nothing: `git merge-tree origin/wip origin/content-fix` equals `wip`'s tree.

## Built after the restart (Sat 21 Nov, 13:30–15:30)

- **Purge done:** `cache/verify/` before 20 Nov removed; disk 161 GB free.
- **`ibi2-a` triaged:** WebFOCUS Client 9.3.4/9.3.5: every local finding understood (11 triage entries, same 11 pages in both); what is left is staging serving WebFOCUS before its `content-fix` (anchors, menus). Re-checked in I2.
- **API references committed** on `content-fix`: ActiveSpaces 5.1.2/5.2.1 (`c774ea8`), Streaming 11.1.4 (`e3fc123`).
- **New fix R007 (Phase 93, DOCOPS-388), user's request:** API reference links named the resources repo's path, broken on the site. Now `/us/en/<product>/resources/api-references/...` (Digital Platform's sample). 3,269 links in 47 versions, 9 repos, committed and pushed on `content-fix`; validate: every rewritten link resolves (one link, Schema Repository 2.0.0, also moved to the product's short folder). Converter writes the new form. **DOCOPS-387**: old API addresses → new, list for Digital Platform (in the schedule if time allows).
- **Merge queue** `cache/weekend/merge-queue.csv` (29 rows). Not touched by R006, merged first: Container Editions, 4 resources repos, ActiveSpaces, EMS, FTL, Messaging, BusinessConnect, Platform (4 steps), BW plug-ins (5 steps). **Held until `cache/weekend/r006-done.txt` says DONE:** Streaming (9 steps), WebFOCUS (8 steps), Reporting Server, BPM, BusinessEvents, General, Adapters, BusinessWorks, Cloud, Flogo, Foresight, Fulfillment, iProcess, MFT, Data Management, TRA, Scribe.
- **Check lanes:** TIBCO `checks-tibco.txt`: R1a (54: FTL, Mainframe, Messaging, Hawk, ActiveSpaces, EMS), R2a (70: Platform, BusinessConnect), R1b (98: group B repos R006 touches), R2b (111: group C + Streaming), R3 (190: BW plug-ins). ibi `checks-ibi.txt`: I1a (73: DI/ISM, FOCUS, Container Editions), I1b (23: Reporting Server), I2 (92: WebFOCUS). Each starts when its merges are live (or their builds started 3 h earlier).
- **Dropped build:** the lane stops and writes `cache/weekend/ALERT.txt` (re-trigger is Digital Platform's; a touch commit would change content, so the runner does not make one).
- **Fast fix-test:** `scratch/fix_probe.py`, 1,258 fixed pages listed (MadCap 315, TRA, SmartMapper, R007 489); the monitor runs it hourly.

## Status (kept current; latest first)

### Mon 30 Nov, 16:35
- Catalog (user): SmartMapper Enterprise Server 5.5.0 out of conversion; GEMS 1.2.0 out of conversion, migrate decision recorded, Markdown restructuring parked in docs/closeout-plan.md §5. Status page @41: 725 of 725 converted, in the repos and checked.
- Incident fixed: per-locale retriage (11:15) had rewritten reports/verify/INDEX.csv and ISSUES.csv with ja-jp rows only; @39 showed 13 checked. English retriage rebuilt them (864 / 921 lines). ibi health note updated.
- Staging checks paused. Fix-test unchanged: 4 FAILs. No other wip changes.

### Mon 30 Nov, 14:40
- WebFOCUS Installer 9.3.5 fixed on staging after the 11:58 rebuild request: all 8 pages served with text (the installation guide 39,360 chars; was empty). UAT IBI row 11 can close.
- Translated triage (no triage entries written yet): pages all serve text; dropped text is ours (converter drops text the translations put inside the note-label span, ~157 source pages; Japanese heading slugs lose voicing marks; source bookmark ids not kept) plus checker misreadings; menu rows: 110 pages listed twice (AEM shows once), the rest checker pairing. Nothing for the UAT sheet. Converter fixes proposed to the user. Files: cache/loc-triage/.
- Staging checks paused. Fix-test unchanged: 4 FAILs. No other wip changes.

### Mon 30 Nov, 12:40
- WebFOCUS Installer 9.3.5 rebuild requested (user): PR #12 (en-us-ibi-webfocus-userdocs, metadata.yml comment) merged 11:58; staging shows "Last published Nov 30". Pages checked so far have text (Documentation and Support 1,489 chars, was empty); 4 pages answered 429 (the translated text recheck is reading the same site) -- retest next pass. UAT IBI row 11 closes if they have text.
- Translated triage in progress: browser recheck of dropped-text pages (scratch/loc_text_recheck.py) at fr-fr 9.3.5. Staging checks still paused. Fix-test unchanged: 4 FAILs.

### Mon 30 Nov, 11:20
- Translated checks (i3-loc-a): 7 of 8 done, Reporting Server ja-jp 9.3.7 running. fr-fr Client 9.3.6 took 1,888 min (31 h: empty cache after the prune, staging 429s), 9.3.7 786 min, the rest 38-181 min. i3-loc-b (de-de 9.3.6/9.3.7, fr-fr 9.3.8) next.
- Translated versions have never been triaged: every translated version counts as "lost" in its own cache/state-<locale>.db (retriage per locale). Unexplained: about 2,250 findings on the ibi translations (TOC rows, anchors, text dropped, topics missing), plus 7,300 in ja-jp Data Virtualization 8.8.0/8.8.1 (Spotfire, not ours to check on staging).
- No wip changes since 27 Nov; fix-test unchanged: 4 FAILs. C: 101 GB free.
- **Paused (user, 30 Nov 11:25):** staging verification stopped: checks-ibi lane killed (PID 35992 and children), locks removed. ja-jp Reporting Server 9.3.7 interrupted (re-runs on resume); i3-loc-b not started. Resume: `nohup python scratch/weekend_runner.py --lane checks-ibi`.

### Sat 28 Nov, 02:40
- cache/verify was 144 GB, ~136 GB of it cached stg-docs.ibi.com HTML pages (~1.4 MB each: the whole menu is in every page). User approved deleting those: 8 workers (/c/tmp/prune_ibi_html.py, logs cache/weekend/prune-ibi-html-*.log), pictures/TIBCO/old site kept. C: 8 GB -> 34 GB free at 02:35 and rising. English ibi re-checks would now re-read every page.
- Stale cache/overnight/.lock1 removed; checks-ibi lane restarted 02:36 (PID 35992): i3-loc-a from fr-fr 9.3.6 (FAILED lines are retried), then i3-loc-b. Reboot still advised (pagefile 36.5 GB).
- Fix-test unchanged: 4 FAILs.

### Sat 28 Nov, 02:05
- **Incident: C: full.** fr-fr Client 9.3.6 FAILED after 117 min (OSError 28, no space left, writing the verify fetch cache). C: 8.1 GB free of 511; pagefile.sys back at 36.5 GB (as on 19 Nov), hiberfil 13.7 GB. checks-ibi lane stopped (taskkill PID 24884 and its child; lock removed) so fr-fr 9.3.7 does not fail the same way. Needs a reboot (pagefile shrinks), then restart the lane: i3-loc-a from the top, then i3-loc-b.
- Fix-test unchanged: 4 FAILs.

### Fri 27 Nov, 20:55
- More translated rebuilds: Client de-de 9.3.6/9.3.7 and fr-fr 9.3.8 now Nov 27 -> cache/weekend/i3-loc-b.txt, queued after i3-loc-a (restart the lane when a's summary says DONE). Still old: de-de 9.3.8 (Nov 10), es-es 9.3.6/9.3.8 (Nov 25), es-es 9.3.5 (timeout), all Japanese Client and App Studio and RS 9.3.5/9.3.8 (Nov 15).
- i3-loc-a running: fr-fr 9.3.6 since 19:51. Fix-test unchanged: 4 FAILs.

### Fri 27 Nov, 19:50
- Translated rebuilds so far (Last published Nov 27): Client fr-fr 9.3.5/9.3.6/9.3.7, de-de 9.3.5, es-es 9.3.7; Reporting Server ja-jp 9.3.0/9.3.6/9.3.7. Still older: de-de 9.3.6/9.3.8 (Nov 10), es-es 9.3.6/9.3.8 (Nov 25), fr-fr 9.3.8 (Nov 26), all ja-jp Client and App Studio and RS 9.3.5/9.3.8 (Nov 15); de-de 9.3.7 and es-es 9.3.5 timed out. Landing pages: <country>/<lang>/<product>/online-help/<v>.html (Japanese under jp/ja).
- checks-ibi lane started on cache/weekend/i3-loc-a.txt (those 8; never-checked fr-fr 9.3.6/9.3.7 first). The rest follow in i3-loc-b as they rebuild.
- Fix-test unchanged: 4 FAILs.

### Fri 27 Nov, 18:45
- Translated versions not rebuilt yet: German pages still "Last published Nov 10", Spanish 9.3.7 "Nov 25" (merges were at 18:03). Several sample pages answer 404 (paths from old reports or the wip tree; Japanese pages are under /jp/ja/). i3-loc batch waits.
- Fix-test unchanged: 4 FAILs. No lanes running.

### Fri 27 Nov, 18:10
- Translated repos brought up to date (user): loc-ibi-webfocus-userdocs PR #1 and loc-ibi-wf-reporting-server-userdocs PR #2 merged (Mayur-Agrawal_citrix account). They carried the fixes the English repos had since early Nov (note labels, 301 format, menu titles, R002) plus R005 MadCap tags (17 + 4 pages, committed today) and the 18 Nov merge of wip. wip = content-fix in both. Staging rebuilds 22 WebFOCUS + 5 Reporting Server translated versions.
- Batch cache/weekend/i3-loc.txt written (27 versions: 6 never checked first, then refreshes). Start on the checks-ibi lane once a translated version shows "Last published Nov 27" on staging.

### Fri 27 Nov, 16:50
- ibi batch i2-en DONE 16:12 (lane finished; nothing to restart). Client 9.3.0 205 min; the 9.2.x/9.1.x Client, DSML Services and Installer versions had nothing rebuilt (under 1 min each). ibi: 202 of 202 checked.
- Triage: Client entries widened to 9.3.0 and 9.3.7 (same kinds as 9.3.1-9.3.6); 2 more blank-product-name anchors (9.3.0) marked source; 9.3.7's 7 anchors are on the served pages in a browser (accepted); DSML Services 9.3.8: the ECS Deployment Guide page is a table of contents only in the source package too (html/temp/), and dsml_intro.htm is in the old menu but not in the package (both source). WebFOCUS now fully understood; the only ibi version with open findings is Reporting Server 9.3.3 (1 page).
- Readiness: WebFOCUS ready by list v3's rule (its remaining findings are pictures not served, AEM side); production list v3 now 25 guides. Status page @36: 725 of 725 checked.
- Fix-test unchanged: 4 FAILs. No other wip activity.
- 17:15: the ibi picture findings were still filed as letter case (DOCOPS-374), but the case fix is on wip in DI/ISM, FOCUS, WebFOCUS and Reporting Server; the pictures that still fail show placeholder.png (picture library). 14 entries moved to DOCOPS-347 (AEM). Reporting Server 9.3.3: the old menu lists ms_365_dataflow_934.htm, not in the package (source). Readiness: every ibi repo Ready; list v3 now 27 guides (DI/ISM and Reporting Server added).

### Fri 27 Nov, 15:35
- Fulfillment PR #4 merged 15:25 (not from this monitor session): removes the duplicate Product and Service Inventory 2.1.0 product folder (tibco-product-and-service-inventory-2-1-0). The two fix-test FAILs for that product should clear once staging drops it.
- Re-checked EBX 1.0.0 (served; only AEM-side findings), EBX 1.1.0 (pages 404, now triaged DOCOPS-346 not served) and Transaction Insight 5.5.0 (Kubernetes page clean). Readiness regenerated: Fulfillment Ready; Foresight held only by HIPAA Validator Desktop 9.2.0 (picture re-check, 2 doubled menu headings). Status page @35.
- Status page counts 2 more TIBCO versions in the migration (SmartMapper Enterprise Server 5.5.0, do not migrate but eligible; GEMS 1.2.0, never converted): asked the user.
- Fix-test unchanged: 4 FAILs. ibi Client 9.3.0 still running (started 12:18; PID 27296 alive).

### Fri 27 Nov, 14:45
- Empty product folders removed from wip (all their versions not migrated; only metadata.yml + category version.yml left): BPEL Extension, OSB, Trillium (BW plug-ins #13), Flogo PAYG, BusinessWorks PAYG (Cloud #2), Designer Add-in (TRA #2), AWS Marketplace premium subscription (BusinessWorks #7). Merged 14:40; wip = content-fix.
- Trillium 6.0.0 is "do not migrate", so it comes off the "not served" go-live list. Product and Service Catalog EBX 1.0.0 is served under its new folder; 1.1.0 shows its landing page but none of its pages (404). 1.1.0 and MCP Client 5.0.0 reported to Digital Platform by the user. Not served: 2.
- Fix-test unchanged: 4 FAILs (EMS create-a-session API link with encoded brackets; Oracle Fusion advanced-topics; PSI 2.1.0 x2 empty).
- ibi lane: Client 9.3.0 still running (slot 1, PID 27296 alive); Installer and DSML Services next.

### Fri 27 Nov, 13:50

- **Rebuild requests (user):** EMS 10.5.1 (EMS #5) and Foresight Archive and Retrieval 5.5.0 (Foresight #7), one comment line in metadata.yml each, merged 13:15. Both show "Last published Nov 27" by 13:40.
- **Heading-in-list fix live:** Transaction Insight 5.5.0 Kubernetes page now served in full (all 15 headings, 4 pictures load). BusinessEvents 6.3.2 rebuilt: its 4 fix-test FAILs now pass. Fix-test: 4 FAILs (was 8).
- **New finding, EMS 10.5.1 (rebuilt today):** API-reference links whose address has encoded parentheses (#createSession%28boolean%2C%20int%29, createConnection%28...) are dropped on staging (text kept, no link); links without them on the same pages work. Lines with such links on wip: BPM 419, EMS 114, Streaming 25, Data Management 9. To test: write the parentheses unencoded on one page.
- **ibi lane:** Client 9.3.0 running.

### Fri 27 Nov, 12:40

- **ibi lane:** WebFOCUS Client 9.3.1 checked (272 min); same shapes as 9.3.2-9.3.6 (triage widened to 9.3.[1-6]) plus the Designer instant-insights title double space (source). Now logged, nothing unexplained. Client 9.3.0 running.
- **Status page** (@33-@34): PDF-only versions (TIBCO 70, ibi 95) count as checked on staging (nothing to check page by page); go-live blockers area brought up to date (at risk: 4 versions not served, heading-row menu open with Digital Platform).
- No new merges beyond the 11:10 heading-in-list PRs; no crossed lanes; fix-test unchanged (8 FAILs).

### Fri 27 Nov, 11:15

- **Merged (Phase 96, user: fixes go to production as an incremental update):** sections moved out of lists on 20 pages, one PR per repo: BusinessConnect #2, BusinessEvents #3, BW plug-ins #12, Foresight #6, General #6, Container Editions #6, DI/ISM #5 (11:10-11:13). The census's 29 had 9 false hits ('#' lines inside <pre> on the FOCUS explain-utility page, a comment in a CDC code block). Checked by rendering before/after: same words, same code blocks, no heading left in a list. Script: scratch/heading_out_of_list.py. Includes the Transaction Insight 5.5.0 Kubernetes page (its 4 pictures and 4 anchors were after the dropped heading).
- **Production list v3** rewritten for 27 Nov (reports/production-list-v3-2026-11-27.md): 23 guides ready (+BPM, BusinessWorks, BW plug-ins, Platform); held: Flogo, Foresight, Fulfillment, General; ibi as before.

### Fri 27 Nov, 10:45

- **TIBCO lane finished (06:38):** all 117 lines; every TIBCO version with online help is checked (94 left have PDFs only). The 21 Phase 96 versions re-checked after their builds: dropped text back. Triaged: BPM 4.3.0 two anchors present in a browser (client-side; accepted); BW 6.12.0 Container Edition legal page in wip but 404 on staging, not in the menu (logged DOCOPS-346). TIBCO: 0 issues, 0 lost.
- **Readiness (production_readiness, 27 Nov):** BPM, BusinessWorks, BW plug-ins, Platform moved to ready. Still not ready (content): Flogo, Foresight, Fulfillment, General; ibi DI/ISM, FOCUS, WebFOCUS, Reporting Server.
- **ibi lane:** Client 9.3.3 and 9.3.2 checked; same shapes as 9.3.4-9.3.6, triage widened to 9.3.[2-6]; one link-tile sentence is a product-name variable (accepted). Client 9.3.1 running. WebFOCUS 73 of 92 checked.
- **Status page** rebuilt and published (@31); area notes brought up to date. Fix-test unchanged (same 8 FAILs); no merges, no crossed lanes.

### Fri 27 Nov, 02:40

- **ibi lane:** WebFOCUS Client 9.3.4 checked (183 min, no refusals). 368 missing bookmarks (same Flare/Word shapes as 9.3.5; sampled 15: 14 not defined anywhere in the 9.3.4 package; the 4 short names that are defined, e.g. Configur2, Reviewin, sit in other topics, not the linked page) + menu order (DOCOPS-386). Client triage widened to 9.3.[4-6]; 9.3.4 now logged, nothing unexplained. Next: Client 9.3.3.
- **TIBCO lane:** 100 of 117, next patched version running. No merges, no crossed lanes; fix-test unchanged (same 8 FAILs).

### Fri 27 Nov, 01:35

- **TIBCO lane:** 100 of 117; ActiveMatrix BPM 4.2.0 (Phase 96 patched) checked clean in 83 min. Next: the remaining patched versions.
- **ibi lane:** WebFOCUS Client 9.3.4 still running. No merges, no crossed lanes; fix-test unchanged (same 8 FAILs).

### Fri 27 Nov, 00:45

- **Heading-in-list confirmed:** Activation Service 1.1.0 rebuilt (published 26 Nov). Step 3 now serves the "Any Host" section in full (the 17 sentences missing before are back) and step 1's dropped bullets are there. So a heading inside a list item makes AEM drop the rest of the page; moving the section out of the list fixes it. Next (Phase 96 step): same fix on the other 29 pages in reports/heading-in-list-2026-11-26.csv, one PR per repo.
- **TIBCO lane (t-rest):** 99 of 117 lines done in 14 min. 94 of the 95 "not checked" versions have no online help in the repos (PDF/reference only), so they end at once; first real checks are the patched versions (Redis, SAP BTP, FTL, Activation Service). Two new warnings triaged accepted (SAP BTP unlisted redirects, Redis live-page edit). TIBCO: 0 issues, 0 lost.
- **ibi lane:** WebFOCUS Client 9.3.4 running (since 22:47).
- **Fix-test:** same 8 FAILs (BE 6.3.2 x4 and EMS API links, two empty pages: Oracle Fusion advanced topics, PSI 2.1.0 x2).

### Thu 26 Nov, 23:58

- **Merged (Phase 96, user):** 28 pages with text/pictures the converter dropped, patched from the source: General #5 (also the heading-in-list test), BusinessWorks #6, Flogo #3, BW plug-ins #11, Platform #6, Fulfillment #3, Foresight #5, BPM #2 (21 versions; 23:18-23:29). Not built yet at 23:30.
- **ibi checks:** Client 9.3.5 done 22:47 (3 h 12 min, no refusals); 338 findings, all source bookmarks or the known menu order, triaged (9.3.6 entries widened + 3 bookmark patterns), retriaged: logged. Client 9.3.4 running.
- **TIBCO checks started (user):** lane checks-tibco on `cache/weekend/t-rest.txt` (117 lines: 95 unchecked versions, 3 with open findings, then the 21 patched today), slot 2 beside ibi's slot 1. Many unchecked versions have no online help (PDF or reference only) and end at once.
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 20:50

- **EDISIM test live:** Foresight PR #4 built ("Last published Nov 26"); EDISIM 6.21.0 Installation shows 9,615 characters (was 0). Cause confirmed: a heading split over two lines in a table (DOCOPS-344; UAT TIBCO row 47 to close).
- **ibi checks:** Client 9.3.6 done 19:34 (6 h 23 min, English, 7,327 requests, 90 refusals); 14 findings triaged as 9.3.8 (9 entries), retriaged: logged. Client 9.3.5 running since 19:34, no refusals so far.
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 19:50

- **Merged:** EDISIM 6.21.0 split-heading test, Foresight PR #4 at 19:29 (UAT TIBCO row 47, DOCOPS-344). Not rebuilt yet (page still "Last published Nov 21", empty).
- **ibi checks:** Client 9.3.6 still running (6 h 40 min); no new refusals since 17:34 (90 in all).
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 17:50

- **ibi checks:** Client 9.3.6 still running (4 h 40 min). stg-docs.ibi.com refusals up to 90 (52× 429, 34× no answer, a few more since); about 70 min of waiting so far. Still progressing (now in the HTML5 charts guide). Question to Digital Platform about a rate limit stands.
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 15:55

- **ibi staging throttling (incident):** Client 9.3.6 still running after 2 h 45 min; stg-docs.ibi.com has refused 53 requests (429 / no answer), with pauses up to 4 min, even at the checker's halved rate. A full WebFOCUS version now takes 3 h or more; 50 left. Ask Digital Platform whether a rate limit was added on stg-docs.ibi.com.
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 13:58

- **ibi checks:** Client 9.3.6 (first of `i2-en`) running since 13:10. stg-docs.ibi.com refused 15 requests (429 / no answer), first while the UAT browser retest ran alongside; the checker waits them out.
- **Fix-test:** no new FAILs (the same 8).

### Thu 26 Nov, 13:12

- **ibi checks switched to English only (Phase 95, user):** the old `i2` batch stopped during WebFOCUS Client 9.3.7's translations (its English result was saved 25 Nov). The lane restarted at 13:10 on `cache/weekend/i2-en.txt`: the 50 versions left, `--locale en-us --refresh-rebuilt`. First up: Client 9.3.6.
- **Fix-test:** no new FAILs (the same 8: 5 BusinessEvents/EMS API-reference pages not rebuilt, 3 empty pages under DOCOPS-344).

### Thu 26 Nov, 11:40

- **Amazon S3 plug-in 6.6.0 restored (user's decision, Karan's list):** downloaded, converted and laid out with the current layout, synced (online help 18 pages, PDFs, drop-down rows, 127 redirects), validate clean, no repair needed. Merged to wip: BW plug-ins PR #10 (614dfe5c). Check after the build.
- **Workday plug-in 1.0.0:** no heading skips after all (the census count of 23 was the counting artefact); package downloaded, staging check running.

### Wed 25 Nov, 20:30

- **TIBCO triage caught up:** the 17 versions checked 23 Nov and left open (Flogo 2.26.7/2.26.9/3.0.0/3.0.2, MDM 9.3.2/11.0.0/11.1.0, MDM Studio 5.2.0/6.0.0/6.1.1, Product and Service Catalog 5.1.0 + EBX 1.0.0/1.1.0, Offer and Price Engine 6.0.0, Order Management 6.0.0, Fulfillment Provisioning 3.9.0, iProcess Workspace Windows 11.10.0) are all understood: content placed on another page than the checker expects (MQTT Acknowledge, Flogo unit testing, Oracle Call Procedure), section-page menu layout (DOCOPS-386), menu-only nodes, heading-row menus (DOCOPS-351). No content lost. Open TIBCO: FTL 6.7.2 anchor (browser), Redis 6.1.0 and SAP BTP 6.0.0 warnings.
- **TIBCO not checked on staging (74, `reports/tibco-not-checked-2026-11-25.csv`):** 70 are PDF-only versions (no pages; checked locally). 4 others: **Amazon S3 plug-in 6.6.0** — Karan's list says migrate, but we removed it from wip on 2 Nov with the retiring versions (DOCOPS-316); not on the site. **Workday plug-in 1.0.0** — on wip since 6 Oct, never checked; 23 heading-skip lines (R008) not applied. GEMS 1.2.0 — other help format (DOCOPS-355). SmartMapper ES 5.5.0 — do not migrate (counted by mistake).

### Wed 25 Nov, 18:50

- **Checks:** ibi `i2` 41 of 92: Client 9.3.8 finished 18:09 (762 min: English plus 4 languages). Triaged, all understood. It confirms the **last WebFOCUS step is still not built**: Installation Requirements 9.3.8 served empty (UAT ibi row 11) and Application Settings cut off at the sign-in message tag list ("&lt;a href>, &lt;/a>, &lt;img>"), both still the old text. Re-check after Digital Platform builds the step.
- **Still not built:** Messaging PR #3 (R009 test), WebFOCUS step 8, 99 BPM pages, BusinessEvents EE and EMS.

### Wed 25 Nov, 15:45

- **Correction to 14:45 (no outage):** the 404s are the fix-test asking for pages at their folder address; Streaming, Spotfire Data Streams, Flogo 2.26.6, iProcess Engine, Control Plane and the others listed serve those pages at their menu address (verify of 24 Nov finds them there, e.g. Streaming 11.1.0 `apiguide-contents.html`). They were never served at the folder address; earlier reports counted only FAIL lines, so the NOT SERVED lines were not noticed.
- **Builds that ran (Digital Platform, 25 Nov):** BPM partly: 100 of 199 tested pages now show the API-reference links (PASS); 99 still last published 14 Nov. Streaming (14 pages) and Spotfire Data Streams (4) now PASS. Fix-test FAIL 196 -> 5 (BusinessEvents EE 4, EMS 1, not rebuilt).
- **Still not built:** Messaging PR #3 (R009 test pages still empty).
- **Checks:** ibi `i2` 40 of 92; Client 9.3.8 at 4 of 5 parts.

### Wed 25 Nov, 09:45

- **Resolved:** App Studio 9.3.4 `html-responsive` (open since 04:45) is the known Phase 41 case: the package ships the authored Flare page with every release's conditional text (releaseNumber.8205...); the converter keeps this release's wording. Accepted as for 9.3.3; 9.3.4 now understood.
- **Checks:** ibi `i2` 40 of 92; Client 9.3.8 running since 05:26 (Client versions took 1–8 h before).
- **Still not built:** Messaging PR #3 (R009 test), BPM. Fix-test 196, unchanged.

### Wed 25 Nov, 04:45

- **Checks:** ibi `i2` 24 of 92. App Studio 9.3.4: 111 links to source bookmarks (#WS..., as 9.3.0–9.3.3) triaged. **Open:** `creating-html-pages/html-responsive` — 45 sentences of the old live page are not in our page (e.g. "...in the Responsive design section of the Properties panel"); staging serves our page in full (44,686 characters). Our text matches an older wording: the live 9.3.4 page may have been updated after the package we converted. To check against the 9.3.4 package in the morning.
- **Still not built:** Messaging PR #3 (R009 test), BPM. Fix-test 196, unchanged.

### Wed 25 Nov, 02:45

- **Checks:** ibi `i2` (WebFOCUS) 19 of 92. Triaged Open Data Hub 1.3.8 (support/legal at the end), App Studio 9.3.7 (&REGION read as an entity by the checker, DOCOPS-366) and 9.3.8 (pages under their section page, DOCOPS-386). All understood.
- **Still not built:** Messaging PR #3 (R009 test), BPM. Fix-test 196, unchanged.

### Wed 25 Nov, 00:35

- **Checks:** ibi `i1c` DONE 23:55 (FOCUS 9.3.0–9.3.8, iWay Service Manager 9.2.0/9.3.0): all understood, no triage needed. The ibi lane started `i2` (WebFOCUS, 92) at 23:55 by itself; 8 done.
- **Still not built:** Messaging PR #3 (R009 test pages still empty), BPM. Fix-test unchanged (196).

### Tue 24 Nov, 21:50

- **Checks:** TIBCO `r3` (BusinessWorks plug-ins, 190) DONE 21:18; the TIBCO checks lane finished its list. Last triage: FTL 6.4.4–6.7.2, Patterns, Transaction Insight (heading-row menus, DOCOPS-351). Open: FTL 6.7.2 anchor "#pushing-an-application-using-tibco-platform" (heading is in the repo; to confirm in a browser), Redis 6.1.0 and SAP BTP 6.0.0 warnings. ibi `i1c` 9 of 11; then `i2` (WebFOCUS) to start by hand.
- **Still not built:** Messaging PR #3 (R009 test), BPM.

### Tue 24 Nov, 20:40

- **Checks:** TIBCO `r3` 153 of 190; triaged SAP Solutions 7.3.2, SFTP 1.1.1, SWIFT 5.24.0/5.25.0, AuditSafe 6.1.0–6.3.1 (heading-row menus, DOCOPS-351). ibi `i1c` 9 of 11.
- **Still not built:** Messaging PR #3 (R009 test), BPM. Fix-test unchanged. Findings files not yet committed (asked the user, 19:50).

### Tue 24 Nov, 19:50

- **Checks:** TIBCO `r3` 128 of 190; triaged OData S/4HANA, Oracle Tuxedo, Salesforce, SAP Solutions 8.6.0 (heading-row menus, DOCOPS-351), PeopleSoft (code-dash anchor). SAP Solutions 7.3.2 next hour. ibi `i1c` 8 of 11.
- **New empty page:** BW plug-in for Oracle Fusion Cloud Apps 6.0.0 `user-guide/advanced-topics` (640 characters; all 11 anchors missing). No heading skip, no "Constructor"; repeated heading text is not the cause (Kafka smart-engine pages have it and are full). Suspect: a code block opened on a bullet line ("- ```"). Logged DOCOPS-344; UAT row candidate.
- **Still not built:** Messaging PR #3 (R009 test), BPM.

### Tue 24 Nov, 18:45

- **Checks:** TIBCO `r3` 96 of 190; triaged Apache Pulsar 5.0.0, HL7 FHIR 7.3.0–8.5.0, IBM MQ 8.7.0–8.8.1, MongoDB 1.2.0/6.4.2: same heading-row menus (DOCOPS-351) and the HL7 bookmarks the source never had. All understood. ibi `i1c` 7 of 11.
- **Still not built:** Messaging PR #3 (R009 test), BPM. Fix-test unchanged (196, API links on unbuilt versions).

### Tue 24 Nov, 17:50

- **Checks:** TIBCO `r3` (BusinessWorks plug-ins) 70 of 190. Triaged 10 versions with findings: Plug-in Development Kit 6.2.1/6.3.0, BusinessConnect 6.3.0, Data Conversion 4.6.0/4.7.0, Database 7.2.1–8.5.0 (menus ~90% heading rows: staging moves/drops pages and some are 404 at their own path, DOCOPS-351; Database 7.x and HL7 FHIR 8.6.0 links to bookmarks the source never had). All now understood. ibi `i1c` 6 of 11.
- **Still not built:** Messaging PR #3 (R009 test pages still empty), BPM.

### Tue 24 Nov, 16:35

- **Checks:** TIBCO `r2b-streaming` DONE 15:34 (33 versions; every finding understood, 11.2.0/11.2.1 included). `r3` (BusinessWorks plug-ins) started, 39 done. ibi `i1c` 6 of 11.
- **Still not built:** Messaging PR #3 (R009 test pages still empty) and BPM; follow-up message for Digital Platform drafted for the user.

### Tue 24 Nov, 15:40

- **Not built yet (user's browser check):** ActiveMatrix BPM (merged by the user over the weekend; 171 API-reference link fails are this) and Messaging PR #3 (R009 test, 13:50). Both added to the Digital Platform follow-up list with EMS, FOCUS R008, WebFOCUS step 8 and the resources repos.
- **Checks:** TIBCO `r2b-streaming` 31 of 33; ibi `i1c` 5 of 11.

### Tue 24 Nov, 14:35

- **R009 test:** Messaging PR #3 (merged 13:50) not built yet; the 9 Rendezvous pages still empty (656–669 characters). Measured again next hour.
- **Checks:** TIBCO `r2b-streaming` 30 of 33; ibi `i1c` 4 of 11 (FOCUS, ~95 min each; ibi lane runner not running, so `i2` WebFOCUS is started by hand after `i1c`).
- **Fix-test:** 196 FAIL, all R007 API-reference links: BPM 171 (merged by the user; to check whether built), Streaming 12, BusinessEvents EE 8, Patterns 2, Spotfire Data Streams 2, EMS 1.

### Tue 24 Nov, 13:45

- **R009 test (user):** the "Constructor" heading pattern tested on Rendezvous 8.8.0, 8.8.1, 9.0.0 .NET reference (MessageField, IDispatchable, Listener): 12 headings "Constructor" -> "Constructor Method" in 9 pages, no link pointed to #constructor; validate unchanged. Merged (Messaging PR #3). The 9 pages are measured after the build (`cache/r009-test-urls.txt`, `scratch/article_len.py`): text back = the pattern is the cause, then the other 8 pages (BusinessWorks, iWay). Digital Platform informed (user) to confirm with the AEM team.

### Tue 24 Nov, 08:40

- **Checks:** TIBCO `r2b-now` DONE (78; group C triaged: BPM, BPM Studio, BusinessWorks 5.15–6.13, iProcess, Data Management, Flogo, Fulfillment) and `r-new` DONE (Hybrid Integration clean, MCP Client understood). ibi `i1b` DONE (Reporting Server 23: all understood after triage). Now running: TIBCO `r2b-streaming` (33), ibi `i1c` (11 R006 versions of DI/ISM and FOCUS).
- **Found: a heading named exactly "Constructor" makes AEM serve the page empty** — 17 of 17 such pages empty (BusinessWorks Scope ×6, Rendezvous .NET ×9, iWay Transformer ×2). Proposed R009 (reword the heading, update 16 links to #constructor); awaiting the user. New UAT rows in `reports/uat-rows-2026-11-24.csv` (BW 6.11.0 Scope, stale EMS page).
- **Still not built (Digital Platform):** FOCUS R008, EMS, WebFOCUS step 8, three resources repos.

### Tue 24 Nov, 00:15

- **Merge queue complete:** Streaming API references 11.1.4 merged 23:04 (PR #1, released by the user's timer); the merge runner exited normally.
- **Not yet built (Digital Platform):** WebFOCUS step 8 (alert 22:10), FOCUS R008 (merged 19:55), EMS (22 Nov), the ActiveSpaces, BusinessConnect and BW plug-in resources.
- **Checks:** TIBCO `r2b-now` 34 of 78, ibi `i1b` 5 of 23. Triaged: Reporting Server 9.3.4 (#top bookmark), BPM Studio 4.3.5 (menu rows; 5 topics the package does not ship; one real backslash display issue in a raw <pre>, DOCOPS-360 after go-live), iProcess Engine 11.9.1–11.10.0 (menu placement and order).
- **Readiness:** 15 guide repos ready (adds BPM, TRA since 23 Nov 16:30); Foresight and General need a re-check after the R008 rebuild although the sheet shows them ready (same-day dates).
- **Jira** (24 Nov 00:10): notes on DOCOPS-344, 360, 388, 379, 313, 346; `docs/jira.md` log. **Status page** rebuilt and published (@27).

### Mon 23 Nov, 20:40

- **R008 merged in all 7 repos** (user; 5 min apart): FOCUS ibi #6 19:55, Foresight, Streaming, Fulfillment #2, General #4, Flogo #2, BW plug-ins #9 20:27. Not yet built: the 8 FOCUS pages still read "Published Nov 20" and empty; measured again after the build.
- **Streaming API references** released for 23:00 tonight (timer writes `cache/weekend/st-res-ok.txt`; user).
- **UAT (user's 20:30 download):** status page @26 (TIBCO 3 Critical / 13 High). Retested: TIBCO 28–31 served (closed by the user), TIBCO 46 and ibi 16 fixed, TIBCO 33 / ibi 9 fixed in the HTML (browser click to confirm), 43 for the user, 2 needs our wording. ibi row 11: fixed except Installer 9.3.5 and Client 9.3.0/9.3.1 Installation Requirements, which wait on today's WebFOCUS build.

### Mon 23 Nov, 19:40

- **WebFOCUS: all 8 steps and the closing PR merged** (ibi #11, 19:03, no file changes). **The weekend merge queue is finished**; only the Streaming API references (51 MB) are held behind `cache/weekend/st-res-ok.txt` until Digital Platform answers on size.
- **R008 (Phase 94) applied and pushed** on content-fix in 7 repos (Foresight 87 pages, Streaming 43, Fulfillment 13, FOCUS 8, General 7, Flogo 3, BW plug-ins 1): 713 heading lines, words unchanged, repeated titles under the H1 removed; validate unchanged (no errors). Waiting for the user's merge go-ahead.
- **Checks:** TIBCO `r2b-now` 1 of 78 (BPM 4.3.0 understood: menu order DOCOPS-386). ibi `i1b` 2 of 23 (HTTP 429 throttling).

### Mon 23 Nov, 17:45

- **WebFOCUS steps 6 and 7 of 8** merged (#8 16:57, #9 17:32); one step left (~18:20).
- **TIBCO `r1b` DONE** (98 versions): Adapters, Cloud, Scribe, MFT, Foresight, BusinessEvents, TRA, General all understood after triage (Reward menu placements added). `r2b-now` (78, group C) started. ibi `i1b`: Reporting Server 9.3.8 and 9.3.7 understood (entries widened to 9.3.*).
- **Found (user's question on UAT ibi row 11):** the row's six examples are served with content now (retested). **Pattern: pages whose headings skip a level (H1 -> H3, H2 -> H6) are served empty by AEM** — 49 of 52 measurable skip pages empty on staging (the 3 others restart at a second H1). 174 pages across 8 repos (`scratch/heading_skips.py`, `cache/heading-skips.csv`); explains EDISIM 6.21.0 Installation and the Data Intelligence pages Digital Platform pointed to. Proposed repair R008 (renumber with the converter's `headings.compact` rule); awaiting the user's go.

### Mon 23 Nov, 16:30

- **Two products added and merged (user):** BW Plug-in for MCP Client 5.0.0 (missed by the catalog; converted, AI-assisted grouping 42 topics -> 30 pages, validate clean; BW plug-ins PR #8) and Hybrid Integration Connectivity Add-on 3.11.0 (Karan's PDF-only addition, moved from Integration Platform to BusinessWorks; BusinessWorks PR #5). Their check (`r-new`) runs first when the TIBCO check lane starts after `r2b-now`.
- **Catalog (user):** Graphical ActiveSpaces 1.1.0 moved to Messaging, conversion off for now.

### Mon 23 Nov, 15:45

- **WebFOCUS step 3 of 8** (ibi #5, 14:52); step 2 building.
- **Checks:** Reporting Server 9.3.8 re-checked after its R006 merge and triaged: all understood (menu placements DOCOPS-386; dashed-heading anchors DOCOPS-362; links into an unfiled page; sentences the checker misreads). Foresight Studio understood. TIBCO `r1b` 76 of 98. InStream 9.2.0 "Types" anchors confirmed working in the browser (user): the site adds heading ids by script.

### Mon 23 Nov, 14:45

- **WebFOCUS step 2 of 8** merged (ibi #4, 14:19); step 1's build started (14:18). Streaming step 4 live.
- **Stage-missing products, checked (user's questions):** of the 13 in-scope TIBCO products missing from the new site, 8 were switched off on purpose (Gemini and Mosquitto 16 Oct, Messaging Monitor and Messaging Bridge 12 Oct, Health Essentials Cloud 21 Oct; Service Grid CE and Orchestra have nothing to bring); **MCP Client 5.0.0 added to the catalog** (delta3, `cache/overnight/delta3-mcp.txt`, DOCOPS-379 note); **open for the user:** Graphical ActiveSpaces 1.1.0 (Docusaurus, converted to nothing on 17 Nov), Hybrid Integration Add-on 3.11.0 (no repo), and to confirm: Decisions Add-in 1.3.0/1.4.0, iProcess Suite 1.0.0. `reports/uat-stage-missing-to-decide-2026-11-23.csv`.
- **Checks:** TIBCO `r1b` 69 of 98 (InStream and MFT z/Linux triaged: Word bookmarks, menu rows, deep-heading anchors). ibi `i1b` still slow (HTTP 429).

### Mon 23 Nov, 13:50

- **Streaming done:** closing PR #10 (13:03). **WebFOCUS step 1 of 8** merged (ibi #3, 13:22; 23 versions, 7.8 MB). Streaming step 6 live.
- **Found: EDISIM 6.21.0 "Installation" served empty** (title only) though the Markdown is complete and validates; only page of 228 affected; cause not visible from outside. Logged (DOCOPS-344) and a UAT row added to `reports/uat-rows-2026-11-23.csv` (5 rows now) asking Digital Platform for the build log.
- **Checks:** TIBCO `r1b` 54 of 98 (MFT z/Linux and EDISIM triaged). ibi `i1b` still on Reporting Server 9.3.8 (staging answers HTTP 429 often).

### Mon 23 Nov, 12:45

- **Streaming: all 9 steps merged** (#9, 12:07); step 8 live; the closing Streaming PR next, then **WebFOCUS** (8 steps), then the Streaming API references (pending Digital Platform's answer on size).
- **UAT (user's new download, 12:15):** status page rebuilt and published (@25): TIBCO 6 Critical / 14 High open, 8 marked fixed. Retest of the 8 (`reports/uat-retest-2026-11-23.csv`): fixed 32, 34, 36, 42; partly 30 (SFTP 6.2.0 still building), 39 (no OnEBX card: design to confirm); not retestable from outside 2, 43. New rows (`reports/uat-rows-2026-11-23.csv`): EMS not rebuilt; resources merges not built; links in HTML tables served as `<span class="xref">` (to confirm in a browser); TIBCO builds slow. Stage-missing tab compared with our catalog (`reports/uat-stage-missing-compare-2026-11-23.csv`): of 522 "missing", 404 not migrated by decision, 72 not in our catalog (36 per-version TIBCO Cloud Spotfire, the rest retired), 46 migrated (ibi/Spotfire sites, other names, building, removed); open question for the user: Gemini 5.0.2 and Mosquitto 2.0.7 removed from the Messaging repo 16 Oct but still "migrate" in the catalog.
- **Checks:** TIBCO `r1b` 37 of 98 (MFT triaged: menu rows, code/dash anchors, deep-heading redirects). **ibi `i1b` slow: stg-docs.ibi.com is answering HTTP 429 (too many requests), so verify pauses 30–60 s each time**; Reporting Server 9.3.8 has run since 09:56.

### Mon 23 Nov, 11:05

- **Production list v2 sent** to Digital Platform (Google Chat; `reports/production-list-v2-2026-11-23.md`): 12 guide repos ready (ibi Legacy, Container Editions; TIBCO ActiveSpaces, Adapters, BusinessConnect, Cloud, FTL, Hawk, Mainframe, Messaging, Platform, Scribe) and 15 resources repos; expected next: DI/ISM, FOCUS, BusinessEvents, Foresight, MFT, then the group-C repos. Asks repeated: EMS re-trigger, resources builds, the Streaming API references' size.
- Readiness sheet: `reports/import-readiness-status-2026-11-23.csv` (27 Ready).

### Mon 23 Nov, 10:40

- **All 7 single merges done** (5 min apart): Reporting Server #5, BusinessWorks #4, Foresight #2, Fulfillment #1, iProcess #2, DI/ISM #4, FOCUS #5 (09:42–10:14). The merge runner restarted, marked every single-PR row done, and merged **Streaming step 7 of 9** (#8, 10:26). Next: Streaming 8–9, then WebFOCUS (8 steps).
- **Checks:** TIBCO `r1b` 10 of 98; ibi `i1b` (Reporting Server) started.

### Mon 23 Nov, 10:00

- **Queue reordered (user):** single-PR repos first, then Streaming steps 7–9 and WebFOCUS (8 steps), Streaming API references last.
- **BusinessEvents merged by hand** (#2, R007 8 files). Then the user's **7 single merges, 5 min apart** (merge runner paused; `cache/weekend/merge7.sh`): Reporting Server #5 09:42, BusinessWorks #4 09:47, Foresight #2 09:53, then Fulfillment, iProcess, DI/ISM, FOCUS to ~10:12. Cloud, Flogo, MFT, Data Management, TRA, Scribe had nothing new. The runner restarts by itself after the 7th.
- **Checks started now (user), one batch per site:** TIBCO `r1b` (98: Adapters, Cloud, Scribe, MFT, Foresight, BusinessEvents, TRA, General) then `r2b-now` (78: BPM, iProcess, Fulfillment, Flogo, Data Management, BusinessWorks); ibi `i1b` (23: Reporting Server) then `i1c` (11: the DI/ISM and FOCUS versions R006 changed). The check lanes then wait for Streaming (`r2b-streaming`, 33), BW plug-ins (`r3`, 190) and WebFOCUS (`i2`, 92).

### Mon 23 Nov, 09:40

- **Merged by hand (user):** General (#3, 09:25: R006 + R007, 4 files), Adapters (#1, ~09:27: R006), BPM (#1, 09:30: R007 201 files + R006 3). The runner skips them when it reaches their rows (wip already holds content-fix). BusinessEvents is **not** merged yet (its R007, 8 files, still on content-fix).
- **Streaming moving:** step 1 live, step 2 building (09:15). Runner continues with Streaming steps 7–9.

### Mon 23 Nov, 08:40

- Streaming step 6 of 9 merged (#6, 07:44). **Streaming steps 1–3 still not built** (alerts 06:32, 07:16, 08:07); BW plug-ins steps 4–5 building. Merges continue on schedule (user, Sun 11:30).
- Checks idle until the R006 merges reach their repos (`r1b`, `r2b`, `i1b`).

### Mon 23 Nov, 07:40

- **Overnight merges:** Streaming steps 1–5 of 9 (#1 02:01, #2 03:02, #3 04:03, #4 05:17, #5 06:34). 4 steps left, then WebFOCUS (8 steps) and the single-PR R006 repos.
- **TIBCO staging is slow:** alerts (no update 4 h after merge) for BW plug-ins steps 4 and 5 and Streaming steps 1 and 2; BW plug-ins 4 and 5 then started building (04:24, 06:57). Streaming 1 and 2 not yet. ibi staging builds normally.
- **ibi `i1a` DONE** (73 versions, 02:43). ibi check lane restarted on the new rule (07:33); `i1b` (Reporting Server) waits for its R006 merge.
- **Readiness: 24 Ready.** New: **ibi Container Editions** (all 32 understood after the re-check) and **TIBCO BusinessConnect** (built and checked). Guides ready: ibi Legacy, Container Editions; TIBCO ActiveSpaces, BusinessConnect, FTL, Hawk, Mainframe, Messaging, Platform. Ready pending re-check: Cloud, MFT, Scribe.
- **Fix-test:** MadCap 190 pass, 0 fail. R007: 90 pass where merged; BPM/BusinessEvents/General/Streaming pending their merges.

### Mon 23 Nov, 03:20

- **Fix-test, R007 (API links), first full read:** live in every merged repo: ActiveSpaces 8, EMS 65, FTL 12, Messaging 2, BusinessConnect 3 pass. BPM 199, Streaming 14, BusinessEvents 8, General 2 still show the repo path: their R007 merges are in today's queue (R006 repos). **Finding:** staging already turns Markdown API links into the site address by itself (EMS's pages from before R007 show `/us/en/.../resources/api-references/...`), but **not links inside raw HTML** (tables), which it renders as `<span class="xref" data-attr-href="en-us-tib-...-resources/...">` (Digital Platform's Streaming sample, BPM's 1,376 `href=`). Those are exactly what R007 rewrites, so R007 stays needed. Note: AEM may turn such spans into links in the browser (client-side); the merged R007 removes the doubt either way.
- `scratch/fix_probe.py` reads the "Published" date across the page's markup now (it missed it before, so not-yet-rebuilt pages could read as FAIL instead of OLD).

### Mon 23 Nov, 02:40

- **BW plug-ins done:** closing PR #7 (01:36; own merge commit, no file changes). All 5 steps merged; builds under way.
- **R006 repos started:** Streaming step 1 of 9 (#1, 02:01). WebFOCUS (8 steps) and the single-PR R006 repos follow, 45 min apart.
- **Checks:** ibi `i1a` 62 of 73 (Container Editions going fast; 9.3.8 triaged: a dashed heading anchor, DOCOPS-362). BusinessConnect 7.4.0 re-checked: understood. TIBCO lane waits for the R006 merges (`r1b`).

### Mon 23 Nov, 01:40

- **Platform is Ready** (all 4 steps live; `r2a` re-check done, every finding understood). Guides ready now: ibi Legacy; TIBCO ActiveSpaces, FTL, Hawk, Mainframe, Messaging, **Platform** (22 Ready rows with resources).
- **TIBCO `r2a` DONE** (70 versions): last BusinessConnect findings triaged (a heading that is itself a link, DOCOPS-344; one menu placement, DOCOPS-386). BusinessConnect waits for its build to finish on staging (103 of 122 folders updated). TIBCO check lane restarted between batches: BusinessConnect 7.4.0 re-check (`r2a-redo`) running, then `r1b` once its R006 merges are in.
- **Merges:** BW plug-ins step 3 building (01:04). Closing BW plug-ins PR next.

### Mon 23 Nov, 00:50

- **BW plug-ins: all 5 steps merged** (#5 23:33, #6 00:31). Steps 1 and 2 building. Next: the closing BW plug-ins PR (own merge commit, no file changes), then the R006 repos (Streaming steps first).
- **Checks:** TIBCO `r2a` 54 of 70: BusinessConnect protocols triaged (menu rows DOCOPS-351; Word bookmarks the source never defines). ibi `i1a` 30 of 73.
- **Fix-test:** MadCap 188 pass, 0 fail. The TRA and SmartMapper fixes cannot be page-tested by file path (staging serves them at menu-built addresses, e.g. `.../5-12-4/tibco-runtime-agent/installation-guide/install-3-05.html`); checked with the staging probe instead: TRA 5.12.4 updated (21 Nov), SmartMapper 8 of 10 updated. Those rows were removed from `fix-pages.csv`. The fix-test now lowercases addresses, as staging does.

### Sun 22 Nov, 23:40

- BW plug-ins step 2's build started (23:26). Merges resumed on the restarted lane.
- **Checks:** TIBCO `r2a` 37 of 70: BusinessConnect Container Edition triaged (a source bookmark; an 18x18 toolbar icon, accepted). ibi `i1a` 29 of 73.
- `scratch/fix_probe.py` now encodes page addresses (a SmartMapper file name with a space stopped it).

### Sun 22 Nov, 23:20

- **Merged:** BW plug-ins step 3 of 5 (#4, 20:46; 60 versions). Step 1's build started 20:41.
- **Incident:** no merge 20:46–23:15: a staging probe hung from 21:14 (no time limit) and held the merge lane. Fixed in `scratch/weekend_runner.py`: a probe gets 20 min at most, and a merge whose build has started is re-probed at most hourly (BW plug-in probes cover ~330 folders). Lane restarted 23:15.
- **Incident (mine):** while stopping the stuck lane I also stopped one check run: BusinessConnect 7.4.0 (r2a line 29, ended 23:15 after 4 min). Re-check queued as `cache/weekend/r2a-redo.txt` after `r2a`; the TIBCO check lane reads its plan at start, so **restart it when `r2a` is DONE** to pick the re-check up. From now on a lane is stopped only by the PID in its lock file.
- **Checks:** TIBCO `r2a` 29 of 70; ibi `i1a` 29 of 73. Triaged: Platform 1.1.0 and Platform CLI 1.2.0 (same patterns as Control Plane), FOCUS 9.3.2.
- **Fix-test:** 189 pass, 0 fail.

### Sun 22 Nov, 20:40

- **Merged:** BW plug-ins step 2 of 5 (#3, 19:46; 36 versions), first step built with the pre-step target. Step 3 due ~20:31.
- **Checks:** TIBCO `r2a` 17 of 70; ibi `i1a` 28 of 73. Triaged: **FOCUS all 19 versions understood** (9.3.0–9.3.3 menu placement, DOCOPS-386); Control Plane 1.14.0 understood. FOCUS still needs its R006 merge.
- **Fix-test:** 182 pass, 0 fail.

### Sun 22 Nov, 19:55

- **Incident, fixed:** the merge lane stopped at 19:13: after BW plug-ins step 1, merging the current `wip` with `content-fix` conflicted (content-fix renames folders, Phase 80; with a step already on wip, git sees both sides change the same files). Fix in `scratch/stepwise_merge.py`: the target is computed from `wip` as it was **before the first step** (kept in `cache/weekend/stepwise-<repo>.json`; BW plug-ins: `058df397`, which merges cleanly and matches step 1 exactly), and the closing PR is our own merge commit of wip and content-fix with wip's tree (GitHub's merge would hit the same conflict). Lane resumed 19:35; BW plug-ins re-planned: 4 steps left, 170 versions. Platform's closing PR went through before this (no renames).
- **Checks:** TIBCO `r2a`: Control Plane 1.15.0–1.22.0 re-checked and triaged: all understood (menu rows next to heading rows DOCOPS-351; BW6 Containers placement DOCOPS-386; source bookmarks; 1.17.0/1.18.0: the check's page map comes from the 20 Nov re-conversion the repo did not take (DOCOPS-366), the pages are served; one screenshot DOCOPS-370). Older Control Plane versions are next in the batch.

### Sun 22 Nov, 18:40

- **Platform done:** all 4 steps live (step 4 live 18:00); the final `content-fix` -> `wip` PR (#5, 18:00) changed nothing, as planned.
- **BW plug-ins step 1 of 5** merged (#2, 18:20; 67 versions, 11.4 MB). Step 2 ~19:05.
- **Checks:** TIBCO `r2a` (Platform, BusinessConnect; 70 versions) started 18:09; Control Plane 1.22.0 triaged (source bookmarks, a menu entry for a file the package lacks, BW6 Containers placement DOCOPS-386). ibi `i1a` 27 of 73; FOCUS 9.3.4 understood.
- **Alert 16:40:** BW plug-in resources not on staging (same as the other resources merges; with Digital Platform).
- **Fix-test:** 172 pass, 0 fail.

### Sun 22 Nov, 17:40

- **Platform: all 4 steps merged** (#4, 17:03). Steps 2 and 3 live (13 versions each); step 4 building. The final `content-fix` -> `wip` PR (no file changes) goes next, then BW plug-ins (5 steps).
- **Fix-test:** 171 pass, **0 fail**: Platform's two Consul pages (Control Plane 1.20.0, Platform CLI 1.2.0) now show their content (MadCap fix live).
- **Checks:** ibi `i1a` 26 of 73; FOCUS 9.3.5 triaged (menu placement, DOCOPS-386; entry now 9.3.4–9.3.8).

### Sun 22 Nov, 16:40

- **Merged:** Platform step 3 of 4 (#3, 16:06). Step 2 is **live** (13 versions, 16:05). Step 4 ~16:51.
- **Resources merges do not build on staging.** None of the three this weekend shows: ActiveSpaces API references (Sat 20:57), BusinessConnect resources (11:37; alert 15:41; `/us/en/tibco-businessconnect-edi-protocol/resources/api-references/6-11-0/javadoc/index.html` is 404), BW plug-in resources (12:23). Older API references are served (ActiveSpaces 5.1.1), so the pipeline serves resources but is not picking up these merges. Asked of Digital Platform. The staging probe cannot read API-reference folders (no menu file, 0 requests), so its "NOT SERVED" for resources is checked by hand.
- **Checks:** ibi `i1a` 25 of 73 (FOCUS, long versions). TIBCO lane waits for Platform/BusinessConnect (`r2a`).

### Sun 22 Nov, 15:40

- **Merged:** Platform step 2 of 4 (#2, 15:06; Control Plane 1.17.0–1.22.0 and 2 more); its build started 15:26. Step 3 ~15:52.
- **Checks:** TIBCO `r1a` DONE (54 versions: every one understood; EMS was checked against the old pages, as its rebuild has not happened, so it is re-checked once Digital Platform re-triggers it). Next TIBCO batch `r2a` (Platform, BusinessConnect) starts 3 h after their last merge. ibi `i1a` 25 of 73; FOCUS 9.3.6 triaged (menu placement, DOCOPS-386).

### Sun 22 Nov, 14:40

- **Merged:** Platform step 1 of 4 (#1, 14:08; Control Plane 1.10.0–1.16.0, 11.9 MB). BusinessConnect is building (since 13:29).
- **Checks:** TIBCO `r1a` 53 of 54; ibi `i1a` 24 of 73. Triaged: ActiveSpaces (all 8 re-checked versions: menu rows after heading rows, DOCOPS-351; one bookmark link, DOCOPS-344), FOCUS 9.3.7 (menu placement, DOCOPS-386).
- **Readiness:** 21 Ready. Guides ready now: ibi Legacy; TIBCO ActiveSpaces, FTL, Hawk, Mainframe, Messaging (new since v1: ActiveSpaces, FTL, Hawk, Mainframe, Messaging).

### Sun 22 Nov, 13:40

- **Merged:** BusinessConnect (#1, 13:10): its build has started (23 versions updated, more to come). BusinessConnect resources (11:37) and BW plug-in resources (12:23): pending on staging. Next: Platform step 1 (~13:55).
- **Checks:** TIBCO `r1a` 36 of 54; ibi `i1a` 23 of 73 (FOCUS now). FOCUS 9.3.8 triaged: menu placement warnings logged (DOCOPS-386) -> understood.
- **Readiness sheet** (`reports/import-readiness-status-2026-11-22.csv`, `scratch/readiness_status.py`): every TIBCO and ibi repo, resources repos included, with a status (Ready / Ready pending re-check / Re-check pending / Findings open / Waiting for staging build / Fix to merge / Not in this plan). At 13:00: 19 Ready, among them FTL and Mainframe (guides) and 14 resources repos.
- **Fix-test:** 167 pass; only Platform's two Consul pages fail (Platform not merged yet).

### Sun 22 Nov, 12:30

**Changed rules (user, Sun 11:30).** Merges go **on schedule**, one every 45 min, without waiting for staging; staging is still probed and logged, and a merge with nothing updated after 4 h raises an alert (`cache/weekend/ALERT.txt`) without stopping the lane. Check batches start once their merges are live, or 3 h after the merge.

**Merged to `wip` (by PR):**

| When | Repo | PR | Staging |
|---|---|---|---|
| Sat 19:25 | Container Editions (R002 9.3.7/9.3.8) | ibi #5 | live 23:12 |
| Sat 20:57 | ActiveSpaces resources (API references 5.1.2, 5.2.1) | #1 | **not served**; asked Digital Platform |
| Sat 21:55 | Messaging (R007) | #2 | live 22:10 |
| Sat 22:26 | ActiveSpaces (R007) | #1 | live 01:27 |
| Sat 23:12 | FTL (R007) | #1 | live 01:27 |
| Sun 01:28 | EMS (R007) | #4 | **not rebuilt** (alert 11:11); asked Digital Platform |
| Sun 11:37 | BusinessConnect resources | #1 | pending |
| Sun 12:23 | BW plug-in resources | #1 | pending |

**Next in the queue** (45 min apart, about 30 merges, ends about Mon midday): BusinessConnect; Platform (4 steps); BW plug-ins (5 steps); then the R006 repos: Streaming (9 steps), WebFOCUS (8 steps), Reporting Server, BPM, BusinessEvents, General, Adapters, BusinessWorks, Foresight, Fulfillment, iProcess, DI/ISM, FOCUS (repos with nothing new are skipped); Streaming API references (51 MB) last, pending Digital Platform's answer on the size limit.

**Fixes done this weekend:**
- **R006** (entity names, DOCOPS-360): 159 places in 44 versions, 11 repos, pushed on `content-fix` Sun 11:30 (`cache/weekend/r006-done.txt`). The census was rebuilt to include the 60 "out-of-date" versions (WebFOCUS Client, FOCUS): 1,315 runs, 300 pages, 93 versions; only sentences found unambiguously in prose were changed (ledger `reports/repairs/apply-R006-2026-11-22.csv`). Validate: no new errors.
- **R007** (API reference links, DOCOPS-388): 3,269 links, 47 versions, 9 repos (Sat).
- **API references committed:** ActiveSpaces 5.1.2/5.2.1, Streaming 11.1.4 (Sat).

**Checks:**
- ibi `i1a` (DI/ISM, FOCUS, Container Editions): 22 of 73 done. **DI/ISM triaged Sun 12:00: all 22 versions understood** (15 clean, 7 logged).
- TIBCO `r1a` (FTL, Mainframe, Messaging, Hawk, ActiveSpaces, EMS): started Sun 11:34, 12 of 54 done.

**Production lists to Digital Platform:**
- **v1** (Sun, Google Chat; `reports/production-list-v1-2026-11-22.md`): ready: ibi Legacy. Expected today: FTL, Messaging, Hawk, MFT, Mainframe, Cloud, Scribe, Foresight, Adapters.
- **v2 candidates:** DI/ISM (after its R006 merge builds), plus the v1 "expected" repos as `r1a`/`r1b` confirm them.

**Waiting on Digital Platform:** re-trigger EMS (PR #4) and the ActiveSpaces API references (PR #1); whether API-reference folders count toward the 15 MB limit.

**Incidents:** the computer slept Sat ~23:25–01:25 and Sun ~05:07–11:02, pausing every runner (keep it awake). Two merge runners overlapped for about 2 minutes on Sat 20:57 (a wrong process ID); no double merge. The R006 source scan was stopped once for low memory and resumed.
