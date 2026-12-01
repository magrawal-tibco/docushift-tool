# Handoff from session docushift-tool-26 (20–21 Nov 2026)

What this session changed, what is running, and what not to touch.

## 1. Running now (start no other batch beside it)

- `cache/overnight/ibi2-a.txt`, resumed 20 Nov 10:33 in one slot: `verify` of 22 WebFOCUS versions (Client 9.3.4–9.3.7, DSML Services 9.1–9.3.7, Installer 9.1–9.2.3). When `cache/overnight/ibi2-a.summary` says DONE, triage it.
- WebFOCUS `content-fix` is not on `wip` yet, so the picture letter-case and backslash findings will show again. Both are already fixed.
- DOCOPS-249 stays open until WebFOCUS is checked again after its `content-fix` reaches `wip` (user).

## 2. Pushed to `content-fix`

| Repo | Commit | What |
|---|---|---|
| `en-us-ibi-webfocus-userdocs` | `0163d34c` | 9.3.8 `301.yml` rows added: App Studio 323, Client 66, DSML Services 5 |
| `en-us-ibi-wf-reporting-server-userdocs` | `8e19979b` | Reporting Server 9.3.8: 66 release-notes rows |
| `en-us-ibi-container-editions-userdocs` | `65a8161` | R002 for Container Edition 9.3.7 and 9.3.8 (33 places the 18 Nov pass skipped). The repair also updated `output/` and `reframed/` for both versions |

## 3. Tool repo (docushift-tool)

- **`master`:** fast-forwarded locally to `content-fixes` (`f90ef87`), **not pushed**. The push was blocked by the permission check, so it is the user's call.
- **Branches:** the local `fix/*` branches are deleted. Their changes are all in `content-fixes`.
- **Not committed yet:**
  - `config/origin-urls.yaml` (Phase 89 rules for the four 9.3.8 versions);
  - `docs/planning.md` (Phase 89, Phase 90);
  - `docs/jira.md`;
  - `docs/closeout-plan.md` (Today section);
  - `reports/fix-order-audit-2026-11-21.md`;
  - five new scripts: `scratch/purge_verify_cache_before.py`, `phase89_origins.py`, `phase89_merge_301.py`, `census_entity_text.py`, `r002_exact_census.py`.

## 4. Do not re-sync these versions

Their workspace tree is newer than the repo, and the repo was patched after it. A `sync` would undo letter case, R002, menu titles, heading patches or the new 301 rows.

- WebFOCUS Client 9.3.0–9.3.8
- FOCUS 9.3.0–9.3.8
- Data Intelligence 1.0.0–2.1.0, iWay Service Manager 9.2.0 and 9.3.0 (patched and merged by PR #3)
- The 16 TIBCO versions re-converted for DOCOPS-370: Service Grid 3.4.3/3.4.4, BusinessWorks 5.16.1/6.12.0/6.13.0, MDM 9.3.2/11.0.0, Flogo 2.26.6/2.26.7/3.0.0, Control Plane 1.17.0/1.18.0, CICS 2.5.0, Amazon S3 6.6.0, Offer and Price Engine 6.0.0, Product and Service Catalog 5.1.0
- App Studio, Client, Reporting Server and DSML Services 9.3.8: the workspace `301.yml` lacks the new rows. A fresh reframe writes them now that the rules are declared; a plain sync would drop them.

- **Added by session main (21 Nov), fixed in the repo only:** TRA Runtime Agent 5.12.4 (second note and three note icons restored, `6c35556`); EMS 10.4.3, 10.4.4, 10.5.0, 10.5.1 (the "FTL Server Cluster Security" cross-reference written as an in-page link, `93c1334`); BusinessWorks SmartMapper Enterprise Server 6.0.0/6.0.1 (moved to its short folder; `config/publish-names.yaml` now names it, so a sync writes the new folder, but check before one). R005 (MadCap tags) was applied to repo and workspace together, so it is safe.

The full list, with the safe route for each older fix, is in `reports/fix-order-audit-2026-11-21.md`.

## 5. Audit result

Nothing done later undid an earlier fix. Checked: R001, R002 (exact count), R004, menu titles, heading patches, and DV's 264 restored links.

`repair census` shows R002 `needed` in about 305 versions. That is a counting artefact: for versions never recorded as fixed it counts raw matches, code samples included. `scratch/r002_exact_census.py` gives the true count, which is 0 now.

## 6. Waiting on the user

- **Phase 91** (was 90; renumbered 21 Nov, user): `sync` refuses to overwrite later repo fixes, and maps are merged rather than replaced.
- **Phase 89 R006** (was R005; renumbered 21 Nov, user), **redesigned:** entity names shown as their character, 291 pages in 71 versions. It works from the source census (`C:/tmp/r89/entity-census.csv`), because a Markdown-only rule would damage the `&lt;` that R002 writes.
- **After the `ibi2-a` triage:** clear the `cache/verify/` entries from before 20 Nov (about 103 GB) with `python scratch/purge_verify_cache_before.py 2026-11-20 --apply`. The user has approved this.

## 7. Jira (logged in `docs/jira.md`)

- **Closed:** DOCOPS-383, 125, 126, 127, 134, 136, 217, 245, 250, 256, 274, 285.
- **Notes added:** DOCOPS-150, 322, 360.
- **Scratch:** maps and CSVs are in `C:/tmp/r89/`.

## 8. Changes since this handoff (session main, 21 Nov)

- **`ibi2-a` ended early, not with 22 versions.** On the user's decision (20 Nov, evening: stop the check, merge WebFOCUS, re-check), the batch file was cut after Client 9.3.5. It finished 21 Nov 00:11 having checked Client 9.3.4 and 9.3.5 only. The 20 unchecked versions are in `cache/overnight/ibi2-a-rest.txt`; the full original list is `cache/overnight/ibi2-a.full-2026-11-20.txt`. Check them after WebFOCUS reaches `wip`.
- **Numbering:** this session's MadCap work is **Phase 90 / R005** (built, merged in 13 repos, DOCOPS-344). Session 26's items are renumbered **Phase 91** (sync protection) and **R006** (entity names), in `docs/planning.md`, `docs/jira.md` and `reports/fix-order-audit-2026-11-21.md`.
- **Container Editions:** `65a8161` (R002 for 9.3.7/9.3.8) is not on `wip`; CE was merged by PR #4 on 20 Nov 17:27, before it. One more PR is needed (2 builds).
- **WebFOCUS, Platform, BusinessConnect, Streaming, BW plug-ins** are held: Digital Platform's staging queue took 2 MB per change set (raised to 20 MB for FOCUS); the user asked them about the large merges (21 Nov).
- A 15-version TIBCO re-check (`fix7-recheck`) ran beside `ibi2-a` on 20 Nov 21:51–23:26, against section 1; it finished cleanly.
