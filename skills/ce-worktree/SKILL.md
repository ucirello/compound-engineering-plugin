---
name: ce-worktree
description: Set up isolated Jujutsu workspaces for fresh work or an existing bookmark, tag, PR, or commit.
---

# Workspace Isolation

**Done when:** the caller is working in an isolated JJ workspace and knows its absolute path, registered name, and base or target commit (and relevant bookmark, if any), or has been told what blocks isolation.

Detect existing isolation first, then prefer a harness-native colocated JJ workspace tool. Use [native JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) only when the harness has no workspace primitive and can adopt the result. Run commands for each workspace from its absolute root.

## Step 0: Detect existing isolation

From the caller's current directory, use `jj workspace root` to locate the absolute root. From that root, use `jj workspace list -T 'if(current_workspace, name ++ "\n")'` to identify the current registration and `jj workspace list` to inspect the other registrations. Use `jj workspace root --name "$name"` to resolve a known registration's path. Compare the resolved paths with the caller's known primary checkout and the harness session's workspace metadata. Neither the workspace name alone nor the presence of multiple registrations proves that the current session is isolated. If JJ cannot identify the workspace or the existing isolation is uncertain, report a blocker before creating anything.

When already isolated, work in place under its existing name. Verify `jj git colocation status` in that workspace and report any unmet requirement through the decision path below. Do not rename, recreate, convert, or nest an existing workspace to enforce naming or colocation. For fresh work without an explicit base, preserve the session's verified base. For an explicit base or existing-ref request, resolve the exact commit in Step 1. If the working copy is already at that commit or is an empty change immediately on top of it, reuse it. Otherwise, switch in place with `jj new "$verified_base"` only after checking that the current change is empty, conflict-free, and has no work or description to preserve, and that switching will not disturb ignored or untracked files. If those checks fail, report the blocker. Report the reused workspace as in Step 3 and skip creation.

## Step 1: Resolve the base or target

- **Fresh work:** honor the caller's explicit base. Otherwise prefer the verified default bookmark on `origin`, or the corresponding local bookmark when no remote copy is available; use `main` if the default is unknown. A verified differently named remote or local-only trunk is valid. Refresh the chosen remote bookmark with `jj git fetch --remote "$remote" --branch "$bookmark"` when available. An unavailable remote refresh is non-fatal for fresh work if the verified local base is acceptable; report the fallback. If no suitable base can be verified, stop. A fresh workspace gives this task its own working-copy change. If a named branch is needed for publishing fresh work, create a separate unused JJ bookmark at the task change after verifying the workspace; do not move the base bookmark.
- **Existing bookmark, tag, or commit:** resolve the exact requested revision. Work from a new working-copy change on top of it. JJ workspaces need not claim exclusive checkout of a bookmark; leave any other workspace and the source bookmark alone.
- **PR:** verify the PR's head repository, head branch, and exact head commit. From the source workspace root, for example:

  ```bash
  (cd "$workspace_root" && GIT_DIR=$(jj git root) &&
    GIT_DIR="$GIT_DIR" gh pr view "$pr" --json number,url,headRepository,headRepositoryOwner,headRefName,headRefOid,isCrossRepository)
  ```

  If necessary, fetch the head branch with `jj git fetch --remote "$head_remote" --branch "$head_branch"` using a verified JJ remote for the **head** repository. For a fork, use a matching configured remote or, when authorized, add a distinct remote via `jj git remote add` with the verified fork URL. Never repoint a configured remote. Verify that the fetched remote bookmark resolves to the exact `headRefOid`; if the PR moved, refresh its metadata and reverify before proceeding. If the head is already available by exact commit ID, it can be used for isolation, but publishing still requires a verified writable head remote and branch. Preserve existing PR bookmarks and retain the verified head remote/branch mapping for the fix and push loop. If the exact head cannot be obtained, report it; do not substitute the PR base, a merge preview, or a similarly named branch.

Resolve the selected revision to one full commit ID with `jj log --no-graph -r "$revision" -T 'commit_id ++ "\n"'`. Use that ID as `verified_base` for creation and verification.

## Step 2: Choose one stable identity for new isolation

