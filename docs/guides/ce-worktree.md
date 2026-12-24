# `ce-worktree`

> Put the work in an isolated colocated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill. Detect existing isolation first, prefer the harness's supported colocated JJ workspace capability, and otherwise create a colocated workspace directly with JJ. Never nest a workspace or create one the harness cannot see.

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation or creates a colocated JJ workspace under the source workspace's local `.tmp/` area |
| When to use it | Starting isolated work, or preparing an isolated workspace for a review |
| What it produces | The existing or new workspace's absolute path and registered name, or a blocker |
| Skip when | The work can safely proceed in the current checkout |

## Example invocations

Empty input or a work description means **new work**. `isolate` plus a ref means **attach**. When already isolated, work in place under the existing verified name; do not rename or recreate the workspace merely for naming or colocation.

```text
/ce-worktree for the email validation fix
/ce-worktree isolate feature/account-notifications
/ce-worktree isolate PR 214
/ce-worktree isolate efcb657
```

For a newly created workspace, use one `YYYYMMDD-<meaningful-kebab-case-slug>` identity for the registered name and destination basename under the source workspace's `.tmp/workspace/`. Capture the local creation date once. Derive the slug from the task, PR, or revision (for example, `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`). Normalize a caller-supplied name without double-prefixing it. Check both registered names and destination paths for collisions; add `-2`, `-3`, and so on without overwriting anything. Keep the selected identity across retries, resumes, and midnight. Existing PR and source bookmarks retain their names.

## Workspace setup

1. **Detect existing isolation.** Verify the current absolute workspace root and registered identity using `jj workspace root` and `jj workspace list` and check the harness's session state. If already isolated, report that workspace and reuse it if it satisfies the requested work. Report incompatible existing isolation through the skill's safe decision path.
2. **Prefer the harness tool.** Request a colocated JJ workspace with the selected identity using the harness's supported capability. Verify the result, and respect harness ownership and lifecycle. If it cannot create a named colocated JJ workspace as required, report the blocker rather than bypassing the harness.
3. **Native JJ creation.** Use this route only when the harness has no creation capability and can adopt the resulting JJ workspace. Verify the intended base: the repository's trunk for fresh work, or the exact requested bookmark, tag, revision, or PR head for attach mode. For repository-scoped `gh`, use `GIT_DIR=$(jj git root)` in the matching workspace. Ensure the absolute destination's local `.tmp/` parent is ignored, then create and verify:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$destination")
   (cd "$destination" && jj git colocation status)
   ```

   Adopt the workspace using the harness's supported session move when needed. If setup or verification fails, report it and use the skill's existing decision path before proceeding in the current checkout.

## Chain Position

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-worktree     ->  /ce-code-review (prepare isolation before reviewing a PR)
```

## Cleanup

Retire only a disposable run-owned workspace with the required authorization. Stop workers, leave the target, and move any active harness session to a surviving workspace. Respect the lifecycle of harness-owned or user workspaces. Verify the exact registered name, absolute path, and ownership. Prove integration when required, preserve recovery refs, and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked content; JJ snapshots the working copy before removal, but that snapshot does not protect ignored files or files left untracked. Stop if content is still needed or ownership is ambiguous.

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration with `jj workspace list` from the surviving root and disappearance of the target directory. A successful exit can still leave files. On incomplete removal, retain remaining state and report the blocker. Use `jj workspace forget` only to unregister a workspace while preserving files. Bookmark deletion is separate; retain best, archive, recovery, and other still-needed refs.

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): review changes in the selected workspace
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
