# Writer Quick Reference

> **Status:** draft, 2026-11-28 (DOCOPS-398); Git steps moved from GitHub Desktop to VS Code. Steps are checked and screenshots added during
> the rehearsal (`docs/writer-onboarding.md` §7). **[SHOT-nn]** marks a screenshot still to
> take. Examples use the training repo `tibco/techdocs-workflow-training`.

## The three rules

1. **Every branch starts from `main`.** Never from `wip`.
2. **Never merge `wip` into your branch.** It carries other writers' unreleased work.
3. **Two pull requests per piece of work:** one into `wip` (staging), one into `main` (live).

## Where things are

```
en-us/<product>/
  online-help/
    version.yml          ← version drop-down (one line per version)
    6-1-0/               ← one folder per version
      toc.yml            ← the menu for this version
      whats-new.md       ← a page
      user-guide/
        getting-started.md
      installation/images/plugin-manager-screenshot.png
  user-guides/6-1-0/     ← PDFs
  release-information/6-1-0/
```

| Branch | Is the… | Address |
|---|---|---|
| `main` | live site | `https://docs.tibco.com/us/en/<product>/online-help/<version>/<page>.html` |
| `wip` | staging site | `https://stg-docs.tibco.com/us/en/<product>/online-help/<version>/<page>.html` |

The training repo is not built to staging; use bw-plugin for the staging steps.

---

## Task 1: Get the repo (once)

Everything happens in VS Code: writing, preview, Git and the AI tools.

1. VS Code → Command Palette (**Ctrl+Shift+P**) › **Git: Clone** › **Clone from GitHub** →
   pick the repo → choose a folder → **Open**. **[SHOT-01]**
2. VS Code offers the recommended **GitHub Pull Requests** extension → **Install**. Sign in
   to GitHub if it asks (the same account as Copilot). **[SHOT-13]**
3. Open a `.md` file and press **Ctrl+Shift+V** to see the preview. **[SHOT-02]**
4. Connect the AI tools to GitHub and Jira (the repo already lists the connections):
   - **Copilot:** VS Code › Command Palette (**Ctrl+Shift+P**) › **MCP: List Servers** →
     start **github** and **atlassian** → sign in when the browser opens. **[SHOT-11]**
   - **Claude Code:** run `claude` in the repo folder → approve the project's MCP servers
     when asked → type `/mcp` → **atlassian** → sign in. **[SHOT-12]**
   - Test: ask either tool "Show me Jira issue DOCOPS-398".

## Task 2: Start any piece of work

The branch name is at the bottom left of VS Code; click it to switch or create branches.

1. Click the branch name → pick **`main`**. Then Source Control (**Ctrl+Shift+G**) › **⋯** ›
   **Pull** (get the latest).
2. Click the branch name → **Create new branch…** → name: `DOCOPS-123-short-name`, or
   `release/<product>-<version>` for a new release → Enter. It starts from `main`, where you
   are. **[SHOT-03]**
3. Source Control › **Publish Branch**.

## Task 3: Edit a page

1. Find the page: the menu title is in `toc.yml`, and its `url:` is the file.
   A `url` with `#` is a section inside a page, not a page of its own.
2. Edit and check the preview (Ctrl+Shift+V).
3. Source Control (**Ctrl+Shift+G**): click each changed file and read every changed line →
   write a summary in the message box (the ✨ button drafts one; read it) → **Commit** →
   **Sync Changes**. **[SHOT-04]**

If VS Code says the branch is protected, you are on `main` or `wip`: choose
**Create new branch**, so your work goes on a branch of its own.

**Markdown at a glance**

| You want | Type |
|---|---|
| Heading (one level down each time, never skip) | `## Section`, `### Subsection` |
| Bold / italic | `**Save**` / `*workspace*` |
| List / numbered steps | `- item` / `1. step` |
| Link to a page | `[Getting Started](user-guide/getting-started.md)` |
| Link to a section | `[Creating a Project](user-guide/getting-started.md#creating-a-project)` |
| Link within the page | `[Deploying](#deploying-applications)` |
| Image | `![Plug-in Manager](images/plugin-manager-screenshot.png)` |
| Code | `` `bwadmin` `` inline; three backticks above and below for a block |

Some tables are in HTML (`<table>`, `<tr>`, `<td>`). Edit the text between the tags; leave the tags.

## Task 4: Add an image

1. Put the file in the `images/` folder next to the page (create it if needed).
   Lower-case name, hyphens, no spaces: `redis-connection-dialog.png`.
2. Add `![What the picture shows](images/redis-connection-dialog.png)` to the page.
   The text in `[ ]` is the alt text: describe the picture, no `/` or `:`.

## Task 5: Add a page

1. Create the file in the version folder: lower-case, hyphens, `.md`.
2. Start it with the page header, then one `#` title:
   ```
   ---
   title: Monitoring Redis Connections
   ---

   # Monitoring Redis Connections
   ```
3. Add it to the version's `toc.yml` at the right place, same indentation as its neighbours:
   ```
   - title: Monitoring Redis Connections
     url: user-guide/monitoring-redis-connections.md
   ```
   Child pages go under `subfolderlist:`, indented two more spaces. **[SHOT-05]**

## Task 6: Rename or move a page

The file name is part of the web address, so the old address needs a redirect.
**Ask Mayur before you do this** (recipe to be confirmed in the rehearsal).

## Task 7: Preview on staging

1. GitHub Pull Requests view (GitHub icon on the left) → **Create Pull Request** → change
   the target branch to **`wip`**. **[SHOT-06]**
