---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit or save changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working tree. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, and `jj status` is clean of those changes. **Stop when:** there are no eligible changes to commit.

## Context

Resolve the target with `jj workspace root`. Run all subsequent commands from that absolute workspace root by setting the shell tool's working directory. Gather context with each command as its **own** shell tool call so its exit status is visible.

| Command | Purpose |
| --- | --- |
| `jj status` | Working-copy state, including automatically tracked new files and conflicts |
| `jj diff -r @` | Changes in the working-copy change relative to its parents |
| `jj log -r '(@ \| @- \| trunk())'` | Working-copy change, all its parents, and the configured trunk |
| `jj bookmark list --all-remotes` | Local and remote bookmark names and verified targets |

Use the configured trunk and project instructions to establish the default bookmark; compare bare names and also protect `main` and `master`. In JJ, an unbookmarked `@` above a feature tip is normal. Resolve the active feature from task context and verified local bookmark targets at `@` or on its parent line. Do not pick an unrelated bookmark, a remote-only bookmark, or a default bookmark to advance. If the trunk query fails, inspect `@` and `@-` separately and use verified project defaults.

Treat this as a snapshot. Re-read working-copy status, the selected paths, and the relevant bookmark targets immediately before committing if anything may have changed.

## Workflow

0. **Gather** — resolve the workspace and inspect the context above. Stop if the target is not a JJ workspace or the change to commit cannot be verified.

1. **Nothing to commit** — if `jj status` shows no changes or all changes are outside the owned scope, report that and stop. Respect `exclude:<paths>`: leave those paths in the working copy and report that they were left out. If requested files are ignored, report them before proceeding; do not add them implicitly. Stop for unresolved conflicts on selected paths.

2. **Bookmark first** — when there is no verified active feature bookmark, derive a feature name from the change content, pick a non-conflicting suffix if it exists locally or remotely, and run `jj bookmark create <name> -r @`. Re-read its target. If a protected or unrelated bookmark points directly at `@`, stop and report it: committing would rewrite that bookmarked change. A protected bookmark on a parent is a normal base.

3. **Logical commits** — if changed files clearly split into distinct concerns, make separate commits (whole files only, 2–3 max). If ambiguous, make one commit.

4. **Compose** — follow Message Composition below for each group.

5. **Commit named files only** — pass the composed description as one literal argument, preserving its newlines. Use the shell's literal quoting so the message is not interpreted as shell syntax. Use exact filesets for each verified workspace-relative path (`file:`; quote and escape fileset metacharacters as needed). Include both changed paths of an owned rename if both belong in the group. Never omit the file list, use a broad selector, or call `jj commit` for an empty group.

```text
jj commit -m "<message composed using Message Composition>" -- file:path/to/file1 file:path/to/file2
```

   JJ commits the selected paths and carries the rest into a new working-copy change. Verify the just-committed revision using `jj log -r @-` and `jj diff -r @- --summary`, then check `jj status` for the remaining changes. If the feature bookmark still points to its verified previous target, advance it with `jj bookmark move exact:<name> --from <verified-previous-target> --to <verified-committed-revision>` and verify the result. If its target moved unexpectedly or verification fails, stop and report the state. Repeat for each group.

6. **Confirm** — report commit IDs and subjects, and any excluded or other changes left in `@`.

## Message Composition

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide. From the target workspace's absolute root, identify the relevant history head from the task and verified ancestry, normally the parent of the working-copy change being committed. If there are several parents, verify which parent or verified base is relevant to the task. Inspect several recent full subjects and bodies with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement.

Repository-local syntax established by project instructions and recent history takes precedence over the Go guidance. Apply the compatible guidance to clarity and structure: state the outcome, and explain the motivation or trade-offs when they are not obvious. With no history, use explicit project or user instructions and the Go guidance without inventing a precedent. Include the applicable Implementation Unit ID when already known and the commit belongs to that one unit; do not hunt for a plan. Credit humans whose work would otherwise land without attribution, using the repository's established syntax. Copy recorded identities exactly, including any recorded co-authors; when no email is recorded, credit the person by name in the body.

**Go source guidance (illustrative and subordinate to repository-local syntax):**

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
