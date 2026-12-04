---
name: ce-worktree
description: Set up isolated Jujutsu workspaces — start fresh work from trunk, or work at an existing bookmark, tag, PR head, or commit. Use when starting isolated work or isolating an existing ref.
---

# Worktree Isolation

Ensure the current work happens in an isolated JJ workspace without disturbing the user's primary checkout. A coding harness may have already created one at session start.

**Done when:** the caller is working in a verified isolated workspace, and its absolute path, registered name, and base commit or source bookmark/PR have been reported, or a blocker has been reported instead.

**Order:** detect existing isolation → prefer the harness's supported colocated JJ capability → use explicit JJ creation only where the harness permits manual creation and adoption. Use [JJ's workspace and colocation documentation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) for native commands.

**New work (default)** starts from the verified trunk base when creating a workspace. **Isolate an existing ref** starts from the exact requested bookmark, tag, PR head, or commit. JJ workspaces have separate working-copy changes but share bookmarks. If the requested bookmark is actively being worked on elsewhere, report its workspace path before starting concurrent work. Use that workspace with the caller's agreement, or, if a clean separate workspace is needed, start an independent change at the verified commit without moving the shared bookmark.

## Step 0: Detect existing isolation

Discover the current root with `jj workspace root`, resolve it to an absolute path, then run all subsequent JJ commands from the absolute root of the workspace they target:

```bash
current_name=$(cd "$workspace_root" && jj workspace list -T 'if(current_workspace, name ++ "\n", "")')
(cd "$workspace_root" && jj workspace root --name "$current_name")
(cd "$workspace_root" && jj git colocation status)
```

Verify the registered name and canonical path against the harness's isolation metadata, if available. A linked JJ workspace points to a shared repository store (its `.jj/repo` is a pointer file); the primary JJ workspace contains the store. The existence of multiple registrations, the directory basename, or the name `default` alone does not identify the primary checkout. A separate harness-owned JJ checkout may also already be isolated; respect the harness's verified ownership record. If JJ registration or isolation is ambiguous, use the blocker path.

- **Already isolated:** keep the current path and registered name even if they predate the naming rule below. Verify that `jj git colocation status` explicitly reports the workspace is colocated. If required compatibility is missing, report it through the blocker path; do not rename, recreate, or convert an existing workspace. In new-work mode, report the current workspace and work in place. In existing-ref mode, resolve the exact revision below. If `@` is that revision, or an empty change with that revision as its sole parent, stay in place. Otherwise, after checking tracked changes, conflicts, and ignored/untracked files for unrelated work or overwrite risk, start an independent working-copy change here with `(cd "$workspace_root" && jj new "$verified_base")` only when safe. Preserve existing bookmarks and work.
- **Primary checkout without existing isolation:** resolve the target revision and select a workspace identity before requesting creation. Never nest a new workspace inside an existing isolated one.

## Resolve the exact revision

- **New work:** honor an explicit caller base; otherwise use the verified configured `trunk()` or the intended remote's default branch. Use `jj git remote list` to establish the remote identity; for a GitHub default branch, query the verified repository with repository context as shown below and `gh repo view --repo "$base_repo" --json defaultBranchRef`. Refresh only the chosen branch on the chosen remote with `jj git fetch --remote "$base_remote" --branch "exact:$base_branch"`. If the refresh is unavailable, use the last verified local copy of the same base and disclose that it was not refreshed. In a local-only repo with no configured trunk or remote default, use `main` only if it exists and is the unambiguous local trunk. If no exact base can be verified, stop instead of silently substituting another ref.
- **Existing bookmark, tag, or commit:** resolve the named revision to exactly one commit. Disambiguate local and remote bookmarks or tags explicitly. Fetch a missing remote bookmark or tag only by its exact name from the verified remote. Preserve existing source bookmarks.
- **PR:** verify the base repository (including host) and PR number or URL. Read the head repository, owner, branch, and full commit ID from metadata; the base branch name or a same-named branch on the base remote is insufficient.

  ```bash
  (cd "$workspace_root" && GIT_DIR=$(jj git root) &&
    export GIT_DIR &&
    gh pr view "$pr_number" --repo "$base_repo" \
      --json number,url,headRepository,headRepositoryOwner,headRefName,headRefOid)
  ```

  Use the metadata commit if it is already present for read-only work. Otherwise fetch the exact named head with `jj git fetch --remote "$head_remote" --branch "exact:$head_branch"` from the remote verified to point to the **head repository**, including for forks. Resolve the remote bookmark and compare its full ID with `headRefOid`. On mismatch, reread PR metadata and retry only against the newly verified head; if it still cannot be matched, report the blocker. If there is no matching configured remote, add a distinct remote for the verified fork only when authorized; otherwise report the missing route. For work that must update the PR, record the verified head repository, remote, bookmark, and commit for the caller, and confirm push authority and the matching branch route before handing off. A commit match alone does not authorize publication.

JJ bookmarks and remote configuration are shared across workspaces. Before a fetch, check whether tracking would move an existing local bookmark. If it would, use an authorized, distinct remote alias for the same verified repository with auto-tracking disabled for that fetch, or report the blocker; do not move, replace, untrack, or retarget an existing PR or source bookmark to make isolation work. A run-owned alias used only to fetch does not replace the verified publication route.