Capture the local date once with `date +%Y%m%d`. Use `YYYYMMDD-<meaningful-kebab-case-slug>` as both the registered name and the absolute destination's basename. Derive the slug from the task, PR, or revision: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`. Normalize a caller-supplied name to kebab case and avoid a second date prefix. If it already names a recorded selection for this run, keep that selection unchanged.

Verify that the source root's `.tmp/` is ignored and that the receipt and any fallback destination stay inside it. Check the effective ignore rules, including negations; an existing `.tmp` or `.tmp/` rule may already cover the directory. If needed, add `.tmp/` to the root `.gitignore` when authorized, preserving existing rules and edits; otherwise report the blocker.

For the shell path, use `$workspace_root/.tmp/worktrees/$name`. For a harness-managed path, use its supported layout and lifecycle with the same required basename. Check both `jj workspace list` and the destination path, including dangling symlinks. On an unrelated collision, try `-2`, `-3`, etc. Persist the selected name, absolute destination, and verified base in the run's receipt under the source root's ignored `.tmp/` before creating anything. Reuse the selection and its captured date on retries, resumes, and across midnight. If a preceding attempt left a registration or directory, reconcile it against the receipt and verify ownership before reuse; ambiguous or partial state is a blocker. If a concurrent creator takes the still-unused selection, verify it is an unrelated collision and record the next suffix before retrying. Never overwrite existing state or use clocks, PIDs, or random IDs for disambiguation. Keep temporary state and failure evidence under local ignored `.tmp/`.

## Step 3: Create, verify, and adopt the workspace

If the receipt identifies a workspace already created for this run, skip creation and verify and adopt it in step 3 below.

1. **Harness-native first.** Use the harness's supported colocated JJ workspace capability, requesting the selected name and verified base. Let the harness place, adopt, track, and clean up the workspace. A Git-only worktree tool, a tool that cannot honor the required name, or an unmet colocation requirement is a compatibility blocker. Do not bypass the harness's lifecycle.
2. **Native JJ shell path.** Only when there is no harness workspace primitive, existing isolation was ruled out, and the session can adopt the new location through a supported handoff:

   ```bash
   (cd "$workspace_root" &&
     jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
   ```

3. From the created workspace's absolute root, run `jj git colocation status` and require colocation. Verify that the registered name and root match the request and that the basename equals the registered name. Verify the initial working-copy change is based on the exact selected commit. Adopt the workspace through the harness's supported location/session handoff, and confirm subsequent work targets that root. A temporary shell `cd` is insufficient to move an active harness session. Report the absolute path, registered name, base commit, and any relevant bookmark.

**Decision path:** If creation, verification, or adoption fails, report the exact blocker. Do not silently work in the original checkout, try alternate paths after a permission denial, or bypass the harness. Offer the caller the choice to explicitly work in the current checkout or stop and resolve the blocker. In an interactive session, use the host's blocking question capability if available (load it through tool discovery if listed but unloaded); if absent or the call fails, present numbered options in chat and wait. In a non-interactive run, return the blocker to the caller.

## Retire a workspace

Retire only an authorized, disposable, run-owned workspace. For a harness-owned workspace, use the harness's lifecycle and verify its outcome; do not remove it behind the harness. Completion alone does not authorize removing a user's workspace.

Before removal, stop all workers in the target, leave its directory, and move any active harness session to a surviving workspace. From that survivor, verify the exact registered target name and absolute path with `jj workspace list` and `jj workspace root --name "$name"`, and compare them with the recorded ownership. Prove integration when the caller's workflow requires it. Inspect tracked changes and conflicts with `jj status` and `jj diff`, and inspect ignored and other untracked files separately: compare a filesystem inventory with `jj file list`, accounting for workspace metadata and without following symlinks. A removal snapshot does not preserve ignored or still-untracked files. Preserve needed recovery references and copy and read back required evidence outside the target directory. If ownership, integration, recovery, or disposability is uncertain, keep the workspace.

For an authorized JJ-owned workspace whose files should be deleted:

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$name")
```

From the survivor, verify the registration is gone **and** the exact target path no longer exists, including as a symlink. A successful exit can still include a directory-deletion warning. On failure or partial cleanup, retain remaining state and report the blocker; do not force-delete the directory or clean up colocated metadata separately. Use `jj workspace forget` only for an authorized unregister-only operation where the files should remain. Any bookmark deletion is a separate decision; preserve best, archive, recovery, and still-needed references.
