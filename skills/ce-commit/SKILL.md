---
name: ce-commit
description: Commit selected working-copy changes locally with repository-appropriate Jujutsu descriptions. Use when the user asks to commit or save changes.
---

# Jujutsu Commit

Create well-crafted local commits from the current working copy. Use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical group is committed with an explicit file list and a description that states the outcome, the feature bookmark points to the final commit, and `jj status` is clear of the committed changes. **Stop when:** there are no changes to commit.

## Context

Resolve the absolute root with `jj workspace root`; if there is no JJ workspace, stop. Run each command as its own shell call with the working directory set to that absolute root. This keeps paths workspace-relative and avoids shell-specific command chaining.

| Command | Purpose |
| --- | --- |
| `jj status` | Check working-copy changes, warnings, and conflicts. |
| `jj diff` | Inspect the actual changes in `@`. |
| `jj log -r '@ | @-'` | Identify the working-copy change and its parent(s). |
| `jj bookmark list -a -r '@ | @-'` | Inspect the local bookmarks and their remote counterparts at those revisions. |
| `jj log -r 'trunk()'` | Identify the configured trunk, if any. Verify its bookmark in project instructions or the bookmark list; a root-only result does not establish a default bookmark. |

If a GitHub remote is verified and its default bookmark is still unclear, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')` in a POSIX shell. Otherwise set the shell tool's working directory to the absolute workspace root, resolve `jj git root` there, and pass the successful result as `GIT_DIR` to that `gh` call. Verify the repository is the intended one. Compare **local** bookmark names without remote qualifiers. Treat `main` and `master` as protected too. See [JJ bookmarks](https://docs.jj-vcs.dev/latest/bookmarks/) and the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

## Workflow

1. **Check for work** — if `jj status` shows no changes, report that and stop. Check snapshot warnings before concluding that all eligible files were included. If the working copy is conflicted or its ownership or ancestry is unclear, stop and report the blocker.

2. **Bookmark the feature** — use a verified, unambiguous feature bookmark at `@` or its single parent. If there is no such bookmark, including when `@` is directly above the default bookmark, create a task-derived feature bookmark with `jj bookmark create <name> -r @`. Check local and remote bookmark names before creation and use a non-conflicting suffix when needed. This routine step needs no extra approval. If `@` itself carries a default, protected, or unrelated bookmark that would move when `@` is rewritten, stop and report it; adding a feature bookmark there would not protect the other reference.

3. **Group changes** — if changed files clearly split into distinct concerns, make two or three commits at most, splitting by file rather than by hunk. If ambiguous, use one commit. Keep both sides of a rename together. Honor invocation `exclude:<paths>` and the user's requested scope; leave those paths in the working copy and name the exclusions in the report.

4. **Compose each description** using the instructions below. State the outcome, and explain motivation or trade-offs when they are not apparent from the subject. Include a plan Implementation Unit ID when one is already in hand and clearly applies to this group. Do not search for a plan or infer an ID. If someone else's work would otherwise land without credit, preserve credit to its authors and named co-authors. Copy known identities exactly, use the repository's accepted attribution form, and name the contributors in the body when there is no accepted trailer form or their email is unknown. Never guess an email.

5. **Commit exact paths** — just before committing each group, recheck `jj status`, the working-copy and bookmark targets, and the selected diff, especially if anything may have changed. Use exact `file:` filesets, properly quoted for JJ and the shell, including deleted paths. Pass the complete description as one message argument with its line breaks intact:

   ```sh
   jj commit -m "<message composed from the standards below>" -- 'file:src/example.py' 'file:src/other.py'
   ```

   Always supply the nonempty path list. `jj commit` leaves selected changes in the described commit and moves the rest into the new working-copy change on top. Verify the completed commit and remaining diff. If the feature bookmark still points to its verified previous target, advance it to the exact new commit with `jj bookmark set <name> -r <verified-commit-id>`; if it already points there, do nothing. Stop if a target changed unexpectedly; do not force-move a bookmark. Repeat for the remaining groups without taking excluded changes.

6. **Confirm** — check `jj status`, the committed paths and descriptions, and the feature bookmark's final target. Report commit IDs and subjects, and disclose any remaining or excluded changes. If a commit succeeded but bookmark advancement failed, report the commit ID and blocker instead of retrying the commit.

## Description standards

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full [Go CommitMessage guide](https://go.dev/wiki/CommitMessage) and compare several recent **full descriptions**, including both subjects and bodies. Resolve the relevant history head from the actual task and repository, normally the verified parent of the work, and query it from the target workspace's absolute root. For example:

```sh
jj log --no-graph -r '::<verified-history-head> & ~root()' -n 10 -T 'description ++ "\n"'
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow explicit project and user instructions and the observed repository-local syntax over conflicting Go syntax. Apply compatible Go guidance to clarity, concision, and structure. If there is no history, use explicit project or user instructions and the Go guidance without claiming a repository precedent.

The following verbatim excerpts and example are Go source guidance, subordinate to the repository's pattern:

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
