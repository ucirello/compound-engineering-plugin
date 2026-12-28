# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the isolation skill. It detects existing isolation first, then prefers the harness's supported colocated JJ workspace capability. Where there is no harness workspace capability, use native [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Avoid nested workspaces and adopt newly created workspaces through the harness's supported session move when available.

Use it when work needs to stay off the current checkout, or when `ce-work` or `ce-code-review` offers isolation. Skip it when a single task fits in the current workspace.

## Example invocations

```text
/ce-worktree for the account-notifications feature
/ce-worktree
/ce-worktree isolate feature/account-notifications
/ce-worktree isolate PR 214
/ce-worktree isolate efcb657
```

Empty or a work description means new work; `isolate` plus a ref means attach. For an already isolated workspace, report its verified name and absolute path and work in place. In attach mode verify the requested ref before changing the working-copy revision. Verify colocation from that workspace's absolute root with `jj git colocation status`. Reuse the existing name even if it does not match the new naming convention; if colocation is unmet, report the compatibility blocker rather than altering the existing workspace.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

## Creating a workspace

1. From the source workspace's absolute root, use `jj workspace root` and `jj workspace list` to check the current registration against the harness's workspace record and the `.jj/repo` layout. A linked workspace has a `.jj/repo` pointer file; the primary workspace has a directory there. Resolve the exact base: the verified trunk for new work, or the verified bookmark, tag, commit, or PR head for attach. Keep existing PR/source bookmarks unchanged. For repository-scoped `gh`, use `GIT_DIR=$(jj git root)` from that absolute root.
2. Capture the local creation date once. Choose `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR, or revision, for example `20261008-account-notifications`, `20261008-pr-214`, or `20261008-review-efcb657`. Normalize caller-supplied names without double-prefixing. Use the same name as the absolute destination's basename under the existing ignored local `.tmp/` workspace parent. Check both registrations and destination paths; append `-2`, `-3`, etc. on collision. Preserve the chosen identity across retries, resumes, and midnight.
3. If the harness provides isolation, request that exact name and colocation through its supported interface; verify the result without bypassing its ownership or lifecycle. Unsupported naming or colocation is a compatibility blocker. Otherwise run:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$destination")
   (cd "$destination" && jj git colocation status)
   ```

   Verify the registered name and absolute path. Report permission or creation failures and stop for the existing work-here-or-stop decision; do not silently continue in the current checkout.

## Retiring a workspace

Use the harness's supported lifecycle when it owns the workspace. For an authorized run-owned cleanup, stop workers, confirm the exact registered name and absolute path, prove integration when required, preserve recovery references, and copy required evidence outside the target and read it back. Inspect tracked changes, conflicts, and ignored or untracked content. The working-copy snapshot does not protect ignored or otherwise untracked files. Leave the target and move any active harness session to a surviving workspace before running:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_name")
```

Verify both deregistration and disappearance of the destination directory. A successful exit can still leave a directory behind. On failure or incomplete cleanup, retain remaining state and report the blocker. Never remove unrelated, ambiguously owned, still-referenced, or non-disposable content. Use `jj workspace forget` only when unregistering while keeping the files. Bookmark deletion is separate; retain any best, archive, recovery, or otherwise needed bookmarks.

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
