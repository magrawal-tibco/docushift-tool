# Repos ready for Digital Platform to import to production (Fri 20 Nov 2026, 18:00)

A repo is **ready** when all our fixes are on `wip`, every version in it was checked on
staging after its last change, and every finding is understood: clean, explained, or a
known kind already logged in Jira. Data: `reports/import-readiness-2026-11-20.csv`
(`python scratch/import_readiness.py`). Versions not on `wip` (Karan's removals, never
published, still on `content-fix`) are not counted. Spotfire is handed over separately.
Open Critical/High rows in the UAT sheet are not included; check them before sending.

## Ready now

| Repo | Versions | Note |
|---|---|---|
| ibi Legacy | 14 | All clean; unchanged since 28 Oct. Checked against our files only, not on staging |

## Ready after a re-check (no open problems; changed by the 17–18 Nov push after their last check)

| Repo | Versions | Note |
|---|---|---|
| Adapters | 24 | |
| MFT | 14 | resources renamed today (row 1) |
| FTL | 12 | |
| ActiveSpaces | 9 | 5.1.2 and 5.2.1 (added 17 Nov) never checked |
| Cloud | 3 | |
| BusinessEvents | 2 | resources renamed today (row 1) |
| Scribe | 1 | |

## A few findings to triage first, then re-check

| Repo | Versions | Lost | Issues | Note |
|---|---|---|---|---|
| Foresight | 39 | 0 | 2 | |
| Messaging | 9 | 0 | 3 | |
| Mainframe | 10 | 0 | 3 | |
| General | 11 | 0 | 2 | 1 stale |
| TRA | 4 | 1 | 0 | |
| EMS | 7 | 1 | 0 | the lost one is 10.5.1, fixed by PR #2 today |
| Hawk | 7 | 1 | 1 | |
| BPM | 19 | 1 | 2 | |
| iProcess | 17 | 1 | 3 | |
| Fulfillment | 13 | 4 | 2 | |
| Flogo | 8 | 4 | 0 | |
| Data Management | 9 | 2 | 4 | |
| BusinessWorks | 12 | 2 | 4 | merged today (row 2) |
| ibi DI/ISM | 22 | 3 | 0 | merged today (PR #3) |
| ibi FOCUS | 19 | 0 | 9 | merged today |
| ibi Reporting Server | 23 | 8 | 1 | merged today |
| ibi Container Editions | 32 | 18 | 0 | merged today |

## Still merging (merge schedule, closeout plan)

ibi WebFOCUS (90 on `wip`, 22 stale), Platform, Streaming, BusinessConnect, BW plug-ins.
