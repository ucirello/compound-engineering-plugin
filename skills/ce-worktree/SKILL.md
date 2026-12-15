---
name: ce-worktree
description: Set up an isolated JJ workspace for fresh work or at an existing bookmark, PR head, tag, or commit. Use when starting isolated work or isolating an existing revision.
---

# Workspace Isolation

**Done when:** the caller is working in a verified isolated JJ workspace and has its absolute path, registered name, exact base commit, and relevant bookmark or PR routing information, or you have reported what blocked isolation.

Detect existing isolation first, then prefer a compatible harness-owned workspace. Use native JJ creation only when the harness does not own creation and the session can adopt the result. Never nest isolation or create a workspace the harness cannot use.

## 1. Detect existing isolation and resolve the base

Find the canonical absolute source root with `jj workspace root` and run subsequent JJ commands from the relevant absolute workspace root. Inspect `jj workspace list` (the `WorkspaceRef` template exposes `name()`, `current_workspace()`, and `root()`) and the harness session/workspace metadata. Identify the current registration and whether the current root is a linked or harness-owned task workspace. In a linked JJ workspace, `.jj/repo` points to the shared repository rather than containing it. Check it alongside the registration. A `.git` file, colocation, or the existence of other workspaces does not by itself prove the current workspace is isolated. If the relationship is unclear, resolve it before creating anything.

Choose the intended base only for a new workspace or to align existing isolation to an explicit target:

- **Fresh work (default):** use the project's verified trunk. Prefer the configured upstream default bookmark, or a verified local trunk (`main` when that is the local convention). If an upstream exists, try `jj git fetch --remote "$verified_remote" --branch "exact:$trunk"` before resolving its remote bookmark. An unavailable refresh is nonfatal when the corresponding local base can be verified; disclose that it was not refreshed. Never substitute a different branch for an explicit target.
- **Bookmark, tag, or commit:** resolve the caller's exact revision, including the intended remote when applicable. Require a single commit. Use `jj log --no-graph -r "$requested_revision" -T 'commit_id ++ "\n"'` from the source root and record the full ID as the verified base.
- **PR:** query the PR from the source root, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "$pr_number" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository,url)`. Verify the PR head repository, branch, and full commit ID. If the commit is missing locally, fetch the exact branch with `jj git fetch` from the matching head remote, which may be the fork rather than the base repository. Use or configure a verified remote only within the caller's authorization. Compare the resolved object to `headRefOid`; if the head moved, reverify the PR before choosing a base. If the exact head cannot be obtained, report the unresolved PR rather than using the base branch, merge commit, or another ref. Keep existing PR and source bookmarks intact. Record the head repository, branch, remote (if known), and commit for follow-up fixes; a dated workspace name is never a push destination. Verify push authority separately when publishing back to the PR is requested.

If already isolated, keep the verified existing workspace name and path, even if its name predates this convention. For fresh work, continue there as-is and report its actual base; the trunk selection and fetch above apply only to new creation. For an explicit target, an empty `@` directly above that commit is already aligned. If alignment is needed, use `jj new "$verified_base"` in the same isolated workspace only when the requested move is safe: inspect current changes, conflicts, and ignored/untracked content first, preserve existing work, and stop if alignment could disturb it. Do not move the source bookmark. Check colocation when required by the caller or harness; report incompatibility through the decision path below without renaming, recreating, or silently changing the existing workspace to enforce it.

If the requested target is already used by another workspace, report that workspace's path if verified. Reuse it only if the caller is authorized to work there and it meets the isolation requirement. JJ can create an independent working-copy change above the same commit when a separate workspace is needed; this does not require taking over or moving an existing bookmark.

## 2. Select and retain one creation identity

For a new workspace, capture the local creation date once (`date +%Y%m%d`). Derive a meaningful lowercase kebab-case slug from the task, PR number, or revision. Normalize a supplied name by removing any existing date prefix before applying the captured date, lowercasing the slug, and replacing separators or other non-alphanumeric runs with single hyphens. Trim leading and trailing hyphens; if no meaningful slug remains, derive it from the work. A recorded name for a resumed run is already the selected identity; do not normalize or redate it.

Use `YYYYMMDD-<meaningful-kebab-case-slug>` for both the JJ registered name and the destination basename. Preserve the caller's existing absolute, workspace-local `.tmp/` parent layout, or use `$workspace_root/.tmp/workspaces/` when no parent is set. Verify `.tmp/` is ignored and has no tracked content at the intended destination before creating anything there. If necessary, add the root `.tmp/` ignore rule without changing unrelated entries. Verify the parent resolves inside the source workspace's `.tmp/` and do not follow a symlink out of it.

Check both `jj workspace list` and the actual destination (including dangling symlinks). On a collision with existing state, select `-2`, then `-3`, and so on, checking both again. No timestamps beyond the date, PIDs, or random identifiers. Record the chosen name, absolute destination, verified base, and run ownership under the source workspace's ignored `.tmp/` before attempting creation. On retry or resume, reconcile the registration and filesystem with that record first: reuse a verified matching workspace, retry the same name if neither exists, and stop on partial or ambiguously owned state. Only select a new suffix if an independently verified collision prevents creation; never overwrite or delete the colliding state.

| Request | Selected identity on 2026-10-08 |
| --- | --- |
| Fresh work: fix email validation | `20261008-fix-email-validation` |
| Isolate PR 214 | `20261008-pr-214` |
| Review revision `efcb657` | `20261008-review-efcb657` |
| Caller supplies `20261008-Fix Email Validation` | `20261008-fix-email-validation` |
| The PR name or directory is already taken | `20261008-pr-214-2`, then `20261008-pr-214-3` if needed |
| Resume that run the next morning | Keep `20261008-pr-214-3` and its recorded destination |

## 3. Create, verify, and adopt

1. **Harness-owned creation:** Use the host's supported colocated JJ workspace capability if it owns workspace creation. Request the recorded name and destination and the verified base. A generic worktree tool is insufficient unless it supports JJ colocation, the required identity and placement, and session adoption. Unsupported naming or colocation, an authorization failure, or a mismatched result is a blocker. Respect the harness lifecycle; do not create a second workspace behind it or try a different path to circumvent a denial.
2. **Native JJ creation:** When no harness-owned creation applies and the session can use the result, run from the source root:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$absolute_destination")
   ```

