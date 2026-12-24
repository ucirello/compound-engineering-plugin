---
name: ce-worktree
description: Set up an isolated colocated Jujutsu workspace for fresh work or an existing bookmark, PR, tag, or revision. Reuse existing isolation when possible.
---

# Workspace Isolation

Keep the work isolated from the user's primary checkout. **Done when:** the caller has adopted a verified isolated workspace and knows its absolute path, registered name, and base or source bookmark; otherwise report a blocker.

**Order:** detect existing isolation → prefer the harness's supported workspace capability → use native JJ creation only when the harness has no workspace creation capability and can adopt the result.

## 0. Detect existing isolation

Identify the current absolute workspace root from the harness and the nearest `.jj` directory, then verify it from that root:

```bash
(cd "$workspace_root" && jj workspace root)
(cd "$workspace_root" && jj workspace list --ignore-working-copy)
(cd "$workspace_root" && jj git colocation status)
```

Match the current registration and its resolved path to the harness's session state or the caller's workspace record. Resolve relative paths before comparing them. A colocated primary checkout is not proof of isolation, and a workspace's name alone does not establish its role or ownership. If you cannot distinguish primary from isolated, stop through the decision path below.

Reuse existing isolation under its verified identity, even if the name is not dated. Never nest, rename, recreate, or convert that workspace to satisfy new-creation rules. For an explicit ref, verify the target using Step 1 and reuse the workspace as-is if it is already aligned (including an empty `@` directly above the target). If alignment is needed, move to the target only in the existing isolated workspace, with a clean working copy and permission to retarget it. Use `(cd "$workspace_root" && jj new "$verified_base")` to start a new working-copy change above the exact target. Stop if doing so would disturb existing work, if the lifecycle owner does not permit it, or if a required colocation capability is missing. For fresh work already isolated, continue in place.

## 1. Verify the base

- **Fresh work (default):** Identify the project's trunk and matching remote from project instructions and JJ repository metadata. When available and authorized, refresh that exact remote bookmark with `(cd "$workspace_root" && jj git fetch --remote "$remote" --branch "exact:$trunk_bookmark")`. Fetch failure is non-fatal if the verified local trunk is available and a stale base is acceptable; report the fallback. Stop if you cannot verify the base. If the task needs a fresh publication bookmark, choose a separate meaningful name and create it only if unused; the workspace name does not dictate the bookmark name.
- **Existing bookmark, tag, or revision:** Resolve the exact requested target to one commit with JJ from the source workspace root, checking remote identity when relevant. Create the working copy above that commit. JJ workspaces have their own working-copy changes, so an existing checkout of the source bookmark need not be moved. Preserve the original bookmark and report the selected target.
- **PR:** Verify the PR's head repository, branch, and commit ID before creating or retargeting a workspace:

  ```bash
  (
    cd "$workspace_root" &&
    backend=$(jj git root) &&
    GIT_DIR="$backend" gh pr view "$pr_number" --json number,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository
  )
  ```

  Resolve the exact head commit locally; if missing, fetch the exact head bookmark from a JJ remote verified to point at the PR head repository, including for forks. If a matching remote is missing, add one only when authorized; otherwise report the blocker. Compare the fetched commit with `headRefOid` and re-verify the PR if the head moved. Never substitute a similarly named bookmark, base branch, or merge commit. Preserve existing PR and source bookmarks. If follow-up fixes must update the PR, hand off the verified head repository, remote bookmark, commit, and push authority to the caller so publication targets the actual PR head; isolation alone does not grant push authority.

## 2. Select one dated identity

For a new workspace only, capture the local date once (`date +%Y%m%d`). Derive a meaningful lowercase kebab-case slug from the task, PR, requested ref, or caller-supplied name. Treat a leading `YYYYMMDD-` in a supplied name as a date prefix, so normalization does not add a second prefix. Use the captured date for a new selection; on retry or resume keep the previously recorded identity as-is.

