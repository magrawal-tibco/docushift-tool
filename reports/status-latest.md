# Documentation migration: where we stand

As of 30 Nov 2026, 16:21 (Jira as of Wed 25 Nov).

- **Go-live:** Mon 14 Dec, in 14 days. **Old site switched off:** Thu 31 Dec, in 31 days.
- **725 documentation versions are in the migration.** Converted: 725 (100%). In the new site's repositories: 725 (100%). Checked page by page on the staging site: 725 of the 725 in the repositories.
  - TIBCO: **at risk**: open UAT rows: 3 Critical and 12 High; 1 UAT row fixed by Digital Platform, waiting on our retest. 523 versions; 523 converted, 523 in the repositories, 523 checked on staging (70 of them have only PDFs, nothing to check page by page).
  - IBI: **at risk** (set by hand): All 202 versions checked in English, every finding understood (WebFOCUS finished 27 Nov); all 7 ibi guide repos on the production list. Open with Digital Platform: some pictures not in the picture library (WebFOCUS, UAT row 22). Translated help (27 versions): brought up to date 27 Nov, checks paused 30 Nov.. 202 versions; 202 converted, 202 in the repositories, 202 checked on staging (106 of them have only PDFs, nothing to check page by page).
  - UAT sheet as downloaded 2026-11-28 11:37: https://docs.google.com/spreadsheets/d/1lcMg602HoTxxvMTQnrzEt2i4Ft2Z4ch0dwmmIlZo6eg/edit?usp=sharing.

## Areas

