---
name: ce-commit
description: Commit local changes with Jujutsu and a repository-appropriate message. Use when the user asks to commit or save working-copy changes.
---

# Jujutsu Commit

Create local commits from the current working-copy change. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit fileset and a message that states the outcome, and `jj status` confirms those changes are no longer pending. **Stop when:** there is no eligible work to commit.

## Context

Resolve the absolute target workspace root with `jj workspace root` from the absolute target directory. Run every subsequent JJ command with the shell tool's working directory set to that root. If JJ cannot resolve the workspace, report the blocker. Use the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) for command details.

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot pending changes, including newly tracked files, and check for conflicts |
| `jj diff` | Inspect the working-copy change and group the intended paths |
| `jj log --no-graph -r '@ \| parents(@)'` | Identify the working-copy change and its actual ancestry |
| `jj bookmark list --all-remotes` | Identify existing task bookmarks and distinguish them from base/default bookmarks |

Treat this as a snapshot. Recheck status, selected files, and any task bookmark before mutation if anything may have changed.

Use repository guidance and the bookmark information to identify the default when needed. For a GitHub repository, verify it with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')`. Compare the returned bare name with the local bookmark name. Protect conventional default names such as `main` and `master` if the default is unknown. If an existing bookmark's role is ambiguous, leave it in place.

## Compose the message

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and read several full recent commit descriptions (subjects and bodies) from the target workspace's absolute root. Use the verified task history head: ordinarily the parent of the initial working-copy change; for a merge, use its verified relevant parents. Resolve the anchor to its exact revision(s) and sample their ancestry with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'` (use `::(<verified-parent-1> | <verified-parent-2>)` for multiple parents). Exclude the JJ root placeholder and empty descriptions when comparing patterns. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and history always wins. Apply compatible Go guidance to brevity, clarity, motivation, structure, and issue references. With no history, use explicit project/user instructions and compatible Go guidance without inventing precedent. If history inspection fails, resolve or report the failure; do not assume history is absent.

**Go Wiki source guidance** (illustrative; the repository's syntax takes precedence):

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

## Workflow

1. **Check scope** — report and stop if `jj status` and `jj diff` show no eligible changes. Check for working-copy conflicts before committing; report unresolved conflicts affecting the intended work. Honor `exclude:<paths>` and leave unrelated work pending. Report any exclusions.
2. **Choose the task bookmark** — reuse a verified local feature bookmark at `@` or its relevant parent. Otherwise derive a fresh feature bookmark name from the work, choosing a non-conflicting suffix if needed. Do not move the default or an unrelated bookmark. If the default or an unrelated bookmark already points directly at the dirty `@`, stop and report the conflict in ownership before rewriting it.
3. **Group** — when files clearly split into distinct concerns, use separate file-level commits (two or three at most); otherwise use one. Make no partial-file split.
4. **Compose** — use the standards above. State the outcome, and include motivation or trade-offs when they are not obvious. Include a known, unambiguous plan implementation unit ID when the commit belongs to that one unit; do not hunt for a plan. Credit people whose work is being carried without their original authorship, including people credited by the source commits or patch. Follow repository syntax for that credit; use only recorded identities and never guess an email.
5. **Commit named paths only** — use the exact workspace-relative paths for the group, including both sides of an in-scope rename. Pass the complete message as one literal argument. Never omit the filesets: otherwise `jj commit` takes all changes. For example:

   ```sh
   jj commit -m '<message composed from the standards above>' -- 'file:"src/example.py"' 'file:"tests/example.py"'
   ```

   Use JJ `file:` filesets with appropriately escaped string literals for exact file matches. `jj commit` leaves unselected changes on the new `@`. After each commit, verify the resulting committed revision (`@-`) and inspect the remaining working-copy changes before starting another group.
6. **Confirm and bookmark** — create the fresh task bookmark with `jj bookmark create <task-name> -r <verified-final-commit>`, or advance the verified existing task bookmark with `jj bookmark move <task-name> --to <verified-final-commit>` if it is still at a verified ancestor. Do not force a move. Run `jj status` and verify the bookmark and committed files. Report commit IDs and subjects, with any excluded or otherwise pending work.