Examples: fresh work `20261008-fix-email-validation`; PR 214 `20261008-pr-214`; revision `efcb657` `20261008-review-efcb657`; caller name `Feature/Account Notifications` becomes `20261008-feature-account-notifications`.

Use that exact identity as both the JJ workspace name and the destination basename: `"$workspace_root/.tmp/workspace/$name"`. Check `jj workspace list` from the source root for the exact name and check the destination on disk, including dangling symlinks. Choose the first unused identity by appending `-2`, `-3`, and so on; never overwrite or infer ownership from a matching name. Verify the parent stays inside the source workspace's ignored local `.tmp/` tree; confirm the ignore rule applies and that the intended destination contains no tracked paths. If `.tmp/` needs an ignore rule, add `/.tmp/` to the root `.gitignore` only if authorized; otherwise stop.

Record the chosen name, absolute destination, exact base commit, and lifecycle owner in the caller's run state before creation (persist any local receipt under the source workspace's ignored `.tmp/`). On retries and resumes, use the record across midnight: recheck disk and registry, adopt an already-created workspace only if the run's ownership and requested state are verified, and report an unexpected collision or partial creation instead of silently choosing another name.

## 3. Create, verify, and adopt

If the harness provides workspace creation, use its supported **colocated JJ** capability. Request the verified base, selected name and destination. Verify the returned workspace, and let the harness own its lifecycle. Unsupported naming, placement or colocation, denial, or an unusable result is a blocker; do not bypass the harness.

If the harness has no creation capability and can adopt a JJ workspace, create it from the absolute source root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$destination")
```

For either creation route, separately verify the absolute workspace root, the current registration and resolved path, the destination basename, the exact working-copy parent, and colocation from the new root:

```bash
(cd "$destination" && jj workspace root)
(cd "$destination" && jj workspace list --ignore-working-copy)
(cd "$destination" && jj log --ignore-working-copy --no-graph -r '@-' -T 'commit_id ++ "\n"')
(cd "$destination" && jj git colocation status)
```

Read the status and confirm that colocation is enabled. Adopt the result through the harness's supported session move or workspace adoption mechanism; a shell `cd` alone does not move the active session. Confirm that subsequent work is rooted there and report the verified identity, absolute path, base, and any source bookmark.

### Safe decision path

If isolation is denied, incompatible, or cannot be verified or adopted, report the failing step and any known name, path, or partial state. Do not work in the primary checkout or retry alternative paths automatically. Ask the caller to resolve the blocker, stop, or explicitly authorize working in the current checkout if that would be safe. Use the host's blocking question tool when available (load a listed but unloaded capability through host discovery). If unavailable or the question call errors, give numbered options in chat and wait for a reply.

## Retire an isolated workspace

Completion alone does not authorize deletion. Obtain cleanup authorization; respect the harness's lifecycle for harness-owned workspaces. For an authorized, disposable run-owned workspace, stop workers, leave the target, and move any active harness session to a surviving workspace. Verify the target's exact registered name, resolved absolute path, and run ownership against the run record and `jj workspace list` from the surviving root.

Prove integration when required by the caller. Inspect the target's tracked changes and conflicts with JJ and inspect the filesystem for untracked and ignored content. Preserve recovery references and copy required evidence outside the target, then read it back. Removal snapshots working-copy state; that snapshot does not protect ignored or still-untracked files. Stop if there is unrelated, non-disposable, ambiguously owned, or still-referenced content.

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration (`jj workspace list` from the surviving absolute root) and disappearance of the exact path on disk. A successful exit can still leave files. If either check fails, keep the remaining state and report which check failed; do not force-delete. Use `jj workspace forget` only to unregister while keeping files. Handle bookmark deletion independently and keep best, archive, recovery, and other still-needed references.

See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and [JJ's guide for Git users](https://docs.jj-vcs.dev/latest/git-experts/).