2. Fill in the title (Jira key first) → **Create** → read Copilot's comments in the pull
   request → **Merge Pull Request** yourself (no approval needed for staging).
3. After it is merged, wait for the build (time to be measured in the rehearsal), then open
   the page on `stg-docs.tibco.com`. **[SHOT-07]**

## Task 8: Publish live

1. GitHub Pull Requests view → **Create Pull Request** from the same branch → target branch
   **`main`**. (If VS Code only shows the `wip` pull request, open the branch on GitHub →
   **Compare & pull request** → base `main`.) **[SHOT-08]**
2. Mayur is asked to review automatically; wait for his approval. A new commit after the
   approval cancels it.
3. **Merge Pull Request.** Merged = live at the next build. Then delete the branch when
   VS Code offers it.

## Task 9: Urgent fix

Branch from `main` → fix → PR into **`main`** first → then a PR from the same branch into `wip`.

## Task 10: Same fix in several versions

Each version is its own folder; git does not copy a fix across. Make the change in every
version folder that needs it, in one branch and one PR. Search across folders in VS Code with
**Ctrl+Shift+F**, or ask the AI (Task 13).

## Task 11: Start a new release

1. Branch `release/<product>-<version>` from `main` (Task 2).
2. Copy the latest version folder, for example `online-help/6-1-0/` → `online-help/6-2-0/`.
3. In the new folder's `metadata.yml`, change `csg-version: "6.2.0"`.
4. Update the pages (What's New, version numbers).
5. Do the same for `user-guides/`, `release-information/`, `reference-documents/` if the
   release has PDFs.
6. Add the version to the top of `version.yml` with the planned release month, so it shows
   in the staging drop-down:
   ```
   versions:
   - title: "6.2.0 (Jan 2027)"
     path: "/6-2-0"
   - title: "6.1.0 (Feb 2024)"
     path: "/6-1-0"
   ```
7. When engineering should review: PR into `wip`.
8. Weekly: Command Palette › **Git: Merge Branch…** → **`origin/main`** (never `wip` or
   `origin/wip`) → **Sync Changes**. **[SHOT-09]**
9. Release day: correct the date in `version.yml` if it moved, then PR into `main`.

## Task 12: A merge conflict

Most often `version.yml`, when two versions of one product are released close together.
Keep **both** lines, newest version first. In VS Code, open the file marked **!** in Source
Control → **Accept Both Changes** → put them in order → save → **Commit** → **Sync Changes**.
**[SHOT-10]**
If unsure, stop and ask.

## Task 13: Ask the AI (Copilot or Claude Code)

Example requests that work well:

- "Apply this change to every version folder of the Redis plug-in that has this page: …"
- "Start release 6.2.0 from 6.1.0: copy the folder and update version numbers in `metadata.yml`."
- "Turn this list into a table with the columns Field and Description."
- "Check this page before my PR: heading levels, links, images."
- "Draft release notes from the Jira issues in fix version 6.2.0."

Then **read every change in Source Control before committing.** The AI never merges, and
never pushes to `main` or `wip`.

---

## Do not break

- The **page header** (between the `---` lines at the top). Do not touch `csh:` lines in it.
- **`csh.yml`** and help IDs: the product's Help buttons point to them.
- **File names**: renaming breaks the address (Task 6).
- **Heading levels**: never skip one (`##` straight to `####`); the page is shown empty.
- **`toc.yml` indentation**: it builds the menu.
- **`redirects.yml`, `301.yml`, `metadata.yml`** at the product level: leave them alone.

## Who to ask

| Question | Ask |
|---|---|
| Content, the repo, branches, this guide | Mayur |
| Site design, publishing, a build that does not finish | Digital Platform |

---

### Screenshots to take in the rehearsal

Writer-level account, 100 % zoom, crop to the window, save as
`docs/writer-quick-reference/SHOT-nn.png`.

| ID | Screen |
|---|---|
| SHOT-01 | VS Code: Clone from GitHub, repo picked |
| SHOT-02 | VS Code: page and Markdown preview side by side |
| SHOT-03 | VS Code: branch menu, Create new branch, while on `main` |
| SHOT-04 | VS Code Source Control: changed file, message box, Commit button |
| SHOT-05 | VS Code: `toc.yml` with a new entry |
| SHOT-06 | VS Code: Create Pull Request with target `wip` |
| SHOT-07 | Staging page after the build |
| SHOT-08 | VS Code (or GitHub): pull request with target `main` |
| SHOT-09 | VS Code: Git: Merge Branch with `origin/main` picked |
| SHOT-10 | VS Code: conflict in `version.yml`, Accept Both Changes |
| SHOT-11 | VS Code: MCP server list with github and atlassian running |
| SHOT-12 | Claude Code: `/mcp` showing atlassian connected |
| SHOT-13 | VS Code: recommended GitHub Pull Requests extension, Install |

### Open points

- `toc.yml` and the version `metadata.yml` say "do not edit by hand" in their first lines,
  but writers must edit them (Tasks 5 and 11). Change those comment lines in every repo
  before training.
- Rename/move recipe (Task 6): which redirect file a writer edits, and whether a writer does
  it at all.
- Build time on staging (Task 7).
- Whether the GitHub Pull Requests extension opens a second pull request (into `main`) from
  a branch that already has one into `wip` (Task 8); GitHub itself allows it.
- Final home for this guide: Confluence, or a file in each docs repo.
