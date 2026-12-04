# Documentation migration: where we stand

As of 4 Dec 2026, 12:47 (Jira as of Wed 2 Dec).

- **Go-live:** Mon 14 Dec, in 10 days. **Old site switched off:** Thu 31 Dec, in 27 days.
- **725 documentation versions are in the migration.** Converted: 725 (100%). In the new site's repositories: 725 (100%). Checked page by page on the staging site: 725 of the 725 in the repositories.
  - TIBCO: **at risk**: open UAT rows: 2 Critical and 7 High; 10 UAT rows fixed by Digital Platform, waiting on our retest. 523 versions; 523 converted, 523 in the repositories, 523 checked on staging (70 of them have only PDFs, nothing to check page by page).
  - IBI: **at risk** (set by hand): All 202 versions checked in English, every finding understood; all 7 ibi guide repositories ready for production. Open with Digital Platform: some pictures not in the picture library (UAT). Translated help goes live 14 Dec as it is, then moves to the English layout one language and version at a time (all translated WebFOCUS Client, App Studio and Reporting Server units done 1-4 Dec).. 202 versions; 202 converted, 202 in the repositories, 202 checked on staging (106 of them have only PDFs, nothing to check page by page).
  - UAT sheet as downloaded 2026-12-04 12:45: https://docs.google.com/spreadsheets/d/1lcMg602HoTxxvMTQnrzEt2i4Ft2Z4ch0dwmmIlZo6eg/edit?usp=sharing.

## Areas

