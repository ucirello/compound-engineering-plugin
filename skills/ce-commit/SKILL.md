---
name: ce-commit
description: Create a local Jujutsu commit with a clear, repo-appropriate message. Use when the user asks to commit or save working-copy changes.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, and `jj status` confirms those changes have left the working copy. Unrelated or excluded edits may remain. **Stop when:** there is nothing in scope to commit.

## Context

Resolve the target's absolute root with `jj workspace root`. Run every subsequent command from that root by setting the shell tool's working directory or using `(cd "$workspace_root" && jj ...)`. If there is no JJ workspace, stop.

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot and inspect working-copy changes, including newly tracked files, and check for conflicts. |
| `jj diff -r @` | Read the pending changes and identify whole-file groups. |
| `jj log --no-graph -r '@ \| @-'` | Identify the working-copy change and its parent(s). |
| `jj bookmark list -r '@ \| @-'` | Find local bookmarks at those revisions. |
| `jj log --no-graph -r 'trunk()'` | Identify the configured or inferred trunk before selecting a feature bookmark. |

Use `@-` as the ordinary history head for a commit of `@`. Verify its full commit ID with `jj log --no-graph -r '@-' -T 'commit_id ++ "\n"'`. If there are multiple parents, verify each parent's ID and inspect their combined ancestor history. If the task identifies a different history head for commit conventions, verify that it belongs to the intended line of work before sampling it.

## Message

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and inspect several recent **complete descriptions**, including subjects and bodies, from the verified history head. For a single head, set `history_head` to its verified full commit ID:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::($history_head) ~ root()" -n 10 -T 'description ++ "\n"')
```

For multiple parents, use a union of their verified commit IDs inside the parentheses. Compare prefixes or package names, case, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository syntax established by project instructions and history wins wherever it differs from Go's. Apply compatible Go guidance to clarity and structure. If there is no commit history, use explicit project and user instructions and compatible Go guidance without assuming a local precedent.

**Go source guidance** (illustrative, subordinate to repository standards):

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

Name the outcome in the subject. Explain motivation or trade-offs when the subject alone doesn't convey them. Include the Implementation Unit ID using local syntax when the caller, conversation, or plan already in hand ties the commit to one unit. Omit it when unclear or shared across units; don't hunt for a plan. When incorporating someone's work that otherwise would not land under their name, credit the original authors and coauthors. Copy recorded identities exactly when local standards use authorship trailers; if a trailer doesn't fit local standards or an email isn't recorded, credit the person by name in the description. Never guess an email.

## Workflow

1. **Check scope.** If `jj status` shows no working-copy changes, stop. Report snapshot warnings or in-scope files JJ could not track rather than claiming the working copy is clean. Honor `exclude:<paths>` and any caller-supplied file scope; report paths left out. If nothing remains in scope, stop. Resolve which paths belong to the requested work before making changes; stop if conflicts or unclear ownership prevent a safe selection.
2. **Select a feature bookmark.** Reuse an unambiguous local feature bookmark at `@` or on its parent tip. Use `trunk()` and the verified default bookmark name, when known, to avoid using the default as a feature bookmark. If necessary, look up the default branch with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')` in a workspace with the relevant GitHub remote. If neither identifies the default, treat existing `main` and `master` bookmarks as default candidates. Stop if committing would rewrite a default bookmark's target (for example, the default bookmark is already on `@`). Otherwise, if there is no verified feature bookmark, pick a meaningful non-conflicting name before committing and check it against `jj bookmark list --all-remotes`. Create it after the first successful commit at the verified resulting revision, so it never starts out marking excluded edits.
3. **Group and compose.** Split clearly distinct concerns into two or three commits at whole-file boundaries; when ambiguous, use one. Preserve both endpoints of an in-scope rename or move. If scoping would separate an owned path from an excluded endpoint, leave the move out and report it. Follow the Message instructions for each group.
4. **Commit named paths only.** Before each commit, recheck `jj status`, `jj diff -r @`, and the relevant bookmark targets. If the work changed since inspection, verify the scope again. Use explicit root-relative file arguments (one exact `file:"path"` fileset per file, with paths escaped as JJ string literals), never a broad selector or a bare `jj commit`. Pass the complete message as one literal argument; preserve embedded newlines and special characters.

   ```bash
   (cd "$workspace_root" && jj commit -m "$message" -- "$first_fileset" "$second_fileset")
   ```

   JJ describes the selected changes and moves remaining edits to the new working-copy change. For a single-file group, pass only one path argument. Preview the exact filesets with `jj diff -r @ --summary -- <filesets>` from the same root and compare against the planned file list before committing.
5. **Verify and bookmark.** After each commit, verify the new `@-` commit ID, full description, and file list (`jj log --no-graph -r '@-' -T 'commit_id ++ "\n" ++ description'` and `jj diff -r @- --summary`). Confirm the remainder with `jj status`. Create the chosen feature bookmark with `jj bookmark create <name> -r <verified-commit-id>` if needed. Move an existing feature bookmark with `jj bookmark move "exact:$bookmark" --from "$verified_current_target" --to "$verified_commit_id"` only when it isn't already on the commit and the move is a verified fast-forward. Re-read the bookmark before moving it: a bookmark previously on `@` may already follow the finalized change. Stop and report any unexpected target or failure rather than force-moving a bookmark or recommitting the same paths. After the final group, verify the feature bookmark's target and report commit IDs, subjects, and any remaining working-copy changes.
