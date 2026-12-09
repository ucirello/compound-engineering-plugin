# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill, used on demand by `ce-work` and `ce-code-review`. Detect existing isolation first and reuse it under its verified existing name. Verify colocation from its absolute root with `jj git colocation status`; if the existing workspace does not meet the task's requirements, report the compatibility blocker without modifying it.

If you need to create a workspace and the harness manages isolation, request a colocated JJ workspace with the required name and verify both after creation. Use the harness's adoption and lifecycle tools. If it cannot provide the required workspace, report the blocker and use the skill's safe work-here-or-stop decision; do not bypass harness ownership.

Use it when changes need to stay out of the current workspace or when `ce-work` or `ce-code-review` offers isolation. Skip creation when a task bookmark in the current workspace is sufficient or a verified existing workspace already supplies the required isolation. The result reports the workspace path, registered name, and task or source bookmark when applicable.

## Example invocations

| Invocation | Base and example new workspace identity |
|---|---|
| `/ce-worktree for the account-notifications feature` | Verified trunk, `20261008-account-notifications` |
| `/ce-worktree isolate feature/account-notifications` | Exact verified bookmark, `20261008-account-notifications` |
| `/ce-worktree isolate PR 214` | Exact verified PR head, `20261008-pr-214` |
| `/ce-worktree isolate efcb657` | Exact verified revision, `20261008-review-efcb657` |

Leave existing PR and source bookmarks unchanged. Capture the local date once and use `YYYYMMDD-<meaningful-kebab-case-slug>` as both the new JJ workspace name and the destination directory basename. Normalize a caller-supplied name without double-prefixing. Check workspace registrations and destinations for collisions before creation, appending `-2`, `-3`, and so on as needed. Keep the selected identity across retries and resumes, even across midnight.

## Terminal creation

With no existing isolation or applicable harness-managed creation, verify the base and select an absolute owned destination under the source workspace's ignored `.tmp/` tree. From the absolute roots:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Verify the registered name and path and adopt the workspace in the active session using the harness's supported session move where available. Report creation, permission, or colocation failures before proceeding; do not silently continue without isolation.

For example, when an Orca-managed workspace already provides isolation, `/ce-worktree` reports its verified path and name and continues there. In a terminal without a harness workspace tool, a request to isolate login work instead verifies trunk, checks the local `.tmp/` destination and the name `20261008-login`, and uses the colocated creation and verification commands above.

## Cleanup

Remove a workspace only when authorized and after confirming its exact registered name, absolute path, and run ownership. Respect harness-owned cleanup. Stop workers, prove integration when required, preserve recovery references, and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, ignored files, and untracked files; a removal snapshot does not protect ignored or untracked content. Preserve unrelated, ambiguously owned, referenced, or non-disposable content.

Leave the target directory and move any active harness session to a surviving workspace before removing the target:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance. If either fails, preserve remaining state and report the blocker. Use `jj workspace forget` only to unregister while preserving files. Treat bookmark deletion separately and preserve recovery bookmarks and any references still needed.

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers workspace isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): describe changes in the isolated workspace without shipping
- [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace)
