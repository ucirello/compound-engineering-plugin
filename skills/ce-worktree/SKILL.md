---
name: ce-worktree
description: Create or reuse an isolated colocated Jujutsu workspace for fresh work or for a verified bookmark, PR, tag, or commit.
---

# Workspace Isolation

Isolate the work without disturbing the user's primary workspace. Detect existing isolation first, then prefer the harness's supported colocated JJ workspace capability. Use [native JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) when no harness owns creation and the session can use the result.

**Done when:** the session can work in the verified isolated workspace, and the caller has its registered name, absolute path, verified base or target revision, and lifecycle owner. Otherwise, report the blocker.

## Step 0: Detect existing isolation

Use `jj workspace root` to discover the current workspace, then run all JJ commands from the relevant **absolute** workspace root:

```bash
(cd "$workspace_root" && jj workspace list --ignore-working-copy)
(cd "$workspace_root" && jj git colocation status --ignore-working-copy)
```

Match the current root and registered workspace identity against the harness's workspace/session metadata or the caller's verified isolation record. Confirm it is separate from the primary workspace and belongs to the intended repository. A registration or a colocated repository alone does not establish isolation. If the harness claims isolation but JJ identity, colocation, or session ownership cannot be verified, report a blocker.

Reuse verified colocated isolation in place under its existing name. Do not nest, rename, recreate, or convert an existing workspace to satisfy new-creation requirements. When the caller requests a named target, verify the existing workspace already matches it (an empty `@` directly above the target also matches). If it does not match, report the actual workspace and target mismatch for the caller's decision; do not silently switch an existing working copy. If matching isolation exists elsewhere, report its path and owner and adopt it only if authorized and supported by the harness; do not duplicate or take over someone else's workspace.

## Step 1: Verify the base and choose one new workspace identity

- **Fresh work:** use the explicit base, otherwise the repository's verified trunk. If the default remote branch is known, refresh that branch with `jj git fetch --remote <remote> --branch <branch>` when appropriate and without moving an existing local source bookmark. A missing remote or failed refresh is nonfatal if there is a verified local equivalent and freshness is not required; report which base was used.
- **Bookmark, tag, or commit:** resolve the requested ref to one exact commit in the intended repository. Do not move or repurpose the source bookmark. A new JJ workspace has its own working-copy change above that commit; the source bookmark does not need to be checked out, duplicated, or moved.
- **PR:** use repository-scoped `gh` to verify the head repository, branch, and exact commit, including for forks. For example:

  ```bash
  (cd "$workspace_root" &&
    GIT_DIR=$(jj git root) && export GIT_DIR &&
    gh pr view "$pr_number" \
      --json headRepository,headRepositoryOwner,headRefName,headRefOid)
  ```

  If the exact commit is missing locally, fetch the branch from the verified head repository with `jj git fetch` using a named remote for that repository. Preserve existing local source and PR bookmarks: use an untracked transport remote if refreshing a tracked bookmark would move it. Do not substitute the base repository's same-named branch for a fork head. Read back the fetched commit ID and require a match with the PR head; stop if the repository, transport, or head cannot be verified. Preserve the verified head repository, branch and commit in the handoff for later publishing; creating isolation does not authorize a push or change its destination.

For **new** isolation, capture the local date once (`date +%Y%m%d`) and persist it with the chosen name, verified base, and destination in the caller's run record outside the target workspace, under the source workspace's ignored `.tmp/`. Normalize a caller-supplied name once: strip any existing date prefix before applying the stored date, lowercase the slug, convert separators to hyphens, and trim repeated or edge hyphens. A persisted name from this run is already normalized. Otherwise derive a meaningful slug from the task, PR or revision. For example:

| Input | New workspace name |
| --- | --- |
| Fix email validation | `20261008-fix-email-validation` |
| PR 214 | `20261008-pr-214` |
| Review revision `efcb657` | `20261008-review-efcb657` |
| Caller name `20261008-Review/API` | `20261008-review-api` |

Use exactly that name for the JJ registration and the basename of the absolute destination. Keep the repository-local `.tmp/` workspace parent layout and check that the parent is ignored before creating files there. Do not change tracked ignore rules silently. Check both workspace registrations and the filesystem (including dangling symlinks) for collisions. For a new allocation, append `-2`, `-3`, etc. until both name and destination are free; never overwrite state or invent a timestamp, PID, or random name. Persist the selection before creation. On retry or resume, even after midnight, reconcile the same name and path with the run record: reuse only a verified result owned by this run; stop on partial or ambiguous state.

## Step 2: Create, verify, and adopt

If the harness owns workspace creation, use its supported mechanism for `jj workspace add --colocate` and request the exact dated name, absolute destination, and verified base. Preserve the harness's lifecycle authority. If it cannot honor the naming, placement, colocation, or session adoption contract, report a compatibility blocker rather than bypassing the harness.

When the harness does not own creation, create using JJ and verify from the new root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

In either route, verify the registered name, resolved absolute workspace root and matching basename, colocation, and that the new `@` is based on the exact verified revision. Adopt the destination through the harness's supported session move mechanism if needed, and verify the session and subsequent tools actually use that workspace. When no harness manages the session, explicitly use the new absolute root for subsequent commands. Report the adopted workspace, its base and its lifecycle owner.

If creation, verification, or adoption hits a compatibility, sandbox, or permission blocker, report it and stop work. Ask through the available blocking question tool whether to work in the current workspace or stop to resolve the blocker; if no such tool is available or it errors, present the options in chat and wait. Do not proceed in the current workspace without authorization, retry at an alternate location automatically, or bypass a denial. If the user authorizes using the current workspace, preserve unrelated work and confirm any necessary target switch before changing it.

## Retire a workspace only when authorized

1. Retire only a disposable workspace owned by this run. Defer harness-owned retirement to the harness's supported JJ lifecycle. Confirm the exact registered name, resolved absolute path, and recorded owner; stop on ambiguity or if anything still needs the workspace. Completion alone is not authorization.
2. Stop its workers and prove integration when the workflow requires it. Preserve recovery references and copy required evidence outside the target directory, then read it back. Inspect tracked changes and conflicts with JJ, and inspect the filesystem for ignored and untracked content as well. A removal snapshot does not protect ignored files or files left untracked. Preserve any non-disposable content and stop if its disposition is uncertain.
3. Leave the target and move active harness sessions to a surviving workspace. From that surviving workspace's absolute root, recheck the registration and use JJ-owned removal:

   ```bash
   (cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
   ```

4. Independently verify that `jj workspace list` from the surviving root no longer contains the exact registration and that the target directory has disappeared. Exit status alone is insufficient: deletion failures can be warnings. If either check fails, retain remaining state and report the blocker; do not force-delete the directory or use a separate colocation cleanup.

Use `jj workspace forget` only for authorized unregister-only operations that preserve the working-copy files. Bookmark deletion is separate; preserve source, PR, best, archive, and recovery bookmarks and any references still needed.
