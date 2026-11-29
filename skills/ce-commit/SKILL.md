---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit or save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current JJ working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, the feature bookmark points at the last commit, and `jj status` shows none of the committed changes remain pending. **Stop when:** there is nothing in scope to commit.

## Context

Use the target workspace's absolute root from `jj workspace root` as the shell tool's working directory for every repository command. Run each JJ command separately. Treat an error as evidence to interpret; a failed command does not establish that the working copy or history is empty. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) and [bookmark guide](https://docs.jj-vcs.dev/latest/bookmarks/).

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot working-copy changes, including new non-ignored files, and check for conflicts. |
| `jj diff -r @` | Inspect the exact working-copy change relative to its parent state. |
| `jj log --no-graph -r @ -r @-` | Identify the working-copy change and its parent(s). |
| `jj bookmark list --all-remotes` | Verify bookmark targets, defaults, and name collisions. JJ has no checked-out bookmark. |
| `jj log --no-graph -r 'trunk()'` | Inspect the configured trunk as a candidate for the default; confirm against project and remote context. |

If the default bookmark is unclear and the workspace backs a GitHub repository, verify that `jj git root` succeeds, then run this in a Bash shell with its working directory set to the same absolute workspace root:

```bash
GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'
```

Compare the bare bookmark name, without a remote qualifier. Protect `main` and `master` as conservative defaults if no default can be verified; do not assume an ambiguous bookmark is safe to advance.

## Workflow

0. **Gather** — run the Context commands above and read applicable project instructions for the files in scope.

1. **Nothing to commit** — if `jj status` shows no pending changes, report that and stop. Honor `exclude:<paths>`: excluded files stay out of every commit. If exclusions leave nothing in scope, report that and stop. If the selected content is conflicted, resolve it only when authorized or report the blocker.

2. **Select a feature bookmark** — reuse a verified task bookmark on `@` or its immediate parent. If no such bookmark exists (for example, when `@` is above the default bookmark), choose a fresh, task-specific name before committing. Check for collisions and choose a non-conflicting suffix. The commit request authorizes this routine local bookmark creation. Attach the fresh bookmark to the first verified commit, so it never points at a pending remainder. A bookmark directly on `@` follows that change when rewritten: if committing would rewrite a default, protected, or unrelated bookmark, or replace an unrelated existing description, stop and report the blocker.

3. **Convention** — before composing, read the full [Go CommitMessage guide](https://go.dev/wiki/CommitMessage) and compare several full descriptions (subjects and bodies). Verify the relevant history head from the task bookmark, parent of the pending change, or other verified target history. For example, from the target workspace root, substitute the verified commit ID in `jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'commit_id ++ "\n" ++ description ++ "\n\n"'`. If the recent sample has no bodies, inspect more of that same history. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Respect explicit user instructions and repository-local syntax established by project instructions and history. If there is no history, use explicit instructions and the Go guide without claiming a repository precedent.

4. **Logical commits** — if changed files clearly split into distinct concerns, make separate commits (file level only, 2–3 max). If ambiguous, make one commit. Keep both paths of a rename together when they are in scope.

5. **Message** — Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

   Repository-local syntax always wins where it differs from the Go guidance. Apply compatible Go guidance to clarity and structure: name the outcome, keep the subject concise, explain motivation or trade-offs when needed, and distinguish a completed issue fix from work that only relates to an issue. Include a plan Implementation Unit ID when it is already in hand and this commit covers that one unit, placing it where the repository's syntax permits. Do not hunt for a plan or add an ID when the commit spans units or the unit is unclear. When porting someone else's work that would otherwise lose attribution, preserve credit for its human authors and credited contributors in the repository's accepted form. Copy recorded identities exactly and never guess an email; use their names in the body when trailers are unsuitable or an email is missing.

   **Go source excerpts** (illustrative guidance, not a mandatory repository template):

   > Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

   ```text
   net/http: handle foo when bar

   [longer description here in the body]

   Fixes #12345
   ```

   > Notably, for the subject (the first line of description):
   > - the name of the package affected by the change goes before the colon
   > - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
   > - the verb after the colon is lowercase
   > - there is no trailing period
   > - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).

   > For the body (the rest of the description):
   > - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
   > - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
   > - there is no Markdown in the commit message.
   > - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

6. **Commit named files only** — immediately before each group, recheck `jj status`, the bookmark targets, and the selected diff against the agreed file list and exclusions. Use exact repository-relative file selectors, escaping special characters for both the JJ fileset and the shell. JJ has no staging step. Pass the entire composed description as one literal `-m` argument, preserving newlines and preventing shell interpolation:

   ```bash
   jj commit -m '<message composed from the standards above>' -- 'root-file:"path/to/file1"' 'root-file:"path/to/file2"'
   ```

   Always pass the verified nonempty list; omitting it commits every pending change. Selected files stay in the described commit; the rest move to the new working-copy change on top. Before the next group, use `jj log --no-graph -r @- -T 'change_id ++ "\n" ++ commit_id ++ "\n" ++ description'` to confirm the new parent has the previous working-copy change ID and the intended description. Record its full commit ID and verify its diff contains only the agreed group. If the command fails or the result is unclear, inspect the state before retrying so an already completed group is not repeated.

   Create a fresh bookmark with `jj bookmark create --revision <verified-commit-id> <feature-bookmark>`. If the selected feature bookmark already followed the committed change, leave it there. Otherwise confirm that it still points to the expected prior revision and that the completed commit descends from it, then advance only that bookmark with `jj bookmark move --to <verified-commit-id> exact:<feature-bookmark>`. If the bookmark changed unexpectedly, report the completed commits and the blocker.

7. **Confirm** — check `jj status` and verify the feature bookmark's final target. Report each commit hash and subject, and disclose any exclusions or other changes left pending.
