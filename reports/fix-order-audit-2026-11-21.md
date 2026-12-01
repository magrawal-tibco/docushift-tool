# Fix-order audit, 21 Nov 2026

**Question (user, 20 Nov):** make sure that none of the older planned fixes breaks a fix done after it was planned.

**Short answer:** no later step undid an earlier fix. One earlier fix had gaps: R002 missed two Container Edition versions, now fixed. The real risk is ahead of us: re-publishing a version from the workspace undoes any fix made in its repo since. 61 versions are in that position. Phase 91 (planned, awaiting approval) makes the tool refuse such a re-publish.

## 1. Fixes made in the repos since early November: still in place?

| Fix | How it was applied | Check on 21 Nov | Result |
|---|---|---|---|
| R001 note labels (DOCOPS-250/313) | `repair apply` | `repair census` | In place: confirmed in 94 ibi and 382 TIBCO versions, needed in none |
| R002 backslash escapes (DOCOPS-360) | `repair apply`, 14 and 18 Nov | Exact census of every ibi and TIBCO repo (`scratch/r002_exact_census.py`) | In place, except Container Edition 9.3.7 and 9.3.8: 33 places the 18 Nov pass skipped. They were never fixed, not undone. Fixed today, `65a8161` on `content-fix`; re-check 0 |
| R004 / Phase 83 letter case (DOCOPS-374) | Renames in 8 repos, 17 Nov | `repair census` | Unchanged: the same 3 TIBCO versions as on 17 Nov |
| Menu titles (`docs_list_title`) | One line per `toc.yml`, 17 Nov | Folder history | No re-publish of these folders since |
| Doubled headings, by patch (Phase 76 step 6) | Repo patch, 19–20 Nov | Folder history | No re-publish since |
| Phase 80 folder renames | `git mv` on `content-fix` | `validate` guards the 50-character limit | No re-publish since |
| Phase 89 redirect rows (460) | Rows added, 20 Nov | — | Done yesterday |
| DV: 264 restored adapter links (DOCOPS-254) | Script, 18 Nov, in the repo and the workspace | The links with the restored texts, counted at the restore commit (`30e6175f`), the 19 Nov re-conversion (`b7d0eed5`), the 20 Nov restructure (`ec07247e`) and today | In place: 4,032 at every point, none lost. The script's dry run now offers 63 more cells; those are new matches after pages moved, not lost links, and are left alone |

The census `needed` figure for R002 (305 versions) was a counting artefact. For a version never recorded as fixed, `repair census` counts raw `git grep` matches, code samples included. Phase 91 step 5 adds an exact switch.

## 2. Older fixes not yet applied: how each goes out without undoing later work

| Older fix | State | Later fixes it could undo if re-published | Safe route |
|---|---|---|---|
| DOCOPS-370, content inside lists (68 versions) | Re-converted 15 Nov; synced for some repos (Messaging `c1243af`), 16 TIBCO versions still newer in the workspace | Menu titles (17 Nov), letter case (17 Nov), heading patches | Do not sync. Diff the workspace against the repo and patch only the list-content changes, or sync after Phase 91 |
| Doubled headings, 38 products (DOCOPS-336) | By patch since 19 Nov | — | Keep patching; never re-sync |
| WebFOCUS Client 9.3.x, FOCUS 9.3.x workspace re-merge (13 Nov) | Workspace newer than the repo | Letter case, titles, R002, Phase 89 rows | Do not sync. These were patched in the repo instead |
| Data Intelligence, iWay Service Manager re-merge (19 Nov) | Workspace newer; the repo was patched and merged by PR #3 on 20 Nov | The PR #3 patches | Do not sync |
| BW plug-in renames (Phase 80) | Committed on `content-fix`; waiting for `wip` | None: moves only, made before the later fixes | Push as committed |
| Phase 89 R006 (`&amp;` shown as `&`) | Census done: 291 pages in 71 versions (section 3); to build | — | `repair apply`: repo and workspace together, like R002 |
| CSH redirects and checks (Phase 61/62), sync keeps hand-added files (DOCOPS-327) | Not built | — | Plan each against Phase 91 |

## 3. Phase 89 step 2: pages showing an entity name as its character

`scratch/census_entity_text.py` over the 1,237 source files whose HTML spells an entity name as text: **1,312 places in 291 source pages, 71 published versions**, prose only (code left out). That is under the 500-page bar, so R006 goes ahead as planned. The largest:

| Versions | Pages each |
|---|---|
| BPM 4.2.0, 4.3.0 | 29, 20 |
| Statistica and Data Science Workbench 14.1.0, 14.3.0, 14.4.0 | 20 |
| Reporting Server 9.3.x | 2–8 |
| Patterns 6.2.0, 6.1.2 | 6, 5 |
| Flogo 2.26.8, 2.26.9 | 3 |

Pages converted after 12 Nov are already right; R006 counts each page exactly before changing it. CSV: `C:/tmp/r89/entity-census.csv`.