- **Converting the documentation**: on track (725 of 725 versions done). Karan's additions, the list fix (DOCOPS-370) and the 13 versions the 5 Nov refresh missed are converted; two Messaging versions in another help format wait on a decision (DOCOPS-355). Next, Fri 27 Nov: Convert what the last catalog refresh finds. Owner: TechDocs.
- **Publishing to the new site**: on track (725 of 725 versions done). Every pending fix is on wip. 26 Nov: text and pictures the converter dropped put back on 28 pages in 8 repos (21 versions), all built and re-checked by 27 Nov morning. Production list v3 drafted per Digital Platform's rule (a repo is ready unless a content problem is open); after the re-checks BPM, BusinessWorks, BW plug-ins and Platform moved to ready (27 Nov); Flogo, Foresight, Fulfillment and General still have a content finding open; 3 repos wait on a decision about empty pages. Next, Fri 27 Nov: Fix the 29 pages where a heading inside a list empties the rest of the page; then send production list v3. Owner: TechDocs.
- **Checking the new site (staging)**: on track (725 of 725 versions done). Checks now run in English only and re-read only pages rebuilt since the last check (WebFOCUS Client: 3 h instead of 6). TIBCO: every version with online help checked, every finding understood (27 Nov 06:38); the 94 left have only PDFs. ibi: all 202 checked (WebFOCUS finished 27 Nov 16:12), every WebFOCUS finding understood; Reporting Server 9.3.3 has 1 page to look at. Next, Mon 30 Nov: Re-check DI/ISM and Reporting Server for production; look at the Reporting Server 9.3.3 page. Owner: TechDocs.
- **Problems found by the checks**: on track (913 of 920 finding types done). Found on staging 26 Nov: a heading split over two lines in a table empties the page (EDISIM, fixed and live); a heading inside a list item drops the rest of the page (test on Activation Service confirmed 27 Nov; 29 more pages in 8 repos); pictures answer 404 in the picture library on 10 TIBCO repos, FOCUS and WebFOCUS (UAT rows); the converter dropped text on 28 pages (put back). Empty pages logged per repo in the UAT sheet. Next, Fri 27 Nov: Heading-in-list fix on the 29 pages; then the converter fixes for the dropped-text shapes. Owner: TechDocs.
- **Go-live blockers on the new site**: at risk (0 of 2 Jira items done). Product folder names cut at 50 characters: 114 of 116 renamed and served (BW plug-ins and Product and Service Catalog EBX 1.0.0 included). Versions not served on staging: 2, down from 61 (MCP Client 5.0.0 and Product and Service Catalog EBX 1.1.0, whose landing page shows but none of its pages; both reported to Digital Platform 27 Nov). Still open with Digital Platform: pages under a heading row are left out of the staging menu (seen in about 115 versions); the pages are served, readers cannot reach them from the menu. Per Digital Platform's rule these AEM-side issues do not hold repos back from production. Next, Mon 30 Nov: Digital Platform: serve the last 4 versions and answer the heading-row menu question, or we lift those pages one level in our menus. Owner: Digital Platform.
- **Which Integration versions to publish (Karan's list)**: on track (28 of 107 changes done). Engineering's list is final for 1,166 Integration versions; the 80 removals and 26 of the 27 additions are going out with release 2; one PDF-only addition has no site repository yet. Next, Thu 19 Nov: Out with release 2 (Thu 19); a repository for the Integration Platform family, or drop that one addition. Owner: TechDocs.
- **Releases since 5 Nov (delta migration)**: on track (0 of 1 Jira items done). Refreshed Sun 15 (17 new versions) and checked against the live site Tue 17 (13 versions no batch had picked up); all are converted and on their way with release 2. The last refresh is Fri 27, before the old site closes. Next, Fri 27 Nov: Last catalog refresh; its new versions are converted the same day. Owner: TechDocs.
- **Old links keep working (redirects)**: at risk (1 of 4 Jira items done). 310 old addresses and help buttons tried on staging (Fri 20): 86 open the right page and every bad address is handled safely; about a quarter of the misses wait on our release 2 merge, the rest (old product pages, Go links, /emp/ addresses, translated ibi help, some help buttons) are with Digital Platform. Next, Tue 24 Nov: Digital Platform answers the redirect findings; we retest after the release 2 merge. Owner: Digital Platform.
- **Backups of the original help packages**: on track (0 of 3 Jira items done). TIBCO is on the shared drive (1,988 of 2,018 versions; 30 are being obtained by hand, 29 more marked not needed), ibi on Google Drive. Next, Fri 27 Nov: Close the backups (ibi count confirmed). Owner: TechDocs.
- **Product teams' own requirements**: on track (0 of 5 Jira items done). Messaging, iProcess, Scribe and Streaming need more than conversion, and the publishing pipeline is being joined to PRISM and the product builds; most finish after go-live (14 Dec). Next, to confirm: Each team's next step, noted as it moves. Owner: Engineering.
- **Translated help**: on track (1 of 2 Jira items done). Checks of the translated help are planned after go-live (14 Dec). Next, after 14 Dec: Check the translated help on the new site. Owner: TechDocs.
- **Writers' spot-checks**: on track (0 of 2 Jira items done). Writers spot-check the migrated help after go-live (14 Dec). Next, after 14 Dec: Writers spot-check each family. Owner: TechDocs.

## Effort

Work started Fri 25 Sep, 66 days ago. Effort logged in Jira: 73.75 points done, 22 in progress, 27.75 still to do (one point is one 8-hour day; Jira as of Wed 25 Nov).

- Converting the documentation: 36.5 done, 3.5 in progress, 1.75 to do
- Publishing to the new site: 0 done, 1 in progress, 0 to do
- Checking the new site (staging): 2.75 done, 2.75 in progress, 3.5 to do
- Problems found by the checks: 1.25 done, 5.25 in progress, 4 to do
- Go-live blockers on the new site: 0 done, 0 in progress, 1.25 to do
- Which Integration versions to publish (Karan's list): 0 done, 1 in progress, 0 to do
- Releases since 5 Nov (delta migration): 0 done, 1 in progress, 0 to do
- Old links keep working (redirects): 1 done, 1.25 in progress, 0 to do
- Backups of the original help packages: 0 done, 0.5 in progress, 0.75 to do
- Product teams' own requirements: 0 done, 1.75 in progress, 1 to do
- Translated help: 1 done, 1 in progress, 0 to do
- Writers' spot-checks: 0 done, 0 in progress, 7 to do
- Building the conversion tool, and earlier work: 31.25 done, 3 in progress, 8.5 to do

## What each team owes

**TechDocs**

- Mon 16 Nov, Decisions: Decide: Delta before go-live: which new versions from the 16 Nov catalog refresh go into release 2, and the cut-off for hand-supplied ZIPs
- Tue 17 Nov, Releases since 5 Nov (delta migration): Writers send the files of releases still in progress (by noon)
- Thu 19 Nov, Which Integration versions to publish (Karan's list): Out with release 2 (Thu 19); a repository for the Integration Platform family, or drop that one addition
- Fri 20 Nov, Decisions: Decide: The TIBCO versions with no package on the old site: 82 on 12 Nov. 13 Nov: 23 uploaded by hand (checksums verified), 29 marked not required by the user; 33 left (C:/tmp/handzips/still-missing.csv). 30 are for the user to obtain; 3 BW plug-in additions (K3) have never been tried, so the backup script fetches them after batch-fixes ends (it deletes workspace ZIPs).
- Fri 27 Nov, Converting the documentation: Convert what the last catalog refresh finds
- Fri 27 Nov, Publishing to the new site: Fix the 29 pages where a heading inside a list empties the rest of the page; then send production list v3
- Fri 27 Nov, Problems found by the checks: Heading-in-list fix on the 29 pages; then the converter fixes for the dropped-text shapes
- Fri 27 Nov, Releases since 5 Nov (delta migration): Last catalog refresh; its new versions are converted the same day
- Fri 27 Nov, Old links keep working (redirects): Collect old addresses for help with no redirect map
- Fri 27 Nov, Backups of the original help packages: Close the backups (ibi count confirmed)
- Mon 30 Nov, Checking the new site (staging): Re-check DI/ISM and Reporting Server for production; look at the Reporting Server 9.3.3 page
- after 14 Dec, Translated help: Check the translated help on the new site
- after 14 Dec, Writers' spot-checks: Writers spot-check each family
- 105 kinds of problem found by the checks, 7 still to sort at the morning triage
- 57 open items in Jira

**Digital Platform**

- Tue 24 Nov, Old links keep working (redirects): Redirect rules for old product pages, Go links, versions not migrated, /emp/ and letter-case addresses; fix the help-button misses (reports/redirects/findings-2026-11-21.md)
- Mon 30 Nov, Go-live blockers on the new site: Digital Platform: serve the last 4 versions and answer the heading-row menu question, or we lift those pages one level in our menus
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
