# Writer Onboarding — Plan

> **Status:** draft for approval, 2026-11-25. Jira: DOCOPS-398.
> **Target:** rehearsal (§7) right after go-live; sessions in early December once it exits,
> or one to two weeks later if go-live moves.

## 0. Where it stands — read first in a new session (2026-12-03)

**Files:** this plan; the writer guide [`writer-quick-reference.md`](writer-quick-reference.md)
(draft, no screenshots yet); Jira DOCOPS-398 (log line in [`jira.md`](jira.md)).

**Training repo** `tibco/techdocs-workflow-training` (private), clone at `C:/tmp/training-sandbox`
(`core.autocrlf false`; use the `magrawal-tibco` gh account). `main` and `wip` carry the same
setup, all merged by PR (#2–#9; Mayur merges, Claude only opens PRs):

- Content: Redis and Pub/Sub plug-in docs copied exactly from bw-plugin `main`; the Flare
  original is under tag `flare-original`.
- Setup: `.github/CODEOWNERS` (`*` → Mayur only), `.github/workflows/no-wip-into-main.yml`
  (check `not-from-wip`), shared AI rules `.github/copilot-instructions.md` (imported by
  `CLAUDE.md`), three prompts in `.github/prompts/` mirrored as Claude commands in
  `.claude/commands/`, MCP servers in `.mcp.json` and `.vscode/mcp.json`, VS Code guard in
  `.vscode/settings.json` and `extensions.json`.
- Rulesets as in §5 (set by the user in the GitHub UI).

**Decisions so far:** Markdown-only sandbox; rulesets per branch, not the org property;
approvals on `main` only; Mayur is the only code owner (a team emailed all 11 members);
writers already have Copilot and Claude Code, only the MCP sign-in is new; all Git steps in
VS Code, GitHub Desktop only as a fallback; release teams add the new version to
`version.yml` with the planned month.

**Rehearsal:** Ankit Wagh (`awagh-tibco`) ran a first change, PRs #6 (`wip`) and #7
(`main`), on 2026-12-01, before the VS Code settings and the single code owner were merged.
His task log (`Docs Workflow Rehearsal Task Log.xlsx`, received 2026-12-03): 13 of 16 steps
done, 0 issues logged, about 45 min. He used GitHub Desktop because he followed the older
handbook; he will repeat the Git steps in VS Code. Open from the log: step 3.2 tested a
direct commit to `wip`, not the planned `wip` → `main` PR check, so it is untested; step 2.6
says "merged" for the PR into `main`, to confirm on GitHub that Mayur approved it; steps 4.3
(`/check-page`), 4.4 (AI rename test) and 5.1 (send back) not started; tasks 6, 9, 10, 12
and 13 not covered.

**Open decisions (resume here, 2026-12-03):**

- **Protection and shared files across ~30 docs repos.** The org ruleset is ruled out: the
  org holds other teams' repos. Options:
  - Rulesets set by script through the repository rulesets API, one run for all docs repos
    (Mayur is admin of each).
  - A template repo with the shared files (`CLAUDE.md`, Copilot instructions, MCP files,
    Claude commands, `.vscode/`, CODEOWNERS, the `not-from-wip` workflow) plus a sync script
    that opens one PR per existing repo.
  - The `not-from-wip` check as a reusable workflow in one shared repo, with a short caller
    file in each docs repo.
  - A GitHub App was considered and deferred: it needs an org owner to create and install
    it, and a sync or rulesets run does not need one. Revisit if the org wants a bot
    identity or event-driven checks.
  - Still to confirm: whether the scripts run from Mayur's token or from a workflow in one
    admin repo (token scope: admin on each repo).
- **Plan approval:** not yet given. §5 and §6 need the options above written in before
  approval; Jira DOCOPS-398 stays in Backlog until then.

**Next:**

1. Collect Ankit's friction notes and timings (log received; rerun in VS Code pending);
   fix the guide from them.
2. Ankit re-checks with the new settings: the protected-branch prompt on `main`, the
   extension offer, and whether the extension opens the second PR (into `main`) from the
   same branch.
3. Run the rest of §7 (new release, urgent fix, `version.yml` conflict with two people,
   AI commands, staging build time on bw-plugin, rename recipe).
4. Take screenshots SHOT-01…13 (`docs/writer-quick-reference/SHOT-nn.png`) and add them.
5. Open points in §9 and at the end of the guide (outdated "do not edit by hand" headers in
   every repo, final home for the guide).
6. Then roll the setup out to the real docs repos, bw-plugin first, and schedule sessions (§8).

## 1. Who and what

- **Audience:** TIBCO and ibi technical writers who author in MadCap Flare and already use
  GitHub Desktop. Git basics are not taught; the change is Flare → Markdown, the new
  branch and publishing flow, and doing the Git steps in VS Code (Source Control view and
  the GitHub Pull Requests extension) next to the writing and the AI tools. GitHub Desktop
  stays a fallback, not part of the training.
- **Spotfire writers** (Statistica, Data Virtualization) work in their own GitHub orgs and
  publish to the Spotfire sites with no staging. They get a separate, shorter track (§8).
- **Who answers questions after go-live:** content questions → Mayur; site design and
  publishing pipeline → Digital Platform. This goes on the first page of the handbook.

**What a writer can do at the end:**

1. Find their product, version and page in the repo, and the page's live address.
2. Edit text, images, tables and links in Markdown.
3. Preview on staging, publish to live, and know who approves.
4. Avoid the things that break pages (§4).
5. Work their share of the migration review list (shortened names, reference-list pages,
   draft comments).
6. Start a new release from the previous version.

## 2. How the repos work (the main change from Flare)

- **Each version is a folder, not a branch.** `…/online-help/6-10-0/` sits next to `6-11-0/`.
  One repo holds a whole family, for example every BW plug-in.
- **`main` is the live site; `wip` is the staging site.** Anything merged to either is
  visible there at the next build. There is no way to hide a version until release.
- **A fix that applies to several versions is made in each version's folder.** Git does not
  carry it across, because the folders are separate copies.
- **Flare snippets, variables and conditions are gone.** Conversion wrote them out as plain
  text in each page.

## 3. Branch model

**Rule: every branch starts from `main`. `wip` is a showcase, never a source.**

```
main ──────●───────────────────●──────── live
            \                 ↗ PR on release day
             release/bw-sftp-6-11-0
            /                 ↘ PR whenever engineering should see it
wip  ──────●───────●───────────●──────── staging
```

| Branch | Purpose | Lives for |
|---|---|---|
| `main` | Live site | Always; changed only by PRs from task or release branches |
| `wip` | Staging, including previews for engineering | Always; never merged into anything |
| `DOCOPS-123-short-name` (task) | A fix or update to a released version | Days; deleted after merging |
| `release/<product>-<version>` | An unreleased version | Until release day |

**Every piece of work goes live on its own.** Product A can sit on staging for engineering
review while product B goes live; B's branch is merged to `main`, A's is not. Nothing ever
promotes `wip` to `main` as a whole.

**Flows:**

- **Routine fix:** branch from `main` → edit → PR into `wip`, check staging → PR into `main`.
- **New release:** branch `release/…` from `main` → copy the previous version folder → add
  the version to `version.yml` with the planned release month (the staging drop-down reads
  it too) → edit; PR into `wip` whenever engineering should review; merge `main` into it
  weekly; on release day correct the date if it moved and PR into `main`.
- **Urgent fix:** branch from `main` → PR into `main` → then PR the same branch into `wip`.

**Writer rules:** start every branch from `main`; never merge `wip` into your branch (it
would carry other writers' unreleased work); two PRs per piece of work.

**Shared files:** `version.yml` (the version drop-down), the product's `metadata.yml` and
`index.md`, and a version's `toc.yml` when two writers add pages to it. Different products
never share them. Two versions of one product can conflict in `version.yml`; that is one
line, resolved by the release owner in the PR.

**Keeping `wip` tidy:** merge `main` into `wip` after each release. Dropped previews stay on
`wip` until removed, so `wip` is periodically reset to `main` plus open previews (owner and
frequency: open point).

**Fallback** if the two-PR flow proves too much for a team: on release day, copy only the
released version folder from `wip` to `main`. Needs the git command line, so it falls to
Mayur, not the writers.

## 4. Things writers must not break

- The page header block (frontmatter) at the top of each page.
- Help IDs (`csh.yml` and the IDs in page headers): the product's Help buttons point to them.
- File names: they are part of the page's web address. Renaming one needs a redirect.
- Heading levels: never skip one (`##` straight to `####`); AEM serves such a page empty.
- `toc.yml` indentation: it defines the menu.

## 5. Protection on the repos

Mayur is admin of every docs repo, so the setup below is his; Digital Platform is asked only
where their build could be affected.

- **Rulesets, one per branch** (decided 2026-11-27; writers work alone on their repos):
  - `wip`: PR required, **no approval** (writers merge their own previews), no direct pushes,
    force pushes or deletion; Copilot review.
  - `main`: PR required, **one code-owner approval**, stale approvals dismissed on new
    commits, `not-from-wip` check, no force pushes or deletion. Bypass: repository admins,
    for pull requests only (so Mayur can merge his own setup PRs; admins can edit rulesets
    anyway).
  - Not the org's `enforce_branch_protection_rules` property: it covers `main` only and
    requires two approvals. The user switched it off on every docs repo; **new repos start
    with it on**, so switch it off when a docs repo is created.
  - Both: merge method **merge only** (same commits on `wip` and `main`); extra approval for
    unattributed Copilot PRs kept on. Copilot reviews when a PR opens, not on each push or
    on drafts (pilot; switch on if writers miss it).
  - Set up and verified on the training repo 2026-11-27.
  - Check first that Digital Platform's build account never pushes to `main` or `wip`.
- **CODEOWNERS: Mayur reviews everything** (decided 2026-12-01, for simplicity):

  ```
  *                               @magrawal-tibco
  ```

  Every PR into `main` waits for Mayur's approval; his own PRs go through the admin bypass.
  A team as code owner was tried first: GitHub requested the whole team, so all 11
  techcomm-pune members got the email on every PR (training repo, 2026-12-01).
  If review load grows, move to one small team per product family; then set each team's
  code review settings (team page › Settings › Code review) to auto assignment for 1
  reviewer and "Only notify requested team members".
- **Check against `wip` → `main`:** a small workflow in each repo that fails any PR into
  `main` whose source is `wip`.
- **`main` as the default branch,** so new pull requests default to it. Ask Digital
  Platform first whether their build setup assumes `wip` is the default.
- **VS Code guard in the repo:** `.vscode/settings.json` marks `main` and `wip` as
  protected, so committing on either asks to create a new branch first;
  `.vscode/extensions.json` offers the GitHub Pull Requests extension when the repo is
  opened. On the training repo 2026-11-28 (PRs 4 and 5).
- **PR content check** (proposed): heading levels, page header present, links and images
  resolve. Catches people's and AI's mistakes alike. Built from DocuShift's own checks; a
  few days' work, its own Jira task.
- **Copilot review, automatic, on PRs into `wip` only** (pilot, §6). Set in the ruleset.
  Not on `main`: the `main` PR carries the same changes, already reviewed.

## 6. Working with AI

**GitHub Copilot and Claude Code are both company-approved and run through the company's
Google Cloud.** The GitHub and Atlassian MCP servers can be connected to them, as in
DocuShift. Writers choose their tool; both get the same rules.

**Where it helps most:**

- Applying one fix to every version folder that needs it (the biggest gap after Flare, §2).
- Starting a release: copy the previous version folder, update version numbers and `toc.yml`.
- Markdown chores: tables, lists, links, images, menu entries.
- With the Atlassian MCP: release notes drafted from the release's Jira issues; reading the
  style guide on Confluence. With the GitHub MCP: PR descriptions, PR status, review comments.
- Checking a page before a PR; explaining a merge conflict.

**Writer rules:**

1. Read every change in VS Code's Source Control view before committing; AI output is a colleague's draft.
2. Keep PRs small: one fix or one version, unless a change is deliberately applied across
   versions.
3. The AI never merges or pushes to `main` or `wip` (the rulesets enforce it), and asks
   before changing anything in Jira or Confluence.
4. AI-drafted product facts are checked against engineering or the release's Jira issues.

**Set up once per repo:**

- **One rules file both tools read:** `CLAUDE.md` holds the rules (repo layout, branch rules,
  §4, style guide); `.github/copilot-instructions.md` points to it.
- **MCP servers preconfigured in the repo:** `.mcp.json` for Claude Code and
  `.vscode/mcp.json` for Copilot. Each writer signs in once with their own account.
- **Ready-made Claude Code commands:** start a new release, apply a fix to all versions,
  check a page before a PR. The handbook gives Copilot users the same as written prompts.

**Copilot review on PRs into `wip`** (pilot on bw-plugin for two to three weeks, alongside
the buddy reviews; then keep, tune or extend to all repos):

- A second reader, not a gate: it comments and never approves; a human approval is still
  required. A clean Copilot review is not sign-off.
- It reads `.github/copilot-instructions.md`, which gets a review section: check §4 and the
  style guide, flag version numbers that do not match the folder, no comments on tone.
- The PR content check (§5) stays the guard for §4; Copilot covers what a script cannot —
  wording, consistency, missing steps, mismatches.
- Large PRs (a release, a fix across many versions) get shallow reviews; watch for noise in
  the pilot. Reviews count against the org's Copilot allowance: check how the plan bills them.

**Set up once per writer:** writers already have Claude Code and Copilot set up (user,
2026-11-27); what is new is the GitHub and Atlassian MCP sign-in, covered in the quick
reference (Task 1).

## 7. Rehearsal before training

**We run every step ourselves before any writer sees it** — setup, every handbook recipe,
every flow — and fix what breaks, so the training teaches what works rather than what
should work.

- **Who:** Mayur, Claude Code, and Ankit Wagh (`awagh-tibco`; write access through the
  techcomm-pune team, so the rehearsal shows what writers see; no test account needed).
- **Where:** the sandbox repo first, then bw-plugin with real but harmless changes.
  Sandbox: `tibco/techdocs-workflow-training` (private), set up 2026-11-27: `main` and `wip`
  hold an exact copy of two bw-plugin products from bw-plugin `main` (Redis 6.0.0/6.1.0,
  Google Cloud Pub/Sub 6.0.1/6.0.2); the old Flare project is kept under tag
  `flare-original`. Not built to staging. Rulesets, CODEOWNERS and the `wip` check set up
  2026-11-27. 27 of its 42 collaborators are admins, who bypass rulesets; trainees need
  write access only. Staging steps are rehearsed on bw-plugin.
- **As a writer, not an admin:** Ankit's account has a writer's permissions; the admin
  account bypasses rulesets and would hide what writers will hit.
- **On a clean setup:** a machine or profile without our tools installed, to find every
  missing install, sign-in and permission.

**What to rehearse:**

| Area | Steps |
|---|---|
| Setup | Clone in VS Code; GitHub Pull Requests extension; GitHub and Atlassian MCP sign-in in both tools; team membership and repo access |
| Git in VS Code | Branch from an up-to-date `main`; commit on `main` stopped by the protected-branch prompt; second PR (into `main`) from the same branch in the extension, or on GitHub if it cannot; weekly update from `origin/main` |
| Flows (§3) | Routine fix; preview on `wip` for engineering; new release with weekly update from `main`; release day; urgent fix |
| Protection (§5) | Direct push refused; PR from `wip` into `main` fails the check; a writer's PR into `main` asks Mayur for review and cannot merge without his approval |
| Things that go wrong | `version.yml` conflict between two versions; branch started from `wip` by mistake; `wip` merged into a branch; a skipped heading level or broken link caught by the PR check |
| AI (§6) | Each ready-made command in both tools; fix across versions; release notes from Jira; AI asked to change a file name or page header (does the rules file stop it?); Copilot review on a small and on a large PR |
| Staging | How long a build takes after a merge into `wip`, and what a writer sees while it runs |

**Output:** a friction log (step, what happened, fix: handbook, setting or tool), the
handbook corrected from it, and timings for each session. **Exit:** every recipe run end to
end, as a writer, with no step needing Mayur's help. Sessions are scheduled only after the
exit, so the training dates follow the rehearsal.

## 8. Training

| # | Session | Length | Content |
|---|---|---|---|
| 0 | Before | — | Rehearsal exit (§7); GitHub access and team membership, VS Code with Markdown preview, MCP signed in (§6), sandbox repo, handbook sent |
| 1 | Flare to Markdown | 90 min | What changed and why; Flare features → Markdown (topics, snippets, variables, conditions, cross-references, CSH); repo tour; first edit and PR in the sandbox |
| 2 | Branches and publishing | 90 min | §3 built on one rule and three flows, all done in VS Code; staging check; shared files; §4 |
| 3 | Working with AI | 60 min | §6: one task in each tool (fix across versions, release notes from Jira), the rules file, reviewing an AI change in VS Code, what the PR check catches. Writers who already use the tools help demo |
| 4 | Starting a new release (optional) | 45 min | Copy a version folder (with AI), release branch, weekly update from `main`, release day |
| — | Buddy period | Weeks 1–3 | First 2–3 real PRs reviewed by Mayur; office hours twice a week |
| — | Sign-off | — | Each writer has published one real change unaided |

**Spotfire track:** sessions 1–3 shortened; no staging step; their own org's branch rule
(they deliver on `main` today).

**Material:** a quick reference ([`writer-quick-reference.md`](writer-quick-reference.md), draft; screenshots taken in the rehearsal), then a writer's handbook — one-page quick start, AI setup page, a recipe per task
(edit, add a page, add an image, rename a page, new release, fix across versions, urgent
fix), the §4 list, who to ask. Sessions are recorded. Short videos per task come later, once
the handbook settles.

## 9. Open points

| Point | Who |
|---|---|
| Does making `main` the default branch, or resetting `wip`, affect the builds? | Digital Platform |
| Rulesets, teams, CODEOWNERS, `wip` → `main` check; sandbox repo reshaped (§7) | Mayur (admin) |
| Family teams as code owners, only if review load outgrows Mayur (§5) | Mayur |
| PR content check in scope for December? (recommended: heading levels and links at least) | Mayur |
| How often `wip` is reset to `main` plus open previews | Mayur |
| What replaces Flare snippets and variables for content reused across pages | Mayur |
| Copilot review: how reviews are billed on the org's plan | Mayur |
| Rehearsal writer: Ankit Wagh (set 2026-11-27); a second one if needed | Mayur |
| Writers' draft comments in published pages (closeout plan parking lot) | Writers |
