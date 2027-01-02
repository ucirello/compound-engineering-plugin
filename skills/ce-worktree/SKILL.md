---
name: ce-worktree
description: Detect existing JJ isolation, create a named colocated workspace for an authorized task, or safely retire a run-owned workspace.
---

Resolve the source's absolute root with `jj workspace root`. Inspect the current JJ workspace registration and the harness's isolation state before creating anything. Reuse suitable existing isolation under its verified existing name, even if the name is undated. Do not rename, recreate, or otherwise modify existing isolation to enforce naming or colocation. If it cannot meet the workflow's requirements, report the mismatch and use the caller's safe decision path.

When isolation is authorized and needed, resolve the exact base revision from task evidence and verify it with `jj log` in the source workspace. Keep any existing PR or source bookmark unchanged. Name new workspaces `YYYYMMDD-<meaningful-kebab-case-slug>`. Capture the local creation date once and derive the slug from the task, PR, or revision. Normalize a new caller-supplied name by stripping any existing date prefix before applying the captured date; reuse a previously selected dated name when resuming. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`.

Use the same dated identity for the JJ registration and the destination basename under the caller's existing local `.tmp/` parent. Verify that parent is ignored before writing there. Check both `jj workspace list` and filesystem destinations, including symlinks. Append `-2`, `-3`, and so on for collisions; never overwrite an existing path or registration. Keep the chosen name, verified base, and absolute path outside the target workspace for retries and resumes, even across midnight.

Use the harness's supported colocated JJ creation capability if the harness owns isolation. Request and verify the exact dated identity, base, and path, and follow the harness's adoption and lifecycle rules. If the harness cannot support a required property or adoption, report the compatibility blocker rather than creating a competing workspace. Otherwise, from the absolute source root, use:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$absolute_destination")
```

From the new workspace's absolute root, run `jj git colocation status`. Verify the registration, basename, and parent revision before adopting the workspace. Move any active harness session to it only using the supported session-move tool. Report the verified path, registration, and base to the caller.

## Retirement

Completion alone is not authorization to remove a workspace. Respect the harness's authority over any workspace it owns. Before authorized removal of run-owned isolation, stop workers, leave the target, and move active harness sessions to a surviving workspace. Verify the target registration's exact name, absolute path, and ownership. Prove integration when the caller requires it, preserve recovery references, and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and untracked and ignored contents. Removal snapshots working-copy state but cannot protect ignored or remaining untracked files; retain any workspace with unrelated, referenced, ambiguously owned, or non-disposable content.

From the surviving workspace's absolute root, run:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance; deletion failures can be warnings. If either check fails, retain remaining state and report the blocker. Do not force-delete the directory. Use `jj workspace forget` only for an explicitly intended unregister-only operation that preserves files. Bookmark cleanup is separate; keep all needed recovery, archive, and best-result references.

See the [JJ workspace CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and [Git command equivalents](https://docs.jj-vcs.dev/latest/git-command-table/).
