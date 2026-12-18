---
name: ce-worktree
description: Set up an isolated Jujutsu workspace for fresh work or for an existing bookmark, pull request, tag, or revision. Reuse existing isolation when possible.
---

# Workspace Isolation

Keep the work off the primary checkout. Check for existing isolation first, then prefer the harness's supported colocated JJ workspace capability. Create directly with JJ only when the harness does not manage workspace creation and can use or adopt the result.

**Done when:** the caller is working in a verified isolated workspace and you have reported its absolute path, registered name, resolved base or target revision, and any relevant bookmark. If isolation could not be established, report the blocker.

## 1. Detect existing isolation

Discover the absolute workspace root with `jj workspace root`, then run repository commands from that root. Inspect JJ's workspace registrations and the harness's session/workspace metadata. For example:

```bash
(cd "$workspace_root" && jj workspace list)
(cd "$workspace_root" && jj workspace list -T 'if(current_workspace, name ++ "\n")')
(cd "$workspace_root" && jj git colocation status)
```

Identify the current workspace and the primary checkout from their registered roots and the harness context. A custom name or a single registration alone does not establish whether the current workspace is isolated. If the current workspace is already isolated, verify colocation and reuse it under its existing name and path, even if its name does not match the format for new workspaces. Do not nest, rename, recreate, or change its colocation to enforce the new-creation rules. Stop on ambiguous isolation or incompatible colocation.

For an explicit ref in an existing isolated workspace, verify the exact target as below. An empty `@` directly above the target is already aligned. If alignment is needed, only use `jj new "$verified_base"` from the isolated root after verifying that the workspace is clean, that its current work and files are preserved, and that the harness permits it. If the workspace is dirty, conflicted, or hosts another task, report the conflict and use the decision path below. If a different registered workspace already holds the requested task, report its name and path and confirm it can be reused or adopted safely before creating another.

## 2. Resolve the base and choose the new workspace identity

- **New work (default):** Start from the task's specified base or the repository's configured trunk. Verify the remote and default bookmark before refreshing that bookmark with `jj git fetch` from the absolute source root. Resolve the result to one exact commit ID. If refreshing fails or this is a local-only repository, use a local base only if it is confirmed to be the intended base, and report that it was not refreshed. Do not guess another ref.
- **Isolate an existing ref:** Resolve the specified bookmark, tag, or commit to one exact commit ID. For example, inspect it with `jj log -r 'exactly(<target-revset>, 1)' --no-graph -T 'commit_id ++ "\n"'` from the absolute source root. Use the verified commit ID for creation. Keep existing source and PR bookmarks unchanged.
- **Isolate a PR:** Read the PR's exact head commit, source repository and head branch using repository-scoped `gh`:
  ```bash
  (cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "$pr_number" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)
  ```
  If the head is missing locally, fetch the exact head branch with `jj git fetch` from a named remote verified to match the head repository, including for forks. If needed and authorized, configure a dedicated named remote for that exact repository without replacing any existing remote. Verify the fetched commit against the reported head before using it; if they differ, recheck the PR metadata and stop if the head cannot be resolved. Record the source remote and head bookmark for any later fix or publication workflow; workspace creation does not establish push authority.

For **new creation only**, capture the local date once (`date +%Y%m%d`). Derive a meaningful kebab-case slug from the task, PR, or revision. Normalize caller-supplied names by removing any existing leading date prefix, lowercasing the task words, replacing separators with single hyphens, and trimming leading or trailing hyphens. If no meaningful slug remains, derive one from the work. Use the one dated identity as the registered workspace name **and** destination basename, under the existing local `.tmp/` workspace parent (`.tmp/workspace/` when no parent has been established). Examples: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`.

Before creating, check `jj workspace list` from the source root and check each candidate absolute destination, including dangling symlinks. If either the name or path is occupied by unrelated state, try `-2`, `-3`, etc. Check that the chosen parent resolves inside the source root's ignored local `.tmp/` area; verify the ignore rule before creating, adding `.tmp/` to the source root's `.gitignore` if needed. Do not use timestamps, PIDs, or random IDs as name substitutes. Record the selected date, name, absolute destination, and verified base in the run handoff so retries and resumes reuse the same identity even across midnight. If creation may have succeeded partially, inspect the registration and path before retrying; do not overwrite, silently rename, or take ownership of ambiguous state.

## 3. Create and adopt

If the harness manages isolation, request its supported colocated JJ creation with the verified base, selected name, and absolute destination. Verify all three plus colocation. A generic worktree tool does not establish JJ support; check the tool's contract before invoking it. If the harness cannot honor JJ colocation, the verified base, the requested name, the destination, or its session adoption contract, report a compatibility blocker. Follow the harness's ownership and lifecycle rules; do not bypass them with shell creation.

When there is no harness workspace-management contract to bypass, create using JJ from the source workspace's absolute root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_owned_destination")
```

From the new absolute root, verify `jj workspace root`, the current registration and its exact name, colocation, and that the new working-copy change has the verified commit as its sole parent:

```bash
(cd "$absolute_owned_destination" && jj workspace root)
(cd "$absolute_owned_destination" && jj workspace list -T 'if(current_workspace, name ++ "\n")')
(cd "$absolute_owned_destination" && jj git colocation status)
(cd "$absolute_owned_destination" && jj log -r 'exactly(@-, 1)' --no-graph -T 'commit_id ++ "\n"')
```

Move the active OpenCode session to the verified root using its native session move capability when needed; setting the working directory of a shell command alone does not move a session. Run subsequent work from the verified root.

On creation, verification, adoption, or permission failure, preserve existing state and report the actual blocker. Do not continue in the original checkout or retry alternative locations automatically. Offer the choice to work in the current checkout or stop and resolve the blocker. Use the host's blocking question tool if available, discovering it only if the host lists it as unloaded; otherwise, or if the question call fails, present the options in chat and wait.

## 4. Retire only when authorized

Completion does not authorize deletion. Only retire a disposable, run-owned workspace with explicit user or workflow authorization and through the harness's supported lifecycle if the harness owns it. Stop workers, leave the target, and move any active harness session to a surviving workspace. Verify the exact registered name, absolute path and run ownership. Prove integration where required, preserve needed recovery references, and copy required evidence outside the target and read it back.

Before removal, inspect tracked changes and conflicts with `jj status` from the target's absolute root. Also inspect the on-disk tree for ignored or still-untracked files, comparing it with `jj file list` as needed. JJ removal snapshots working-copy state, but ignored and still-untracked files are outside that snapshot. Preserve any non-disposable content and stop when ownership, integration, contents, or references remain unclear.

For authorized JJ-owned removal, run from the surviving workspace's absolute root:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Recheck `jj workspace list` from the survivor and confirm the target directory has disappeared. A successful exit can still leave the directory behind. On failure or incomplete cleanup, retain remaining state and report the blocker; do not force-delete or use separate Git worktree cleanup. Use `jj workspace forget` only to unregister while intentionally keeping files. Handle bookmark deletion separately and preserve any best, archive, recovery, PR, or source references still needed.

Reference: [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).
