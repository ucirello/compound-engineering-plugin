---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating description. Use when the user asks to commit/save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working-copy change. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a description that states the outcome, and `jj status` shows none of the committed changes remain in the working copy. **Stop when:** there are no eligible changes.

## Context

Run `jj workspace root` from inside the target workspace. If it fails, report that a JJ workspace could not be resolved and stop. Set the shell tool's working directory to the returned absolute root for every repository command. Gather context with each command as its own shell tool call, using arguments appropriate to the shell. Interpret nonzero exits before continuing.

| Command | Purpose | Non-zero / empty means |
| --- | --- | --- |
| `jj status` | Working-copy changes and conflicts | A clean `@` has nothing to commit |
| `jj diff -r @` | Contents of working-copy changes | Empty diff means no content changes |
| `jj bookmark list --revision '@ \| @-'` | Local bookmarks on the working copy and its parent(s) | No local bookmark at those revisions |
| `jj git remote list` | Repository remotes for default-bookmark discovery, if configured | No remote information |

**Default bookmark name:** use the project's documented default or the verified remote's default branch. If needed and the GitHub repository is verified, run `gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` in the target workspace with `GIT_DIR` set to the result of a successful `jj git root` from that same root (`GIT_DIR=$(jj git root)` in a POSIX shell; in PowerShell capture `jj git root`, verify success, then pass its result as `GIT_DIR` in the environment of `gh`). Treat `main`, `master`, and any verified default as protected. Compare bare local names with the default, rather than comparing `name` with `name@remote`.

Treat this as a snapshot. Recheck bookmarks and working-copy changes immediately before committing if anything may have changed.

## Workflow

0. **Gather** — run the Context commands, then continue.

1. **Nothing to commit** — if `jj status` shows a clean working copy, report that and stop. JJ normally snapshots new non-ignored files into `@`; if expected files are missing, check for snapshot warnings (such as large files) or ignore rules rather than claiming they were committed. Stop on unresolved conflicts. Honor `exclude:<paths>`: those paths stay in the working copy, and the report names what was left out. If no eligible paths remain, stop.

2. **Choose a topic bookmark** — use the verified non-default bookmark for the current topic, which may be on `@-` because JJ leaves a working-copy child above the last commit. If there is no topic bookmark or the work is based on the default bookmark, choose a new feature bookmark from the change content. Check for name collisions with `jj bookmark list --all-remotes exact:<topic-name>`; use a non-conflicting suffix. This routine choice needs no additional approval. If committing `@` would rewrite a protected or unrelated bookmark already at `@`, or the intended topic is ambiguous, stop and report the ambiguity rather than moving such a bookmark.

3. **Convention** — Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

   Before composing, read the **full** [Go commit-message guide](https://go.dev/wiki/CommitMessage) and examine several recent subjects **and bodies** in the target workspace. Resolve the history head from the actual work: usually the verified parent of `@`, or the verified task base when that is the relevant line of history. For example, from the absolute workspace root run:

   ```bash
   jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'description ++ "\n"'
   ```

   Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow explicit user/project instructions and the repository-local syntax established by `jj log`; local syntax always wins where it differs from the Go guidance. Use compatible Go guidance to make the description clear, concise, and easy to scan within that pattern. If there is no history, use explicit user/project instructions and the Go guidance without claiming a local precedent.

   **Verbatim Go excerpts (source guidance; the example is not a repository template):**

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

4. **Logical commits** — if changed files clearly split into distinct concerns, make separate commits (whole files only, 2–3 max). Keep both paths of a rename together; if one is excluded, leave both out. If the grouping is ambiguous, make one commit.

5. **Message** — name the outcome rather than the file list. Use the body when motivation or trade-offs are not obvious from the subject or the repository expects a body. Include a plan Implementation Unit ID when it is already in hand and identifies this commit's one unit; use placement consistent with the observed syntax. Do not hunt for a plan. Omit the ID when the commit spans units, the unit is unclear, or no plan is in hand. When carrying someone else's work that will not otherwise land under their name (ported from their branch or PR, or applied from their patch), credit the human authors and co-authors using the repository's format. If that format uses co-author trailers, copy each identity exactly from the original commits or patch. Otherwise, or if no email is recorded, name the contributors in the body. Never guess an email.

6. **Commit named files only** — verify each group's selection with `jj diff --summary -r @ -- <exact-filesets>` before committing. Pass the full composed description as a single literal argument, preserving newlines and shell metacharacters. Use one exact `file:` fileset for each named path, quoting special characters for both the JJ fileset and the shell. For example:

   ```bash
   jj commit -m "<message composed from the standards above>" -- 'file:"path/to/file1"' 'file:"path/to/file2"'
   ```

   The explicit file list is required because a bare `jj commit` takes all of `@`. With path arguments, JJ puts the named changes in the completed commit and leaves remaining work in the new `@`. Never invoke the command for an empty selection.

   After each commit, verify its exact ID and scope with `jj log` and `jj diff --summary`; `@-` identifies the just-finalized commit in the normal workflow. Create the chosen feature bookmark with `jj bookmark create <name> -r <verified-commit>` after the first commit so it points only to finalized work. For additional commits, or when continuing a verified existing topic, advance only that topic bookmark to the verified finalized commit if it is not already there. Use `jj bookmark move --from <verified-old-target> --to <verified-commit> exact:<topic-name>` after verifying the move is forward. Never move the default bookmark or point the topic at the new working copy. If a commit succeeds but a bookmark operation fails, report the completed commit ID and the bookmark blocker rather than recommitting the group.

7. **Confirm** — use `jj status` and verify the topic bookmark's final target. Report commit ID(s) and subject(s), plus any excluded or otherwise out-of-scope files left in the working copy.