3. **Verify either result:** From the created workspace's absolute root, run `jj workspace root`, `jj workspace list`, `jj git colocation status`, and `jj log --no-graph -r '@-' -T 'commit_id ++ "\n"'`. Confirm the canonical root, exact registration, colocated status, and new working-copy parent match the recorded destination, name, and base. Do not treat a successful status command as proof unless its output confirms colocation.
4. **Adopt:** If the harness has not already switched, use its supported session-move capability (in OpenCode, `opencode.session.move` with the verified absolute `directory`). Wait for the move to take effect before destination-dependent calls and verify subsequent tools resolve the same workspace root. In a plain terminal, change into the verified root. A shell-only `cd` does not adopt an active harness session. Report the path, workspace name, base, and relevant bookmark/PR routing.

If creation, verification, permission, or adoption fails, report the specific blocker and any state already created. Do not continue in the source checkout without the caller's explicit decision. If there is a suitable blocking question capability, use it to offer working in place or stopping to resolve the problem. If none is available or the actual question call fails, present the options in chat and wait.

## Authorized retirement

Completion does not authorize deletion. Confirm the run owns the exact registered name and canonical path, removal is authorized, and any harness-owned workspace is handled through its supported lifecycle. If that lifecycle cannot honor JJ-owned removal and the checks below, stop and report the blocker.

Stop workers and leave the target; move active harness sessions to a surviving workspace and verify the move. Prove integration when required. Inspect `jj status` and the working-copy diff from the target root, and compare an on-disk inventory (including hidden files) against `jj file list` to check for ignored and other untracked content. Resolve conflicts and preserve any work that must survive; a removal snapshot does not preserve ignored or left-untracked files. Keep recovery references and copy any required evidence outside the target into the surviving workspace's ignored `.tmp/` or its authorized final location; read the copies back before removing the target. Do not remove ambiguous, unrelated, still-referenced, or non-disposable state.

From the surviving workspace's absolute root, use JJ-owned removal:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
(cd "$surviving_workspace_root" && jj workspace list)
```

Verify both deregistration and that the exact target directory disappeared, even if removal exited successfully. If either check fails, preserve what remains and report the blocker; never force-delete or use another removal mechanism. Use `jj workspace forget` only for unregistering while intentionally preserving files. Handle bookmark deletion separately and preserve any best, archive, or recovery bookmarks still needed.

See [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace), [JJ for Git experts](https://docs.jj-vcs.dev/latest/git-experts/), and the [Git-to-JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/).
