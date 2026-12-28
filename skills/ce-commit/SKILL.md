---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit or save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commits from the current working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, and `jj status` and the committed diffs confirm those changes are no longer in the working copy. **Stop when:** there are no eligible changes to commit.

## Context

Resolve the target's absolute root with `jj workspace root`, then set the shell tool's working directory to that root for every repository command below. Run each command as its own call. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).

| Command | Purpose |
| --- | --- |
| `jj status` | Working-copy state, including conflicts and normally auto-tracked additions |
| `jj diff` | Pending changes in `@` relative to its parents |
| `jj log --no-graph -r '@ | @-'` | Identify the working-copy change and its parent(s) |
| `jj bookmark list -r '@ | @-'` | Find local bookmarks at or immediately behind the working copy |
| `jj log --no-graph -r 'trunk()'` | Resolve the configured default line; confirm the name and remote with `jj bookmark list --all-remotes` |

If JJ cannot resolve a workspace, stop. If the default bookmark is unclear and the repository is on GitHub, try `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')`. Compare bare bookmark names, treating `main`, `master`, and any verified default name as default lines.

## Workflow

1. **Check pending work.** Use `jj status` and `jj diff` together. If auto-tracking is restricted, also inspect intended new files that may not appear in the diff. Explicitly track only named, eligible new files using `jj file track` with exact filesets; do not override ignores. If there are no eligible changes, report that and stop. Resolve uncertainty about conflicts or unrelated work before committing.

2. **Identify the feature bookmark.** If there is an unambiguous non-default bookmark at `@` or its direct parent that belongs to this task, use it. Otherwise choose an unused feature name from the change content, adding a suffix on collision. Before the first commit, create the new bookmark at the verified `@` with `jj bookmark create <feature-name> -r @`. Re-read the bookmark targets. JJ rewrites `@` when committing, so if a default or unrelated bookmark points directly at `@`, stop and report the blocker rather than rewriting that bookmark. If multiple candidate feature bookmarks make ownership ambiguous, do not guess or move them. Default bookmarks at a parent stay there.

3. **Choose logical commits.** If changed files clearly split into distinct concerns, make separate commits (file level only, 2–3 max). If ambiguous, make one. Honor caller `exclude:<paths>` throughout, including tracking; report excluded paths. Include both sides of a rename in the same group, or leave both out if an exclusion prevents committing the rename intact.

4. **Compose the message.** Read the full [Go commit-message guide](https://go.dev/wiki/CommitMessage) and compare several recent complete descriptions in the actual target history before drafting. For ordinary working-copy changes, resolve the parent with `jj log --no-graph -r '@-' -T 'commit_id ++ "\n"'`. If there are multiple parents, use the verified task line among them or examine the relevant parent histories separately. Use the verified parent commit ID as the history anchor, rather than `@` (the change being composed) or an unrelated default bookmark. Sample the history from the target workspace's absolute root:

   ```bash
   jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'description ++ "\n"'
   ```

   **Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

   Explicit user and repository instructions and repository-local syntax take precedence over Go guidance. Look for recurring prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Apply compatible Go guidance to make the subject name the outcome and to explain motivation or trade-offs when they are not obvious. If there is no prior history, follow explicit instructions and applicable Go guidance without inventing a repository precedent.

   If a plan Implementation Unit ID is already in hand and the commit belongs to that single unit, include the ID in a way compatible with local standards; do not hunt for a plan. Preserve human credit for work ported from someone else's branch, PR, or patch when it would otherwise be lost. Use the original authors and co-authors with exact identities from the source; use project-supported trailers where appropriate, or credit them in the body if trailers are disallowed or no email is recorded. Never guess an email.

   **Go Wiki excerpts and example — source guidance, not a repository template:**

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

5. **Commit named paths.** Immediately before committing each group, re-check `@`, its pending diff, and the feature bookmark's target. If the group or target changed, reassess before proceeding. Use one exact `root-file:"…"` fileset argument per workspace-relative path, quoting and escaping it as needed. Pass the complete multiline description as one literal argument, preserving its blank lines, dollar signs, and backticks. Run from the absolute workspace root:

   ```bash
   jj commit -m '<message composed from the standards above>' -- 'root-file:"path/to/file1"' 'root-file:"path/to/file2"'
   ```

   Never omit the paths. `jj commit` leaves the selected changes in the described revision and carries the remaining work into a new `@` on top. Verify the new `@-` is the commit just created and its diff contains exactly the group. A bookmark already on the committed change follows the rewrite. If the selected feature bookmark is still at the verified previous parent, advance only that bookmark with `jj bookmark move <feature-name> --from <verified-previous-target> --to <verified-new-commit>`; stop on an unexpected target or conflict. Repeat for remaining groups.

6. **Confirm.** Run `jj status` and verify the feature bookmark points to the last commit. Report each commit ID and subject, and note any excluded or remaining work. If a commit succeeded but confirmation or bookmark movement failed, report its verified ID and the incomplete step rather than committing the group again.
