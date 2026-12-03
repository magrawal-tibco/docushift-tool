# Close-out plan: 12 Nov to 31 Dec 2026

> The one plan for finishing the migration. It replaces day-to-day picking from the Jira handoff.
> The testing scope (what each check covers, Stages 1–3, team requirements, backup table) stays in
> `reports/uat-plan-2026-11-12.md`; this file says **who does what, on which day**.
> Go-live: **Mon 14 Dec** (moved from Fri 27 Nov, user, Thu 26 Nov; earlier Mon 30 Nov, Mon 23 Nov). Old site off: **Thu 31 Dec** (was Mon 30 Nov).

## Today

*Rewritten each morning. Never more than three decisions.*

**Wed 2 Dec.** Phase 97 rollout (translated ibi help in the English layout, DOCOPS-414): WebFOCUS Client 9.3.8 fr, de, es merged (PRs #2–#4); ja 9.3.8 PR #5 open; 9.3.7 fr/de/es/ja committed locally and validated, pushed one per merge. Staging not yet confirming translated 9.3.8 (asked of Digital Platform). Pick-up file: `reports/handoff-2026-12-02-phase97.md`.

**Mon 30 Nov.**

- **Production readiness: all 30 repos ready** under Digital Platform's rule (no major content issue; AEM-side issues do not hold a repo back): `reports/production-readiness-2026-11-30.csv`. The last 17 findings (Flogo, Foresight, General) were checked on staging by the user and needed no page change (DOCOPS-370/336/351/366 notes).
- **Every published version is checked (1 Dec).** The 94 "not checked" were all switched-off versions still listed from an earlier sync (80 do_not_migrate; Gemini 5.0.2, Mosquitto Bridge/Core 2.0.7 and 9 others removed at the user's request, 16 Oct, `7d20e92`); none is in the repos. `scratch/production_readiness.py` now skips them: `reports/production-readiness-2026-12-01.csv`, 30 repos, 725 versions, all Ready.
- **Translated WebFOCUS checks (fr, de, es, ja; 7 versions, 28–30 Nov) sorted.** Ours: the converter drops note text the translation tool put inside the note label (`flare.py` `inline_override`; 420 notes on 274 pages, 9.3.5–9.3.7, all four languages), Japanese section links lose voicing marks (`anchors.py` `slugify_heading`), and the SET INDEX topic is not published in fr/de 9.3.5. The rest is checker (code samples with translation-tool tags) or source (links to ids no page defines) or AEM (pages served at their menu path). Older translated findings (Oct–Nov checks) are not sorted yet.
- **Translated layout differs from English** (English reframed in Phase 63, translations keep Flare names): the user is raising it with the AEM team (30 Nov), since changing it means mass deletions and additions on their side.
- **UAT Tibco row 22** (pages under heading rows, DOCOPS-351): update to paste, `reports/uat-sheet-row22-update-2026-11-30.csv`; full list `reports/heading-row-pages-2026-11-30.csv` (1,236 pages).

**Decisions for the user (at most three):**
1. ~~Check the 12 newest unchecked versions~~ Done 1 Dec: nothing to check (all switched off). Production list v4 can go.
2. Fix the two translated-guide converter problems before go-live (then re-convert and patch fr/de/es/ja WebFOCUS), or after? Plan to follow in `docs/planning.md` for approval.
3. Sort the older translated findings before go-live, or in Stage 3?

## 1. Why the last week felt like running in loops

- **One command at a time.** Every check was a command you started, watched and reported back on before the next one. On 583 versions, that is several hundred hand-offs.
- **New problems traced the same day.** Each check turned up a new kind of problem. It got traced and logged that day, so the next check waited and the day's plan changed.
- **One queue for everything.** Fixes, merges, backups, messages to other teams and new requests all came in together, with nothing saying which comes first.

## 2. How we work from now on

**Three lanes, each with its own owner.**

| Lane | Who | What runs there | Rule |
|---|---|---|---|
| **A: machine** | Claude starts it; nobody watches | Batches of checks, overnight; named download, unpack and conversion runs | **One run at a time.** All runs write the same status files, so a lock refuses a second batch. A batch is a list of short runs, one product each. It keeps going past failures, resumes where it stopped if restarted, and leaves one summary file. |
| **B: agents** | Claude, with parallel helper agents | Reading the night's results and tracing new problems (one agent per family, read-only); building fixes (one agent per Jira issue, each in its own copy of the code, with tests) | Agents never write to the shared folders or the published repos. Claude brings their work together and checks it before it goes anywhere. |
| **C: you** | You | Signing in each morning, decisions, approving merges, messages to other teams | One 15-minute slot each morning, from **Today**. At most three decisions a day. |

**Two machine limits the lanes are built around.**

- **Memory runs low overnight.** A long check holds every finding in memory until it ends. So a batch is now one short run per product, and each run gives its memory back when it exits. Before each run, the batch checks free memory. Under 3 GB, it waits up to 30 minutes and notes the wait in the summary. Nothing heavy runs beside a batch: no agents, no conversions.
- **The Google sign-in lasts 16 hours.** Claude and its agents stop working when it lapses. The batches do not, because they read only public sites (staging and docs.tibco.com). So:
  - all night work is a batch started in the evening;
  - nothing at night depends on Claude;
  - each morning starts with you signing in again, then Claude reads the night's summary.
  - Anything that writes to Google Drive is started right after a sign-in, and must finish within 16 hours or be able to resume.

**Rules against spiralling.**

1. **One focus per day**, as in the calendar below.
2. **A problem found by a check is logged, not chased.** The morning triage gives it a Jira issue, and it gets fixed in a planned fix window, never the same day.
3. **A new request goes to the parking lot (§5) with a date.** Only a go-live blocker jumps the queue. A go-live blocker means a reader of the newest version cannot find or read a page.
4. **Merges to `wip` happen only in release windows** (R1–R4). Within a window they are **spread out**: a group of about five repos at a time, and the next group only once staging shows the previous one rebuilt.
5. **You get one note a day:** what ran overnight, what was found, and what is decided next.

## 3. Calendar (PROPOSED, 30 Nov; the 12–30 Nov calendar is in `docs/history/closeout-12-30-nov.md`)

Go-live **Mon 14 Dec**; old site off **Thu 31 Dec**.

| Day | Focus | Lane A: machine | Lane B: agents | Lane C: you |
|---|---|---|---|---|
| **Tue 1 Dec** | Last checks | Done: the 12 "unchecked" newest were switched-off versions; every published version is checked | Plan for the translated converter fixes (label text, Japanese anchors, INDEX topic) | Paste UAT row 22; decisions 1–3 above; AEM team on translated layout |
| **Wed 2 – Thu 3** | Production list v4 | – | Triage the night batch; if approved, build the converter fixes with tests | Send production list v4 to Digital Platform |
| **Fri 4 – Tue 8** | Translated fixes | Re-convert the affected translated versions; one PR per repo to `wip` | Compare with `wip`, patch only what changed (no sync over repo fixes) | Approve PRs |
| **Wed 9 – Thu 10** | Re-check | Staging re-check of what changed | Triage | Writer onboarding sessions (DOCOPS-398, due 11 Dec) |
| **Fri 11 Dec** | **Go / no-go** | – | – | Go / no-go against §4 |
| **Mon 14 Dec** | **Go-live** | – | – | – |
| **15 – 31 Dec** | Stage 3, old-site close | Older versions: 82 unchecked TIBCO, older ibi, older translated findings; Streaming once AEM serves it | Triage | Close the backups (DOCOPS-281, 283) and collect old addresses for help with no redirect map (DOCOPS-322, 279) **before Thu 31 Dec** |

## 4. Go / no-go on Fri 11 Dec (PROPOSED)

Ready when:

- Every newest version (TIBCO without Streaming, ibi, Statistica) has a check result, and every finding is logged, explained or clean.
- No go-live blocker is open on our side. AEM-side items (344, 345, 346, 351, 353) are reported, with the AEM team's answer noted.
- Redirect maps are loaded by AEM (DOCOPS-271), or the AEM team has said when they will be.
- The translated WebFOCUS guides lose no text we can fix (decision 2).

## 5. Parking lot (dated, not now)

| Item | Slot |
|---|---|
| **Merge rule:** all-or-nothing siblings was measured and rejected (pages more than double). **The user chose pages by menu depth instead, EMS 10.5.1 first** (Phase 78, DOCOPS-367): 214 pages for 10.5.1 (159 today), older EMS versions unchanged. Waiting for approval of the Phase 78 plan; the build is Mon 16, and 10.5.1 goes out with R2 as one commit (about 400 files). | Approval Fri 13; build Mon 16 |
| Writers' draft comments published in the original help ("Draft comments:"; 16 versions, 7 families; `source`): drop them in conversion? | Writers, after 30 Nov |
| Statistica 14.4.0 text findings: most are Greek letters the source double-escapes (`&amp;alpha;`, so the old site showed the literal code, and our page shows the letter): `source`. To check as possibly real: `_templates/Whats-New.md` (25 sentences) and `itrees-results-manager-tab.md` (3). Data Virtualization: 81% of its old findings are cleared by the 12 Nov checker fix. | **Last priority**, after TIBCO and ibi (user, 13 Nov) |
| FOCUS 9.3.4 publishes Flare's generated `_globalpages` pages (contents, title): found by the DOCOPS-349 fixer, our converter | Triage, Fri 13 (fold into an existing issue or a new kind) |
| Spotfire backup run summary → close DOCOPS-283 | Whenever you paste it, by Fri 27 |
| ibi: confirm the 18 hand-obtained PDF-only versions are on Google Drive → close DOCOPS-281 | By Fri 27 |
| Streaming `content-fix` (its `wip` has its own commit, so a real merge is needed) | R3 |
| Streaming Model Management Server guide (46 pages × 11.2.0/11.2.1, never converted; from the writers' Markdown at the release tags; own menu entry). Phase 84, DOCOPS-381: built and pushed to `content-fix` 18 Nov (0 validate errors); goes to `wip` with Streaming | R3 |
| Doubled headings in 38 products (DOCOPS-336) | D5 decides R2 or after 30 Nov |
| Team requirements (DOCOPS-355–359) | Owned by those teams; notes when they move |
| GEMS 1.2.0 (Messaging): the source is already Markdown (Docusaurus), so it needs restructuring into the AEM layout, not conversion (user, 30 Nov). Taken out of the conversion list, migrate decision recorded. The repo has only 1.1.0 PDFs and reference files | To schedule |
| PDFs, translated help, search, help-button links, layout and browser checks | After 30 Nov |
| Translated WebFOCUS layout differs from English (English reframed in Phase 63; fr/de/es/ja keep the Flare folder names, so addresses do not match across languages). Changing it means mass deletions and additions on AEM's side | **Decided (user, 1 Dec): restructure to match English, one version at a time, newest first, with the converter fixes in the same rebuild.** Plan: `docs/planning.md` Phase 97 (proposed) |
| Pages under heading rows not served or not in the staging menu (DOCOPS-351; 1,236 pages, 18 repos; UAT Tibco row 22) | AEM's answer; nothing on our side unless they ask us to lift the pages in toc.yml |
| Writer onboarding: training, branch model (branch from `main`, preview on `wip`, each product goes live on its own), handbook. Plan `docs/writer-onboarding.md`, DOCOPS-398 | Plan approval now; rehearsal after go-live; sessions early Dec once it exits |

## 6. Karan's list: what Integration publishes (engineering request, D3)

**The source.** `cache/Integration Products migration to new docsite - versions.csv` lists 1,166 versions of the Integration families:

| Family | Versions |
|---|---|
| BW plug-ins | 661 |
| BusinessWorks | 177 |
| Cloud | 129 |
| Integration Platform | 114 |
| TRA | 55 |
| Platform | 30 |

**The rule.** For every version on this list, **"Karan's decision" is final** (user, 12 Nov). It wins over our own migrate column, over the support report's retirements, and over what is already published. Karan changed the earlier column on 44 rows.

**Against what is published today.** The full list is `reports/karan-decision-changes-2026-11-12.csv`.

| Change | Versions | Which |
|---|---|---|
| **Add:** migrate, never published | **27** | Control Plane 1.3.0–1.17.0 (16); Platform 1.0.0, 1.1.0; BusinessWorks 6.11.0, 5.15.1, 5.15.0; SmartMapper Enterprise Server 6.0.0, 6.0.1; BWCE 2.10.0; Hybrid Integration Connectivity Add-on 3.11.0; and 2 versions **retired** in the support report: BW plug-in for CICS 2.4.1 and for Files 8.2.0 |
| **Remove:** published, but do not migrate | **80** | BW plug-ins 64 (the 25 held for engineering since 2 Nov are among them); TRA 11 (Runtime Agent 5.12.2 and 5.12.3, Administrator 5.12.2, Designer Add-in 1.0.0–1.5.0); BusinessWorks 3 (BusinessWorks Enterprise 3.10.0 and 3.11.0, the AWS Marketplace subscription 2.3.1); Cloud 2 (BusinessWorks and Flogo pay-as-you-go 2.8.0 and 2.11.0) |
| Already as decided | 1,057 | – |

**Where the packages are.** 25 of the 27 additions are in the TIBCO backup and on the old site. The 2 retired ones are in neither the backup nor the local files, so they must come from the old site before 30 Nov.

My guess of 33 older BW plug-in versions is dropped: Karan marks all 33 "do not migrate".

**Steps (Jira first: one sub-task for the whole list):**

| Step | When | What |
|---|---|---|
| K1 | Fri 13, before R1 (no batch running) | Karan's decision written into the catalog's `migrate_decision`, as a manual decision a refresh cannot undo, with the selection to match. Retirement overridden for CICS 2.4.1 and Files 8.2.0. The batch builder skips "do not migrate" versions from then on. |
| K2 | Mon 16, day | The 80 removed from `content-fix`, the way DOCOPS-316 did it (version folders, version lists, redirect maps). Goes out with R2, so they are gone before go-live. |
| K3 | Fri 13, night | The 27 additions downloaded and unpacked, at the start of Batch 2 |
| K3 | Mon 16 – Tue 17, day | Converted, pages merged, published to `content-fix`. Out with R2 (Thu 19) and checked in Batch 4. If a version does not convert cleanly, it moves to R3 (Thu 26) and is logged. |

**Found 12 Nov (published BW plug-ins).** 184 of the 253 published BW plug-in versions had no unpacked original on this machine. The TIBCO backup run deleted the packages after uploading them, and their unpacked folders were gone as well. Every other TIBCO family is complete.

Without the originals, these versions cannot be checked, now or after 30 Nov. Batch 1b downloads all of them again from the old site: about 2 GB, with 63 GB free. The 3 retired Facebook and Twitter versions are not held anywhere.

## 6a. Delta migration: what was released since the last catalog refresh

**Why.** The catalog was last refreshed from docs.tibco.com on **5 Nov** (DOCOPS-333). Versions released since then, and releases still being written, are not converted.

**The limit.** A refresh reads the old site, so **the last possible refresh is before Mon 30 Nov**. After that, a new release can only come in as a ZIP supplied by hand, until the publishing pipeline is joined to the product builds (DOCOPS-359).

**Three passes:**

| Step | When | What |
|---|---|---|
| Δ1 refresh | Mon 16, day | Catalog refresh, first as a test run that lists what is new without writing anything: new versions and new products since 5 Nov, all BUs. The list goes in the morning note. Then the real refresh, with the end-of-support report re-applied. |
| Δ1 runs | Mon 16 night, then Tue 17 – Wed 18 | Download and unpack the new versions in the Mon 16 night batch; convert, merge and publish them to `content-fix` with K3 and the fixes. Out with R2 (Thu 19), checked in Batch 4. |
| Δ2 in-progress releases | ZIPs by **Tue 17, noon** for R2; later ones for R3 (Thu 26) | Releases whose documentation is not yet on the old site. You collect the ZIPs from the writers into `cache/manual-zips/` (one file per version, product and version in the name). Claude files each one as hand-supplied, so a later refresh cannot replace it. A new version of a known product gets its catalog row added on the way in. A brand-new product needs its catalog entry first. Then the same convert, merge and publish steps. |
| Δ3 final refresh | **Fri 27**, day; packages that night | Last refresh while the old site is up. Everything new since Δ1 is listed, and that night's batch downloads its packages to disk and adds them to the TIBCO backup, so they survive the shutdown. Converted and published in **R4** (early December), with nothing waiting on the old site. |
| After 30 Nov | Ongoing | New releases only as hand-supplied ZIPs (the Δ2 path) |

**Rules for what a refresh finds:**

- A new version is selected as usual: an active version converts, an archived one does not, a retired one is skipped.
- A new version of a product on **Karan's list** is not covered by his decision. It is selected by default, because it is the current release, and goes on a short list for Karan to confirm. If he says "do not migrate", it is removed in the next release window.
- A refresh never undoes a manual decision: Karan's, the retirement overrides, or the migrate column.
- A refresh writes the status files, so it runs only when no batch is running.

## 7. Decisions

| # | Decision | Answer |
|---|---|---|
| D1 | How `content-fix` reaches `wip` (R1: 20 TIBCO and 7 ibi repos) | **Claude merges, spread out** in groups of about five, each after the previous rebuild shows on staging; fetch first; Streaming held to R3 (user, 12 Nov). **Changed 18 Nov (user, after Digital Platform reported 383 queued builds): standard PR merge.** One GitHub PR per repo (`content-fix` → `wip`), merged with a merge commit (not squash or rebase; `content-fix` is never deleted). No direct pushes to `wip`. Use the `magrawal-tibco` token. Stop on a conflict. Pace stays as above. It stands until Digital Platform says otherwise (18 Nov: 19 pushes, 63 commits, 282 version folders). **Trigger confirmed (Digital Platform via the user, Fri 20):** one build per version per push, so a PR queues as many builds as the versions it touches. Size and pace PRs by versions touched, and bundle every pending fix for a version into one PR. |
| D2 | Claude starts the calendar's runs, keeps going past failures, and reports in the morning | **Yes** (user, 12 Nov) |
| D3 | Which Integration versions to publish | **Karan's decision is final** for the 1,166 versions on his list: 27 to add, 80 to remove, both before go-live (§6; user, 12 Nov) |
| D4 | Parallel agents for triage and fixes | **Yes** (user, 12 Nov). Not while a batch runs (memory). |
| D5 | Which fixes go into R2 | **All of them** (user, 12 Nov: "go ahead with the remaining suggested fixes"); weekend fixes included (user, 14 Nov: "fixes if required"): R002 (360), the list fix (370), Phase 80 renames. 371's fallback stays off unless AEM cannot keep `<samp>`/`<var>`. |
| D6 | The TIBCO versions with no package on the old site: 82 on 12 Nov. **13 Nov:** 23 uploaded by hand (checksums verified), 29 marked not required by the user; **33 left** (`C:/tmp/handzips/still-missing.csv`). 30 are for the user to obtain; 3 BW plug-in additions (K3) have never been tried, so the backup script fetches them after batch-fixes ends (it deletes workspace ZIPs). | Fri 20 |
| D7 | Delta before go-live: which new versions from Δ1 go into R2, and the cut-off for hand-supplied ZIPs | Mon 16, from the refresh list. Recommendation: all of Δ1, and ZIPs received by Tue 17 noon; anything later goes in R3 (§6a). |
| D8 | AEM cuts product folder names after 50 characters | **We shorten them (Phase 80, DOCOPS-372)**, as AEM is not expected to lift the limit (user, 14 Nov): 116 products, the whole BW plug-in family included. Non-BW families renamed one family at a time from Sat 14. **BW plug-ins wait** until AEM confirms it cannot lift the limit (user, 14 Nov). |
| D9 | Data Management's repo name has an underscore, which Cloud Run rejects | **Renamed both repos to hyphens on GitHub** (user, 14 Nov: "lets do it"); the build then went through. |
| D10 | EMS 10.5.1's new layout before R2 | **Pushed Sun 15** (user: part of the weekend's pushes) |

## 8. Reporting a problem: Jira and the UAT sheet

Every kind of problem found in testing goes in two places.

- **Jira (DOCOPS)** is our own tracker. There is one sub-task per kind, as Phase 77 set up, and the triage file links each finding to it.
- **The UAT sheet** ("TIBCO_IBI_Spotfire UAT Sheet", Tibco UAT tab; export `cache/TIbco_IBI_Spotfire UAT Sheet - Tibco UAT.pdf`) is what you report from. It gets every problem with the **site, the pipeline or AEM**.

**What triage hands you.** Each morning's triage writes `reports/uat-sheet-rows-<date>.csv` with the sheet's own columns, ready to paste. It covers only kinds not already in the sheet.

| Column | What triage fills in |
|---|---|
| Type | Desktop or PDF |
| Issue description | What is wrong, an example heading or page, the staging URL, the GitHub URL, and "Related issue #…" where the sheet already has one |
| Category | Design or Content |
| Priority | Critical, High or Medium |
| Found In | Product and version |
| Reporter | Mayur |
| Status | New |
| Stage Issue link | The staging URL |
| Comments | The Jira key, and how many versions and pages are hit |

You add the screenshot and the assignee. After pasting, tell Claude the row numbers, and they go into the Jira note.

**Mapped so far:**

- The sheet's anchor rows (comma, colon, brackets, slash, en dash, repeated heading, `<`) are DOCOPS-345 and 353.
- The Streaming row is DOCOPS-346.

**Not in the sheet yet; first batch of rows on Fri 13, replacing the separate AEM report:**

- DOCOPS-344: pages shown nearly empty.
- DOCOPS-351: pages under a heading row hidden from the menu or not found, which is the 96-page list in `reports/verify/aem-content-missing.csv`.
- The lowercase-anchor case of DOCOPS-345.
- The questions on duplicate menu entries.

## 7a. Fixes built for D5 (Mon 16)

**Status 12 Nov evening (user: "go ahead with the remaining suggested fixes"):**
- All five branches are merged into the tool. The full suite passes: 2,507 tests.
- **Applied:**
  - DOCOPS-354: 7 of 8 versions re-published on `content-fix`; they go out with R1 on Fri 13.
  - The `&lt;` test page: FTL 7.3.0, Persistence Status Objects, also with R1.
  - The checker fix, live from Batch 2 on.
- **Still to apply:**
  - 349 and 343/362/363: re-convert Mon 16 – Tue 17, out with R2.
  - 360: an in-place repair or re-convert, once the test page reads right on staging.

~~Each fix sits on its own branch with tests. Nothing is merged or re-converted until D5.~~ When merging: `fix/ftl-301`, `fix/anchors` and `fix/verify-bw` each add a finding code (the register count conflicts), and `fix/anchors` and `fix/angle-brackets` both touch `utils/anchors.py`. Merge them one by one, and run the full suite after each.

| Jira | Branch | What it fixes | Re-run to apply |
|---|---|---|---|
| DOCOPS-349 | `fix/default-htm` (71378d4) | Real pages named `default` / `index` below the help root were dropped | EMS 10.4.0–10.5.1 (6); ibi WebFOCUS Client 9.3.0–9.3.8 (with 9.3.5's translations); ibi FOCUS 9.3.0–9.3.8. One page each. |
| DOCOPS-354 (applied to all 8; Flogo 2.26.8 with SQL Direct kept separate, version-scoped) | `fix/ftl-301` (4045308) | Cause was old data: FTL/eFTL 7.1.3 were merged before the old site listed their pages, and never rebuilt, so their redirect files hold no pages. The branch adds a publishing warning so this cannot pass silently again. | **No re-conversion:** re-merge and re-publish FTL and eFTL 7.1.3, Flogo 2.26.8 and 3.0.1, and 4 BusinessConnect Container Edition versions. 6 more versions need URL patterns first (DOCOPS-322). |
| DOCOPS-360 (and most of 353) | `fix/angle-brackets` (d9b71f9) | `<` in text was written as `\<`, which AEM shows as `\&lt;`: placeholders like `<host>` read wrong in prose, lists and headings on hundreds of pages (FTL 7.1.1 alone: 575). Now written as `&lt;`; menu paths escaped; anchors unchanged. | First confirm on staging that `&lt;` in plain text shows as `<` (a one-page test, riding R1). Then either re-convert the affected families, or, much cheaper, a new in-place repair of the published pages (R002, not built; about half a day). |
| DOCOPS-343, 362, 363 | `fix/anchors` (f87b912, 248c4c1) | Links to headings containing code pointed at a wrong, dashed target; EMS caption bookmarks running over several lines cut pages short on staging. Heading targets are now read from the heading as written; split bookmark names are not written; `validate` reports both. BusinessEvents figure/GUID links point at bookmarks the source never had: triaged `source` (Claude, 12 Nov; reversible). | EMS 10.4.0–10.5.1 (6): convert, merge, publish. Links to headings with code: convert and merge each affected version (Flogo PAYG 2.11.0, BE 6.3.2 and 6.4.0 measured; a per-version count chooses the rest). |
| DOCOPS-366 (checker) | `fix/verify-bw` (571e526) | Four false findings in the check: bookmarks on a page's own heading; DITA's legal page moved last; `<var>`, `< x >` and fences in list items. Plus a new error when a version's whole menu was lost. Measured on the 73 BW plug-in versions: 83 false findings gone, 2 real errors raised (the SAP versions of DOCOPS-365). | **Merged 12 Nov** (user: go ahead). Delete its 8 triage entries after Batch 2 re-checks those versions. No content change. |

## 8a. Jira guardrails (user, 12 Nov)

Claude creates, updates and closes Jira issues itself, within these limits.

1. **One issue per workstream or per kind of problem**, never one per step, run, batch or release. Steps, runs and releases are dated notes on the issue they belong to.
2. **A new issue only for:**
   - a new workstream of at least 2 hours of work;
   - a new kind of problem found by a check (the Phase 77 rule);
   - a team requirement.

   Anything else is a note.
3. **Story points measure Claude-assisted effort** (1 = 8 h, 0.25 = 2 h, the smallest step):
   - on sub-tasks only;
   - nothing for machine time or waiting;
   - most sub-tasks 1 or less;
   - changed at close only if off by 0.5 or more.
4. **Close as soon as the issue's exit is met**, with a closing note; Canceled if it is overtaken.
5. **Expected new issues to 30 Nov:**
   - DOCOPS-364, Karan's list (created 12 Nov, 1 SP);
   - one for the delta migration, covering all three passes (§6a), created when Δ1 runs;
   - one per new kind of problem from triage.

   Fixes are noted on the existing issues (343–363). Releases R1–R4 are notes on DOCOPS-313 and on the issue each release carries. More new issues than these needs a reason in the morning note.

## 8b. Where we stand: one status page (user, 12 Nov; built 13 Nov)

**Why.** When anyone asks, you need one place that says where the migration stands, how much is left, how much effort went in and is left, and which team owes what. Today that is spread over a dated report (`reports/migration-status-2026-11-12.md`, stale the next day), the per-version page (`reports/conversion-status.html`), Jira and this plan.

**What.** A first tab, **"Where we stand"**, on `reports/conversion-status.html`, plus a short text copy, `reports/status-latest.md`, to paste into an email or chat. Both are rebuilt every morning in the triage step, and both carry an "as of" time.

| Part | Shows | Read from |
|---|---|---|
| Headline | Days to go-live and to the old site's shutdown; versions migrated, published and checked on staging, each against its total | `versions.csv`, `state.db` |
| Areas | One row per area: migration (conversion), publishing, staging checks, problems found, Karan's list, delta migration, redirects, backups, team requirements, translated help, writer spot-checks. Each row gives status (done / on track / at risk / blocked), done and left, the responsible team, the next date, and its Jira issues. | Counts from the catalog and the check results. The rest from a small hand-kept file, `config/status-areas.yaml`: per area its name, team, Jira keys, plan section, next date and one-line status. Claude updates it with the morning note. |
| Effort | Story points done, in progress and to do per area and in total; the time since the first issue | The DOCOPS snapshot (`fetch_docops.py`), by the areas' Jira keys |
| Pending by team | What each of the three teams owes, with dates (user, 12 Nov). **TechDocs** (us): our fixes and runs, writers' spot-checks and in-progress ZIPs, and the open decisions D5–D7. **Digital Platform**: the AEM site and staging problems, UAT sheet rows, redirect loading, and the PRISM integration. **Engineering**: Karan's Integration decisions; the product teams (Messaging, iProcess, Streaming, Scribe); support's end-of-support reports. | A problem kind's owner from its triage decision (`platform` = Digital Platform; ours and `source` = TechDocs); open Jira issues by area; the decisions table in this plan |

**Built by** a helper agent in its own copy of the code, during the waits between the R1 merge groups on **Fri 13**. Claude reviews it before it is merged. It only reads; it changes nothing in the catalog or the repos. Jira: a note on DOCOPS-280 (Phase 65 built the page), no new issue; 0.5 SP added there if it takes over 4 h.

**Each morning (after sign-in), Claude:**
1. Updates `config/status-areas.yaml` from the night's results: status, next dates.
2. Runs `.venv/Scripts/python scratch/fetch_docops.py`.
3. Runs `.venv/Scripts/python scratch/build_conversion_status.py`.
4. Runs `scratch/publish_status.sh`: copies the page to `C:/github/apps-script/report.html`, `clasp push`, and moves the shared web-app deployment ("TIBCO++ Docs Migration Status") to the new version, so others see the live report (user, 13 Nov). **Every** rebuild of the page is followed by this step, not only the morning one.

The page and `reports/status-latest.md` are then current. Built 13 Nov (DOCOPS-280).

**Health per business unit (user, Fri 20 Nov; built and published Fri 20, status page @15).** The headline's TIBCO / IBI / Spotfire lines each get a health light, **on track / at risk / blocked**, and one short reason, on the page and in `status-latest.md`.
- **Worked out from four signals**, each a share of the BU's versions in the migration: *converted*; *in the repositories*; *checked* (on staging, or against our own copy where the BU has no staging, i.e. Spotfire); *findings understood* (of the checked, clean, explained or logged in Jira). The light is the weakest signal: 95% or more on track, 80–95% at risk, under 80% blocked. The reason names the weakest signal and what it waits on.
- **UAT sheet (user, Fri 20):** the BU's own tab (Tibco UAT, IBI UAT, Spotfire UAT) also counts. Open = New, In progress, Needs Discussion; Completed means Digital Platform's fix is ready for **our** retest (shown as "waiting on us", not open); Closed and Not a bug are done. Any open Critical or High row makes the BU at risk (user, Fri 20: Critical means risk, not blocked); UAT rows alone never make it blocked. The reason names the count. Read from the user's .xlsx download (`cache/TIbco_IBI_Spotfire UAT Sheet.xlsx`, all tabs, `scratch/read_xlsx.py`, standard library); the file's date shows beside the light. Direct Google read is not possible: gcloud's sign-in no longer grants Sheets (20 Nov).
- **Retesting Completed rows (user, Fri 20):** we check each Completed row on staging, and the user marks it Closed (or back to In progress with a comment) in the sheet. Claude writes the results as a paste-ready list.
- **Set by hand when the numbers mislead:** an optional `bu_health:` entry in `config/status-areas.yaml` (status + reason) wins over the rule, and the page marks it "set by hand".
- **First reading (sheet as downloaded 20 Nov, before the retest results are in the sheet):** TIBCO at risk (83% checked on staging; 8 Critical and 15 High UAT rows open); IBI blocked (42% checked on staging, 10 products not yet served by Digital Platform; 1 Critical and 5 High open); Spotfire blocked (74% of findings understood; no UAT rows yet). Completed, waiting on our retest: TIBCO 7, IBI 6.
- **Fri 20, later (user):** Spotfire left out of the whole page (`NOT_OURS` in `build_conversion_status.py`; handed to Digital Platform 19 Nov). New look: blue header band, pill tabs, a health card per business unit (table folded under it), tinted status pills; colours stay the validated ramp and status palette. Published @16.
- Code: `status_page.uat_summary` and `bu_health`, `build_conversion_status.py` (reads the .xlsx), the page template (Health and UAT columns) and `render_markdown`; tests in `tests/unit/test_status_page.py`. Jira: dated note on DOCOPS-280. To refresh the UAT numbers, the user downloads the sheet again over the same file.

## 9. How a batch is run (for reference)

- `scratch/overnight_batch.py <file> --target <repos> --bu <bu> --family <f> ...` writes the batch file: one line per product, newest version.
- `scratch/overnight.sh <file>` runs it and writes `<file>.summary` and `<file>.logs/`. Run it again to resume.
- Batch files and summaries live in `cache/overnight/` (not committed).
- **Never edit `scratch/overnight.sh` while a batch runs.** Bash reads a script as it goes, so editing it mid-run cut Batch 1 off before its last line, on 12 Nov. Its one run had already finished.