- **Converting the documentation**: on track (725 of 725 versions done). Karan's additions, the list fix (DOCOPS-370) and the 13 versions the 5 Nov refresh missed are converted; two Messaging versions in another help format wait on a decision (DOCOPS-355). Next, Fri 27 Nov: Convert what the last catalog refresh finds. Owner: TechDocs.
- **Publishing to the new site**: on track (725 of 725 versions done). All 30 repositories are ready for production under Digital Platform's rule (no major content problem open; checked 30 Nov and 1 Dec): the last findings on Flogo, Foresight and General were checked on staging and needed no page change. Production list v4 ready to send. Next, Fri 4 Dec: Send production list v4 (30 repositories) to Digital Platform. Owner: TechDocs.
- **Checking the new site (staging)**: on track (725 of 725 versions done). Every published version is checked on staging (725 of 725). The 94 versions earlier shown as not checked were all switched off on purpose (not migrated) and are no longer counted. Next, Wed 9 Dec: Re-check what changed since the last checks, before the go / no-go on Fri 11 Dec. Owner: TechDocs.
- **Problems found by the checks**: on track (913 of 920 finding types done). The last content findings holding repositories back were cleared 30 Nov. Translated help checks (French, German, Spanish, Japanese) sorted 30 Nov: the converter lost the text of 420 notes, and links to Japanese and accented headings missed; both fixed 1 Dec and going out with the translated layout change. Next, Fri 11 Dec: Go / no-go: every finding logged, explained or fixed. Owner: TechDocs.
- **Go-live blockers on the new site**: at risk (0 of 2 Jira items done). Pages placed under a heading row in the menu are left out of the staging menu, and some are not served at all (Patterns 6.1.2 Query Commands answers 404): 1,236 pages in 18 repositories listed for Digital Platform (UAT row 22, updated 30 Nov). Per Digital Platform's rule these do not hold repositories back from production. Next, to confirm: Digital Platform answers on pages under heading rows (UAT row 22). Owner: Digital Platform.
- **Which Integration versions to publish (Karan's list)**: on track (107 of 107 changes done). Engineering's list is final for 1,166 Integration versions; the 80 removals and 26 of the 27 additions are in the repositories (checked 4 Dec); one PDF-only addition has no site repository yet. Next, to confirm: A repository for the Integration Platform family, or drop that one addition. Owner: TechDocs.
- **Releases since 5 Nov (delta migration)**: on track (0 of 1 Jira items done). Refreshed Sun 15 (17 new versions) and checked against the live site Tue 17 (13 versions no batch had picked up); all are converted and on their way with release 2. The last refresh is Fri 27, before the old site closes. Next, Fri 27 Nov: Last catalog refresh; its new versions are converted the same day. Owner: TechDocs.
- **Old links keep working (redirects)**: at risk (2 of 4 Jira items done). 310 old addresses and help buttons tried on staging (Fri 20): 86 open the right page and every bad address is handled safely; about a quarter of the misses wait on our release 2 merge, the rest (old product pages, Go links, /emp/ addresses, translated ibi help, some help buttons) are with Digital Platform. Next, Tue 24 Nov: Digital Platform answers the redirect findings; we retest after the release 2 merge. Owner: Digital Platform.
- **Backups of the original help packages**: on track (0 of 3 Jira items done). TIBCO is on the shared drive (1,988 of 2,018 versions; 30 are being obtained by hand, 29 more marked not needed), ibi on Google Drive. Next, Fri 27 Nov: Close the backups (ibi count confirmed). Owner: TechDocs.
- **Product teams' own requirements**: on track (0 of 5 Jira items done). Messaging, iProcess, Scribe and Streaming need more than conversion, and the publishing pipeline is being joined to PRISM and the product builds; most finish after go-live (14 Dec). Next, to confirm: Each team's next step, noted as it moves. Owner: Engineering.
- **Translated help**: on track (1 of 2 Jira items done). Translated help goes live on 14 Dec as it is; each language of each version then moves to the same layout as English, newest first, one at a time to keep the load on the site low. Moved so far (1-4 Dec): WebFOCUS Client in all four languages (9.3.0 Japanese only; 9.3.5 to 9.3.8 in all), App Studio Japanese 9.3.5 to 9.3.8 and Reporting Server Japanese 9.3.0 to 9.3.8. App Studio Japanese 9.3.0 stays as it is. Old page addresses to take down are listed per unit for Digital Platform. Next, Mon 7 Dec: Send Digital Platform the old-address lists; confirm on staging that the translated pages show. Owner: TechDocs.
- **Writers' spot-checks**: on track (0 of 2 Jira items done). Writers spot-check the migrated help after go-live (14 Dec). Next, after 14 Dec: Writers spot-check each family. Owner: TechDocs.

## Effort

Work started Fri 25 Sep, 70 days ago. Effort logged in Jira: 89.25 points done, 19.75 in progress, 22.25 still to do (one point is one 8-hour day; Jira as of Wed 2 Dec).

- Converting the documentation: 39 done, 1 in progress, 3.75 to do
- Publishing to the new site: 1 done, 0 in progress, 0 to do
- Checking the new site (staging): 3.25 done, 2.75 in progress, 3 to do
- Problems found by the checks: 3.5 done, 3 in progress, 4 to do
- Go-live blockers on the new site: 0 done, 0 in progress, 1.25 to do
- Which Integration versions to publish (Karan's list): 1 done, 0 in progress, 0 to do
- Releases since 5 Nov (delta migration): 0 done, 1 in progress, 0 to do
- Old links keep working (redirects): 1.5 done, 0.75 in progress, 0 to do
- Backups of the original help packages: 0 done, 0.5 in progress, 0.75 to do
- Product teams' own requirements: 0 done, 1.75 in progress, 1 to do
- Translated help: 1 done, 1 in progress, 0 to do
- Writers' spot-checks: 0 done, 0 in progress, 7 to do
- Building the conversion tool, and earlier work: 39 done, 8 in progress, 1.5 to do

## What each team owes

**TechDocs**

- Mon 16 Nov, Decisions: Decide: Delta before go-live: which new versions from the 16 Nov catalog refresh go into release 2, and the cut-off for hand-supplied ZIPs
- Tue 17 Nov, Releases since 5 Nov (delta migration): Writers send the files of releases still in progress (by noon)
- Fri 20 Nov, Decisions: Decide: The TIBCO versions with no package on the old site: 82 on 12 Nov. 13 Nov: 23 uploaded by hand (checksums verified), 29 marked not required by the user; 33 left (C:/tmp/handzips/still-missing.csv). 30 are for the user to obtain; 3 BW plug-in additions (K3) have never been tried, so the backup script fetches them after batch-fixes ends (it deletes workspace ZIPs).
- Fri 27 Nov, Converting the documentation: Convert what the last catalog refresh finds
- Fri 27 Nov, Releases since 5 Nov (delta migration): Last catalog refresh; its new versions are converted the same day
- Fri 27 Nov, Old links keep working (redirects): Collect old addresses for help with no redirect map
- Fri 27 Nov, Backups of the original help packages: Close the backups (ibi count confirmed)
- Fri 4 Dec, Publishing to the new site: Send production list v4 (30 repositories) to Digital Platform
- Mon 7 Dec, Translated help: Send Digital Platform the old-address lists; confirm on staging that the translated pages show
- Wed 9 Dec, Checking the new site (staging): Re-check what changed since the last checks, before the go / no-go on Fri 11 Dec
- Fri 11 Dec, Problems found by the checks: Go / no-go: every finding logged, explained or fixed
- after 14 Dec, Writers' spot-checks: Writers spot-check each family
- to confirm, Which Integration versions to publish (Karan's list): A repository for the Integration Platform family, or drop that one addition
- 103 kinds of problem found by the checks, 7 still to sort at the morning triage
- 45 open items in Jira

**Digital Platform**

- Tue 24 Nov, Old links keep working (redirects): Redirect rules for old product pages, Go links, versions not migrated, /emp/ and letter-case addresses; fix the help-button misses (reports/redirects/findings-2026-11-21.md)
- to confirm, Problems found by the checks: Answer the site problems reported in the UAT sheet
- to confirm, Go-live blockers on the new site: Serve the 4 versions still missing on staging
- to confirm, Go-live blockers on the new site: Show pages under heading rows in the staging menu, or agree that we restructure our menus
- 6 kinds of problem found by the checks
- 6 open items in Jira

**Engineering**

- to confirm, Which Integration versions to publish (Karan's list): Confirm or decline new Integration versions the catalog refreshes find
- to confirm, Releases since 5 Nov (delta migration): Support sends the end-of-support report with its retirement dates again
- to confirm, Product teams' own requirements: Each team's next step, noted as it moves
- 4 open items in Jira