Capture the full commit ID from `jj log --no-graph -r "$verified_ref" -T 'commit_id ++ "\n"'` at the source root. Require exactly one usable commit, not JJ's synthetic root. Use the captured ID as `verified_base` so a bookmark moving during workspace creation cannot silently change the target.

## Select the identity for a new workspace

Capture the local creation date once (`date +%Y%m%d`). Form `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR, revision, or caller-supplied name: `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`. Normalize caller-supplied names to a meaningful lowercase slug; strip any supplied date prefix before applying the captured date, so there is only one prefix. If resuming a recorded selection, reuse its date and name verbatim.

Use that one name for both the JJ registration and directory basename. For manual creation use the absolute path `$workspace_root/.tmp/workspace/$name`. Ensure the source root's `.tmp/` directory is ignored before creating anything: check the effective directory ignore rules, including overrides, and verify no scratch paths are tracked. If necessary, add the root `/.tmp/` rule to the root `.gitignore` without overwriting existing rules or user edits. If that edit is not authorized or cannot be made safely, use the blocker path. Use an owned parent contained under the source root's local `.tmp/`.

Before selecting the final name, check `jj workspace list` for occupied registrations and the filesystem for occupied destinations, including symlinks. Use `-2`, `-3`, and so on for collisions; never overwrite or adopt unrelated state. Record the selected name, absolute destination, and pinned revision before creation. On retries, resumes, or after midnight, reuse the selection. Reuse a partial or successful prior creation only after verifying run ownership and all resulting state. A collision discovered after selection is a blocker to reconcile before selecting a different identity.

## Step 1: Prefer the harness's native workspace capability

Use a native primitive, such as an `EnterWorktree` / `WorktreeCreate` tool, `/worktree`, or `--worktree`, only if its contract supports creating and adopting a **colocated JJ workspace** at the exact verified revision with the selected dated name and matching directory basename. Check collisions against its supported placement before creation. Respect native ownership, placement, and cleanup authority. A generic OpenCode worktree creator is not proof of these capabilities. If the native JJ capability cannot accept the required name or verify the expected result, or if the harness requires its own creation path and cannot satisfy the requirements, use the blocker path.

## Step 2: Explicit JJ creation and adoption

Use manual creation only when no suitable native creation tool exists, the harness permits it, and a supported session adoption path is available. For example, in OpenCode use the native `opencode.session.move` tool with the absolute destination to move the current session, then verify the session root after the move takes effect. In a plain terminal, change directory normally. A shell subshell's `cd` alone does not move a harness session.

```bash
(cd "$workspace_root" &&
  jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
```

For either creation path, verify from the destination's absolute root:

```bash
(cd "$absolute_destination" && jj workspace root --name "$name")
(cd "$absolute_destination" && jj workspace list -T 'if(current_workspace, name ++ "\n", "")')
(cd "$absolute_destination" && jj git colocation status)
(cd "$absolute_destination" && jj log --no-graph -r '@-' -T 'commit_id ++ "\n"')
```

Require the exact registered name and absolute destination, matching basename, positive colocation status, and an empty, conflict-free working-copy change whose sole parent is the captured commit. Verify adoption before continuing. For fresh work, choose a meaningful, unused local work bookmark (for example `fix/email-validation`) and create it with `(cd "$absolute_destination" && jj bookmark create "$work_bookmark" -r @)`. Reuse it on retry only if it belongs to this run and points to the intended change. In existing-ref mode, keep source bookmarks unchanged and report the pinned revision and any verified PR route. Report the workspace's path and name.

### Blocker path

If a permission, sandbox, compatibility, or verification failure prevents isolation, preserve the existing state and report the specific failure. Do not proceed in the current checkout or automatically retry another path. Offer choices such as working in the current checkout or stopping to resolve the blocker, and wait for the caller's decision. Use the host's listed blocking question tool, loading it via native discovery if needed; use numbered options in chat only when no such capability is listed or the actual question call fails.

## Retire an authorized run-owned workspace

Creation or completion does not grant cleanup authority. Use the harness lifecycle for harness-owned workspaces; do not remove them independently. Before deleting an authorized, run-owned workspace:

1. Stop its workers, leave the target, and move any active harness session to a surviving workspace. Verify the exact target registration and absolute path from the survivor with `jj workspace list` and `jj workspace root --name "$verified_name"`; confirm run ownership and that nothing still uses the target.
2. Prove integration when required. Run `jj status` from the target's absolute root in a subshell and inspect tracked changes, conflicts, and ignored or untracked files; the removal snapshot does not protect ignored or untracked content. Preserve recovery references and copy required evidence outside the target, then read it back. Stop if there is unrelated, ambiguously owned, still-referenced, or non-disposable content.
3. For manual JJ-owned removal, run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_name")`. After either manual or harness-owned removal, verify both that `jj workspace list` no longer lists the target and that the target path is gone, including any symlink. A successful exit can still carry a deletion warning. Preserve remaining state and report incomplete cleanup rather than forcing deletion or attempting another removal mechanism.

Use `jj workspace forget` only for authorized deregistration that intentionally preserves files. Treat bookmark deletion separately; preserve best, archive, recovery, and other still-needed bookmarks.
