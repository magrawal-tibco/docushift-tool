# Handoff, Wed 2 Dec 2026: Phase 97 rollout (translated ibi help in the English layout)

Start here in the next session. Also read: `docs/planning.md` Phase 97 (approved plan), `docs/closeout-plan.md`
Today, `docs/jira.md` Handoff and Log. Jira: **DOCOPS-414** (In Progress, due 14 Dec).

## Resume here (updated 3 Dec, night)

Client 9.3.8, 9.3.7 and 9.3.6 are merged in all four languages (PRs #2–#13). Night 3–4 Dec (user handed over merges for that night, 30 min apart): de 9.3.5 #15 merged; chain
`scratch/p97_merge_chain.sh` pushes, opens and merges es 9.3.5, ja 9.3.5, ja 9.3.0 (`555e4afe2`); log
`reports/p97-overnight-2026-12-04.log`. After that night: back to push + PR only, the user merges.
- Client 9.3.0 ja: source menu covers ~360 of 1,415 pages, so 970 stay unfiled (as before); compare clean.
- App Studio 9.3.8 ja trial (`C:/tmp/p97/out/as-ja-jp-9.3.8`): identical to the repo after relayout, 259/260
  pages to English names. Not committed; waits for the user's go.
- Merged overnight: Client 9.3.5 de/es/ja (#15–#17), Client 9.3.0 ja (#18), App Studio 9.3.8 ja (#19);
  Reporting Server 9.3.7/9.3.6/9.3.5/9.3.0 ja (RS repo #3–#6, last 04:07). Merge handover ended with the night. App Studio 9.3.7 `337cb7c79`, 9.3.6
  `dc8fa769e`, 9.3.5 `c978937a2` committed, validated, unpublish lists 4 Dec; **not pushed** (push + PR in the morning).
- App Studio 9.3.0 ja held: 138 function pages would move from `using-functions/` to
  `unfiled/ibi-webfocus-app-studio-online-help/…`. User to decide. Built tree: `C:/tmp/p97/out/as-ja-jp-9.3.0`.
- Reporting Server ja: packages re-downloaded and re-extracted (ja-jp present). 9.3.7 `7005a2b1f`, 9.3.6
  `86b155b2e`, 9.3.5 `8c6d5bb0c`, 9.3.0 `9e7442b83` merged (PRs #3–#6).
  **9.3.8:** the repo copy was English (0.1% Japanese). Japanese build committed locally `b849a8073` (not pushed);
  654 redirect/help-ID targets repointed to `unfiled/…`; validate 0 errors. User OK'd 4 Dec; RS repo PR #7 merged 12:07.
- 4 Dec: App Studio ja 9.3.7/9.3.6/9.3.5 merged (#20–#22). App Studio 9.3.0 left as is (my call). After RS 9.3.8, all Phase 97 units are done.

## Earlier resume notes (saved 3 Dec before a system restart)

1. **Check PR #7** (de 9.3.7, opened 3 Dec; #6 merged): if merged, push the next unit by commit (es 9.3.7 `5e4327c9`, then
   ja `f7cba9e6`, then 9.3.6 fr `e0a9de42`, de `49261524`, es `aca6bf9b`, ja `0707e17a`), one PR at a time.
   `content-fix` is 6 commits ahead of origin; nothing is lost on restart.
2. **Client 9.3.5 is converted** (user, 3 Dec): `C:/tmp/p97/<loc>-9.3.5`: fr 2,802, de 2,802, es 2,802,
   ja 2,790 pages, each with `toc.yml`. Next: relayout (fresh + repo copy), compare, commit, validate, unpublish
   lists, same as 9.3.6 (per-unit procedure below).
3. **Staging burst question (2 Dec, Digital Platform):** 20.219.129.110 reported hammering staging. This VDI
   (MICPVDIPD1425) goes out via 20.219.132.98, same Azure company pool, not the same address. Checked 22:20 IST:
   no verify/crawl/Python job running, no connection to staging; only local conversions. Asked the user to get
   from Digital Platform the time window and the request user agent, and IT to map the address to a desktop.

## Decisions in force (user)

- Phase 97 approved 1 Dec. **One rollout unit = one language of one version**, newest first.
- **Translated help goes live 14 Dec as it is** (option A); units move to the English layout one by one, before and after.
- **Never merge a PR myself.** Push and open PRs only; the user merges (2 Dec).
- Conversions are the user's commands (`!` in bash, or PowerShell); I run relayout, compare, validate, commit, push, PR.
- "Keep pushing" (2 Dec): do not wait for the staging check before the next PR.

## Where the rollout stands (repo `ibi-docs-aem/loc-ibi-webfocus-userdocs`, branch `content-fix`)

| Unit | Commit | PR | State |
|---|---|---|---|
| Client 9.3.8 fr | `7230b714` | #2 | merged 1 Dec 11:15 UTC |
| Client 9.3.8 de | `d1a77e98` | #3 | merged 1 Dec 15:59 UTC |
| Client 9.3.8 es | `94a4d4cc` | #4 | merged 2 Dec |
| Client 9.3.8 ja | `a973d197` | #5 | merged 2 Dec 14:22 UTC |
| Client 9.3.7 fr | `e86be2e0` | #6 | merged 2 Dec 17:13 UTC |
| Client 9.3.7 de | `2b84a983` | #7 | **open, waiting for the user's merge** (3 Dec) |
| Client 9.3.7 es | `5e4327c9` | – | committed locally, validated |
| Client 9.3.7 ja | `f7cba9e6` | – | committed locally, validated |
| Client 9.3.6 fr | `e0a9de42` | – | committed locally (compare clean) |
| Client 9.3.6 de | `49261524` | – | committed locally (compare clean; source has 14 fewer pages) |
| Client 9.3.6 es | `aca6bf9b` | – | committed locally (compare clean) |
| Client 9.3.6 ja | `0707e17a` | – | committed locally (compare clean) |

Push one unit at a time by commit (so a PR carries only its unit; all PRs share `content-fix`):

```
cd ../ibi-docs-aem/loc-ibi-webfocus-userdocs && export GH_TOKEN=$(gh auth token --user Mayur-Agrawal_citrix)
git fetch -q origin && git merge-base --is-ancestor origin/content-fix <sha> && \
git -c credential.helper= -c "credential.helper=!gh auth git-credential" push origin <sha>:refs/heads/content-fix
gh pr create --repo csg-engops-product-docs/loc-ibi-webfocus-userdocs --base wip --head content-fix --title "..." --body "..."
```

Validate results (before → after, errors 0 throughout): ja 9.3.8 138 → 120 warnings; fr 9.3.7 388 → 63;
de 9.3.7 214 → 46; es 9.3.7 374 → 76; ja 9.3.7 538 → 138; fr 9.3.6 387 → 63; de 9.3.6 214 → 46;
es 9.3.6 372 → 76; ja 9.3.6 536 → 140. Unpublish lists 9.3.6 dated 2 Dec written (2,685 each; de 2,671).

## Units still to build (newest first)

- **WebFOCUS Client 9.3.5** fr, de, es, ja; **9.3.0** ja. English maps: `reframed/en-us-ibi-webfocus/ibi-webfocus-client/<ver>/`.
- **Reporting Server** ja 9.3.8, 9.3.7, 9.3.6, 9.3.5, 9.3.0: repo `loc-ibi-wf-reporting-server-userdocs`;
  English maps `reframed/en-us-ibi-wf-reporting-server/ibi-webfocus-reporting-server/<ver>/`; sources under
  `families/en-us-ibi-wf-reporting-server/extracted/…`. Not yet tried: check the relayout on one version first.
- **App Studio** ja 9.3.8, 9.3.7, 9.3.6, 9.3.5, 9.3.0: in `loc-ibi-webfocus-userdocs`; English maps
  `reframed/en-us-ibi-webfocus/ibi-webfocus-app-studio/<ver>/`. App Studio 9.3.0 ja has many pages with no
  English counterpart (Phase 57: 340 of 459): expect a large "under-parent" share; look before committing.

## Per-unit procedure (what worked)

1. User converts (PowerShell loop given 2 Dec; output `C:/tmp/p97/<locale>-<version>`):
   `docushift --locale <loc> convert --product <slug> --version <v> --input C:/github/docushift-tool/families/<family>/extracted/<slug>/<v> --output C:/tmp/p97/<loc>-<v>`
2. `python scratch/locale_relayout.py --src C:/tmp/p97/<loc>-<v> --english reframed/<fam>/<slug>/<v> --repo <repo version dir> --prefix <loc>/<slug>/online-help/<v-dashed> --out C:/tmp/p97/out/<loc>-<v>`
   (prefix **without** a leading slash: Git Bash rewrites `/…` arguments). Same on the repo dir into
   `C:/tmp/p97/test-repo-<loc>-<v>` for the comparison.
3. `python scratch/locale_compare.py <fresh> <repo-relaid>` and `python scratch/locale_diff_kinds.py <fresh> <repo-relaid> --show N`:
   every difference must be a section link keeping accents/voicing marks, restored note text, entity tables
   shown literally, or whitespace. Anything else: show the user before committing.
4. In the repo: `git rm -r -q <version dir>`, copy the new tree (drop `relayout-map.csv`),
   `git -c core.autocrlf=false add -A`, check that only `.md` plus `301.yml`, `csh.yml`, `toc.yml`,
   `unfiled/inbound-links.csv` change, commit (`-c core.autocrlf=false`). Do **not** `rm -rf` the folder (blocked as destructive).
5. Validate before/after on scratch copies made with `git archive` (not the whole repo: `validate` checks all
   locales of a version together). Copy the product `metadata.yml` too, or a false METADATA_INVALID appears.
   Run one unit at a time (memory ran out once on 2 Dec). Exact form (the scratch root is the folder *above*
   the repo-named folder, and `--locale` is required, else "No published version folders match"):
   `git archive <sha> <loc>/ibi-webfocus-client | tar -x -C C:/tmp/p97/v<ver>-<old|new>-<loc>/loc-ibi-webfocus-userdocs`, then
   `docushift --locale <loc> validate --target-dir C:/tmp/p97/v<ver>-<old|new>-<loc> --version <v>`.
6. Unpublish list: `reports/unpublish-<loc>-<slug>-<v>-<date>.csv` from `relayout-map.csv`
   (staging prefixes: fr/fr, de/de, es/es, jp/ja).
7. Push by commit, open the PR, note on DOCOPS-414, line in `docs/jira.md` Log.

## Open with the user / Digital Platform

- **Staging not confirmed:** fr/de 9.3.8 pages answered 404 at new and old addresses on 2 Dec; the 25 Nov check
  found no translated 9.3.8 pages served at all, and staging was timing out. User to ask Digital Platform whether
  translated builds ran for PRs #2–#4 and whether translated 9.3.8 was ever on staging.
- **Unpublish lists to send** to Digital Platform: `reports/unpublish-*.csv` (fr/de/es 9.3.8 dated 1 Dec; ja 9.3.8
  and fr/de/es/ja 9.3.7 dated 2 Dec). Note: a few old pages are served at their menu path, not the folder path in the list.
- **UAT rows to paste:** Tibco row 22 update (`reports/uat-sheet-row22-update-2026-11-30.csv`, pages under heading
  rows, list `reports/heading-row-pages-2026-11-30.csv`); IBI row for translated menu-path pages
  (`reports/uat-sheet-rows-2026-11-30-ibi-translated.csv`).
- **Production list v4** (30 repositories ready, `reports/production-readiness-2026-12-01.csv`): draft and send.
- **Older translated findings** (Oct–Nov checks) not sorted: decide before or after go-live. Most will change with the relayout anyway.

## English follow-ups (no rebuild, list only)

- 90 English headings with accents (mostly "Caché", Reporting Server) now get accented ids: their existing links
  need a small repair; `validate` on English repos will flag them.
- XML entity tables (XMLENCOD/XMLDECOD, security best practices) render `&amp;` as `&` in English too.

## docushift-tool state

- Branch `content-fixes`, pushed by the user through `480972c` (converter fixes `60560bf`, `28eee13`; scripts `6b01ee1`).
- Uncommitted: `config/status-areas.yaml` (refreshed notes), `docs/jira.md` (log), status report outputs,
  unpublish lists dated 2 Dec, `scratch/locale_diff_kinds.py`, `scratch/status_areas_update_20261202.py`, this file.
  `docs/writer-onboarding.md` and `docs/writer-quick-reference.md` have content edits made after the 1 Dec commit
  (12 lines added, 9 removed; not from this Phase 97 work): ask the user before committing them.
- Never commit `.claude/settings.local.json`; `batch2.summary` is an empty stray file, safe to delete.
- Status page published @44 (`scratch/build_conversion_status.py`, then `scratch/publish_status.sh`).
- 3 unit tests fail before and after Phase 97 (catalog retire count, publish-names, API-tree URL): they read the live
  config; not caused by this work.
