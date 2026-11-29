---
name: ce-commit
description: Create a Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit/save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, and `jj status` shows none of those changes left in the working copy. **Stop when:** there are no eligible changes to commit.

## Context

Resolve the target with `jj workspace root` and run each command from that workspace's absolute root. If it is not a JJ workspace, stop. Use separate shell tool calls (program + args) where possible; interpret non-zero exits rather than suppressing them. See the [JJ Git command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot working-copy state, including new files, conflicts, and any files JJ left untracked |
| `jj diff` | Read the working-copy change against its parent(s) |
| `jj log -r '@ \| @-'` and `jj bookmark list -r '@ \| @-'` | Identify the current change, parent(s), and associated local bookmarks; JJ has no checked-out branch |
| `jj git remote list` | Identify the repository's remotes when determining the default bookmark |

**Default bookmark name:** use verified project or remote information. If needed, for a verified GitHub remote, use `GIT_DIR=$(jj git root) gh repo view "<verified-owner/repo>" --json defaultBranchRef --jq '.defaultBranchRef.name'` from the target root. In PowerShell, set `$env:GIT_DIR` to the output of a successful `jj git root` call before invoking `gh`. Compare using the bare name, not a remote-qualified name; treat `main` and `master` as protected defaults as well.

## Workflow

0. **Gather** — run the Context checks. Treat the result as a snapshot, not authorization to include all changes.

1. **Nothing to commit** — if `jj status` confirms there are no changes, report that and stop. Identify the eligible named files, honoring `exclude:<paths>` before changing any bookmarks; if no eligible changes remain, report what was left out and stop. Do not rely on the diff alone to discover files JJ left untracked. Do not silently drop an intended file that JJ did not snapshot, force-add ignored paths, or resolve conflicts as part of committing; report the blocker if it affects the requested scope.

2. **Bookmark first** — do not move a default bookmark. If one already points directly at the working-copy change, or committing would rewrite other unrelated bookmarks or published history, stop and report the conflict rather than rewriting them. If there is no clearly associated feature bookmark, or the work starts from a default bookmark, create a non-conflicting local feature bookmark at `@` with `jj bookmark create --revision @ <name>`; verify its target before committing. Keep an existing feature bookmark when its association is verified.

3. **Convention** — before composing, read the full [Go CommitMessage guide](https://go.dev/wiki/CommitMessage) and examine recent commit subjects **and bodies** using JJ from the target workspace's absolute root. Resolve the relevant history head from the actual task and repository (normally the verified parent of the working-copy change, or the task's verified integration head when appropriate). Substitute its exact revision in `jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'description ++ "\n"'`. Compare several descriptions when available for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Do not substitute this style sample for any reviewed range.

   Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

   Repository-local syntax established by project instructions and `jj log` wins when it differs from the Go guidance. Honor explicit user requirements. Apply compatible Go guidance for clarity, structure, and wrapping within the observed pattern, not as a replacement for it. If no history exists, follow explicit project/user instructions and compatible Go guidance without inventing a repository precedent.

   **Verbatim Go source guidance (illustrative, not a mandatory repository template):**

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

4. **Logical commits** — if the eligible files clearly split into distinct concerns, make separate commits (whole files only, 2–3 max). If ambiguous, one commit.

5. **Message** — communicate the outcome, not the file list. Explain motivation or trade-offs when they are not obvious. Identify a single plan Implementation Unit by its actual U-ID when already in hand for this commit; do not hunt for a plan or add a unit ID when the commit spans units or the unit is unclear. If porting or applying someone else's work that would otherwise land without their name, credit its human authors and credited human co-authors using repository conventions. Copy recorded identities exactly; never guess an email. Name contributors in the body when email is missing or the repository does not use authorship trailers.

6. **Commit named files only** — re-read `jj status`, the selected diffs, and bookmark targets before each commit if anything may have changed. Honor `exclude:<paths>`: those paths stay uncommitted and are reported as left out. Leave other out-of-scope work uncommitted too; JJ has no staging area. Pass the entire composed message as one literal argument (including any newlines; do not let the shell interpolate it) and use an exact workspace-relative fileset for each explicitly selected file:

   ```text
   jj commit -m "<message composed from the standards above>" 'root-file:"file1"' 'root-file:"file2"'
   ```

   Replace the example paths with the selected paths, quoting them as JJ fileset string literals and passing each fileset as a separate argument. Check the resulting selection with `jj diff --summary` using the same filesets before committing. Never use a bare `jj commit`, a broad directory, or a wildcard. With paths, `jj commit` leaves the selected changes in the committed change and puts the remaining changes in a new working-copy change. Verify the committed revision and change scope after each group. If the feature bookmark did not already follow the committed change, advance only that bookmark from its verified previous target to the new committed revision with `jj bookmark move --from <verified-old-target> --to <verified-committed-revision> exact:<feature-bookmark>`. Verify the move before continuing; do not force it or guess if the target changed.

7. **Confirm** — run `jj status`; confirm that only uncommitted work remains in `@` and report the verified commit IDs and subjects, including any excluded paths left behind.
