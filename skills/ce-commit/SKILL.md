---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit or save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commits from the current working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each requested logical change is committed with an explicit file list and a message that states the outcome, and `jj status` shows only changes intentionally left out, if any. **Stop when:** there are no eligible changes.

## Context

Run every JJ command as its own shell call with the tool's working directory set to the target workspace's absolute root. Resolve that root with `jj workspace root` if needed. Use the current workspace, including any existing isolation. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) for command details.

- `jj status` — inspect `@`, its parents, changes, conflicts, and snapshot warnings. Stop if no JJ workspace is available. A clean status means there is nothing to commit; if intended untracked files were not snapshotted, resolve their inclusion with the caller before claiming the work is clean.
- `jj diff --summary` and `jj diff` — identify the changed paths and inspect their content. For a rename, account for both the old and new paths when assigning it to a group.
- `jj log --no-graph -r '@ | @-'` and `jj bookmark list --all-remotes` — identify the working change, its base, and the relevant bookmarks. Determine the default bookmark from repository instructions or verified remote metadata when available. Treat `main` and `master` as protected default candidates.

### Compose the message

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and the applicable repository instructions. Resolve the history head from the task: use the verified relevant feature or target history where the task identifies one, otherwise use the parent of the working change. Verify the anchor resolves to a single revision and substitute its commit ID for `<verified-history-head>` below. When the intended anchor is ambiguous, resolve the intended lineage before sampling. A style sample is separate from any exact review range.

```text
jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'
```

Compare several complete descriptions when available, including subjects and bodies: look for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. User instructions and repository-local syntax take precedence. Apply compatible Go guidance to clarity, concision, and structure; if there is no meaningful history, use explicit user and project instructions plus compatible Go guidance without inferring a local precedent.

The following verbatim Go excerpts are source guidance, including the illustrative example; they do not prescribe this repository's syntax:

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

State the outcome in the subject; use the body for motivation or trade-offs the subject doesn't make clear. When one plan Implementation Unit ID is already in hand and covers the commit, include it according to local conventions. Do not look for a plan or add an ID if the scope spans units or is unclear. Credit other people's work that would otherwise land without their names, including its authors and co-authors. Copy recorded identities exactly, use the repository's attribution convention, and name contributors in the body if the convention does not support a trailer or no email is recorded. Preserve applicable context and credit from an existing working-change description.

## Workflow

1. **Gather and scope.** Gather the context above. Honor `exclude:<paths>` throughout and report excluded files. If changes clearly split into distinct concerns, group them by file (at most two or three commits, no interactive hunk selection); otherwise use one group. Stop if no group remains.
2. **Choose a local feature bookmark before committing.** Reuse the verified feature bookmark at `@` or its parent. If there is no eligible feature bookmark, including when starting from the default parent, derive a name from the change, check for collisions, and use `jj bookmark create <feature-bookmark> -r @`. Choose a non-conflicting suffix if needed. Never move a default bookmark. If `@` itself carries a protected or unrelated bookmark, is immutable, is a merge, has conflicts, or has descendants whose rewrites are outside the task, stop and report the blocker; creating a new bookmark there would not protect the existing history.
3. **Commit only the named files.** Compose each message using the standards above. Immediately before each commit, re-read the working change, bookmark and exact path set; stop on unexpected changes. Pass the full message, including any newlines, as one literal `-m` argument using the shell tool's argument handling or the current shell's literal quoting. Use one exact workspace-relative file pattern per path, with fileset quoting and escaping where needed; never use a directory prefix or a broad fileset.

   ```text
   jj commit -m "<message composed from the standards above>" -- root-file:path/to/file1 root-file:path/to/file2
   ```

   JJ keeps the named changes in the completed revision and carries the remaining changes into the new `@`. Verify the completed revision against the pre-commit working change ID and its exact diff. A bookmark already at that change follows the rewrite; if the chosen feature bookmark is still at the previous tip, move only that exact local bookmark to the verified completed revision. Before moving it, confirm its previous target has not changed and is an ancestor of the completed revision. Re-read status before the next group; if verification or bookmark movement fails, report the completed revision and stop rather than retrying the commit blindly.
4. **Confirm.** Run `jj status` and verify the feature bookmark points to the last completed revision. Report each completed commit ID and subject, the local bookmark, and any excluded or otherwise uncommitted changes.
