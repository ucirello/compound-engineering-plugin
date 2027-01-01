---
name: ce-worktree
description: Create, adopt, or safely retire an isolated colocated Jujutsu workspace at an exact verified revision.
---

# Jujutsu Workspace

Run JJ commands from the relevant workspace's absolute root. Use the [JJ workspace CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) for native operations; never invoke Git directly. For repository-scoped GitHub CLI calls, use `(cd "$workspace_root" && export GIT_DIR=$(jj git root) && gh ...)`.

## Detect isolation and resolve the base

Identify the active workspace and its registration before creating anything. If suitable isolation already exists, reuse its verified name, root, and revision. Never rename, recreate, or modify an existing workspace to enforce a new naming or colocation requirement. If it is incompatible with the requested work, report the actual missing capability and use the calling workflow's safe decision path.

Resolve the requested task, PR, or revision to an exact base commit. For PRs, verify the head repository, bookmark or remote branch, remote, and commit. Keep existing PR and source bookmarks unchanged. Stop on an ambiguous base or missing authority instead of guessing or switching a user's checkout.

## Name and create a new workspace

Capture the local creation date once (`date +%Y%m%d`). Derive a meaningful lowercase kebab-case slug from the task, PR, or revision, or normalize the caller-supplied name. Recognize a supplied date prefix instead of treating it as part of the slug: use the captured creation date for a fresh allocation, and preserve the recorded full identity on retry or resume, even after midnight. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`.

Use the complete dated identity as both the JJ workspace name and the destination directory basename. Keep the caller's absolute workspace-local `.tmp/` parent layout or use `<workspace-root>/.tmp/workspaces/`. Verify the parent resolves inside the owned local `.tmp/` before creating anything. Check both `jj workspace list` and the destination path, including symbolic links. For a distinct allocation, try `-2`, `-3`, and so on until both are free. Record the selected name, absolute destination, verified base, and ownership before creation. On retry, inspect that exact registration and destination first; reuse a verified receipt or report ambiguous partial creation.

If an active harness provides workspace isolation, request its supported colocated JJ capability with the exact base and selected name. Verify the resulting registration, directory basename, parent revision, and colocation from the destination. If the harness cannot honor the required naming or colocation, report the compatibility blocker. Do not bypass its ownership or permission checks.

When the calling workflow owns creation, run:

```sh
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify the workspace registration and compare its `@-` to the recorded base before edits. If the harness supports adoption, move the active session through its supported session-move tool and verify the new session directory. Otherwise use explicit absolute working directories as allowed by the caller. Return the name, root, base, and ownership.

## Retire an authorized run-owned workspace

Stop its workers and leave the workspace; move any active harness session to a surviving workspace before removing files. Respect the harness's lifecycle authority. Verify the exact registered name, absolute path, and run ownership. Confirm integration when the calling workflow requires it, preserve best/archive/recovery bookmarks, and copy and read back required evidence outside the target before removal.

Inspect tracked changes and conflicts, plus ignored and untracked contents on disk. Removal snapshots working-copy state, but ignored and untracked data may not be in that snapshot. If ownership, authorization, integration, recovery, or disposability cannot be proved, leave the workspace in place and report the blocker.

```sh
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration with `jj workspace list` and disappearance of the exact directory path, including any symbolic link. If either check fails, retain remaining state and report incomplete cleanup. Use `jj workspace forget` only for intentional unregister-only cleanup that preserves files. Bookmark deletion is separate and requires its own authorization and reference checks.
