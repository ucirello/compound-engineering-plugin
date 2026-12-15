---
name: ce-commit
description: Create local Jujutsu commits with clear, repo-appropriate messages. Use when the user asks to commit or save working-copy changes.
---

# Jujutsu Commit

Create well-crafted local commits from the working-copy change (`@`). No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, the feature bookmark points to the last completed commit, and `jj status` shows that those changes are no longer pending. **Stop when:** there are no changes in scope to commit.

## Context

Use `jj workspace root` to resolve the target workspace's absolute root. Set that root as the shell tool's working directory for each command. If it cannot be resolved, stop and report why. Gather context with separate shell tool calls; a non-zero exit is a state to interpret, not a failure to suppress.

| Command | Purpose |
| --- | --- |
| `jj status` | Check the working-copy change, its parents, and conflicts. Inspect warnings about files JJ could not snapshot; do not report a clean workspace if such files remain. |
| `jj diff --summary` and `jj diff` | Inspect pending paths and their contents. JJ has no staging area; select paths at commit time. |
| `jj log --no-graph -r '@ | parents(@)'` and `jj bookmark list --all-remotes` | Identify the current lineage, nearby local bookmarks, and their remote counterparts. JJ has no checked-out branch. |

Determine the repository's default bookmark from project instructions or the hosting service when available. For GitHub, run `GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` from the target root (verify `jj git root` succeeds first; with PowerShell, supply its resolved output as `GIT_DIR` in the `gh` process environment). Compare bare local names, never a remote-qualified name. Treat `main`, `master`, and the verified default name as protected; if lookup is unavailable, still protect `main` and `master`.

## Workflow

1. **Check scope.** If `jj status` shows no pending files, report that and stop. Honor any explicit path scope and `exclude:<paths>`: excluded files stay in `@` and are reported as left out. If nothing remains in scope, stop. Review conflicts before proceeding; do not commit unresolved conflicts in the selected paths.

2. **Choose the feature bookmark.** Reuse an unambiguous local feature bookmark on `@` or its direct parent that belongs to this work. If there is no such bookmark or the only candidate is protected, select a new feature name and check it against local and remote bookmark names; choose a non-conflicting suffix when needed. If a protected or unrelated bookmark points directly to `@`, stop and report it: committing would rewrite its target. If multiple existing bookmarks make the intended target unclear, resolve the ambiguity before updating any of them. For native bookmark behavior, see the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-bookmark).

3. **Plan logical commits.** If changed files clearly split into distinct concerns, make 2–3 commits at most, at file granularity. If ambiguous, make one commit. Include both changed sides of a rename in the same group. Never include a broader directory or pattern that can capture unrelated changes.

4. **Compose the message.** Read the full [Go commit message guide](https://go.dev/wiki/CommitMessage) and the project's instructions. From the target workspace's absolute root, verify the history anchor for this task: for local working-copy changes, start from the captured parent revision of `@` (use the verified parents as a union for a merge). Read several complete recent descriptions:

   ```sh
   jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'
   ```

   Compare subjects and bodies for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Repository-local syntax established by project instructions and history takes precedence; apply compatible Go guidance to clarity, quality, and structure. If there is no history, use explicit project/user instructions and Go guidance.

   **Go source guidance (illustration, not a repository template):**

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

   Name the outcome rather than listing files. Add a body when motivation or trade-offs need explanation. Record the plan Implementation Unit ID if it is already known and applies to this commit alone; follow local syntax for its placement and do not search for a plan solely to find an ID. When incorporating work that would not otherwise land under its human authors' names, preserve human credit from the original commits or patch, following local conventions. Copy verified identities exactly; if no email is recorded, credit those people by name in the body. Omit creator attribution for models, harnesses, skills, and automation.

5. **Commit only named paths.** Immediately before each group, re-read `jj status`, the selected diff, and bookmark targets. If the reviewed content or intended target changed, re-evaluate before proceeding. Pass the entire description as one literal argument, preserving newlines and preventing shell expansion of `$` or backticks. Use exact root-relative `root-file:` filesets:

   ```sh
   jj commit -m '<message composed from the standards above>' -- 'root-file:path/to/first-file' 'root-file:path/to/second-file'
   ```

   Never omit the explicit path list. `jj commit` records the selected paths, then leaves all remaining changes in the new `@`. Verify the new parent is the completed commit by checking its paths and description; capture its full commit ID. Use that ID, not the new `@`, when creating the selected feature bookmark with `jj bookmark create <name> --revision <completed-commit-id>`. For an existing feature bookmark, advance it only from its verified prior target with `jj bookmark move --from <verified-prior-target> --to <completed-commit-id> 'exact:<name>'`. A bookmark already on the committed change follows its rewrite; verify where it landed and move it only if needed. Re-check the bookmark after each commit. If the commit succeeds but the bookmark update fails, report the completed commit ID and the bookmark error; do not repeat the commit or overwrite a concurrently moved bookmark.

6. **Confirm.** Run `jj status` and verify the completed commits and feature bookmark with `jj log` and `jj bookmark list`. Report commit IDs and subjects, the bookmark, and any files left pending, including exclusions.
