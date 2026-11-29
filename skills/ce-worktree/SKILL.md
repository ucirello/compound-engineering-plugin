---
name: ce-worktree
description: Set up or reuse isolated Jujutsu workspaces for fresh work or for a verified bookmark, tag, revision, or PR head.
---

# Workspace Isolation

Keep work out of the user's main checkout. **Done when:** the caller is working in verified isolation and has its absolute path, registered name, and relevant revision/bookmark, or has been told what blocked isolation.

**Order: Detect existing isolation → prefer the harness's supported colocated JJ capability → use inline JJ only when the harness can adopt it and its lifecycle permits.** Never create a workspace the session cannot use. Run every JJ command from the relevant workspace's absolute root (`jj workspace root` discovers that root from the starting directory). See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

## 1. Detect existing isolation

Match the physical absolute root to the current JJ registration in `jj workspace list` and to the harness's session/workspace information. Resolve any relative registration paths from the workspace root. Determine whether this is the primary checkout or already isolated; do not infer isolation from colocation alone, from a name or path pattern, or from the number of registrations.

- **Already isolated:** reuse the verified name and path, including a legacy name. Do not nest, rename, recreate, or change colocation to enforce new-creation rules. If the existing isolation cannot support the workflow, use the safe decision path below. For a named target, first verify the exact revision. If the current checkout is already aligned (including an empty `@` directly above the target), leave it alone. If realignment is needed, require that changing this workspace is within scope and there are no tracked changes, conflicts, or ignored/untracked contents at risk. Then use `jj new "$verified_base"` from that root to work on top of the target without moving its bookmark. Otherwise stop and report the mismatch.
- **Target isolated elsewhere:** report the verified path and name rather than take over that workspace or move its bookmark. Let the caller decide whether to use it; do not create another copy automatically. If separate isolation is explicitly required, create an independent change on the same verified commit, not a second owner of the source bookmark.
- **Not isolated:** continue. If ownership or isolation cannot be verified, use the safe decision path instead of guessing.

## 2. Verify the starting revision

- **Fresh work (no ref specified):** use the repository's documented/configured trunk or the verified default branch of the appropriate remote (normally `origin`), not the current checkout by accident. Inspect `trunk()` and remote/bookmark configuration. Refresh the intended branch when available using `jj git fetch --remote "$verified_remote" --branch "exact:$base_branch"` from the source root. Fetch failure, no remote, or a different remote name is not fatal if the intended base can still be verified locally; use the exact verified local trunk bookmark (often `main`) and disclose that it was not refreshed. Never substitute an unrelated branch.
- **Bookmark, tag, or revision:** resolve the requested ref to one full commit ID; qualify remote bookmarks when necessary. Stop on missing, ambiguous, or conflicted refs instead of picking a similarly named target.
- **PR:** identify the exact PR repository and head repository, bookmark and commit ID. From the absolute source root, use repository-scoped GH with the JJ backend, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr_number" --json url,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository)`. Check that the PR URL and repository are the intended ones (pass `--repo` when needed). If the head commit is missing locally, fetch its exact branch with `jj git fetch --remote "$head_remote" --branch "exact:$head_branch"` from the verified **head** remote, which may be a fork. Match the remote URL to the head repository before fetching; if no matching remote exists, use an explicitly authorized remote for that repository or report the blocker. Verify the fetched remote bookmark against the PR's full head ID. If the PR moved during lookup, re-read the same PR and verify again; do not work from a different branch, the base, or a synthetic merge. Keep existing PR/source bookmarks unchanged during isolation. For follow-up pushes, report the verified head repository, remote and bookmark, or report that no push target has been verified. The authorized publishing workflow must explicitly advance the correct bookmark, not infer a push target from the workspace name.

Capture the full commit ID before creating anything, for example `(cd "$workspace_root" && jj log --no-graph -r "$resolved_ref" -T 'commit_id ++ "\n"')`; require exactly one verified result.

## 3. Choose one dated identity and create

For newly created isolation only, capture the local date once (`date +%Y%m%d`) and use `YYYYMMDD-<meaningful-kebab-case-slug>` for both the JJ workspace name and destination basename. Derive the slug from the task (`20261008-fix-email-validation`), PR (`20261008-pr-214`), or revision (`20261008-review-efcb657`). Normalize caller-supplied labels to lowercase kebab case; treat an existing date prefix as a prefix, not part of the slug. Keep the recorded date/name for a retry or resume; for a genuinely new creation use the captured local creation date. Do not use times, PIDs, or random names.

Use the absolute destination `$workspace_root/.tmp/workspaces/$name`. Verify that `.tmp/` is ignored and that the resolved destination stays under that local parent. Check both JJ registrations and destination paths (including symlinks); for a different existing workspace or path, try `-2`, `-3`, etc. before selecting the name. Record the final name, absolute path and base before creation. Across retries, resumes and midnight, reuse that selection: if a prior attempt left state, inspect it and only resume verified run-owned state. Do not overwrite it, silently choose another name, or create a duplicate.

1. **Harness-managed creation:** prefer the supported colocated JJ workspace capability. Request the exact selected name, destination and verified base. Verify what it actually created; unsupported naming, colocation, placement, or adoption is a compatibility blocker, not permission to bypass the harness. A workspace tool that creates only Git worktrees does not satisfy this capability.
2. **Inline creation:** only if the harness permits externally created JJ isolation and can adopt it (or no harness manages the session). From the source root:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
   ```

3. **Verify and adopt:** from the created absolute root, use `jj workspace root`, `jj workspace list`, and `jj git colocation status`. Verify the physical path, registered name, matching basename, positive colocation, and that the new working-copy change has the exact verified revision as its parent. Adopt the workspace using the supported session-move capability if needed and confirm subsequent work will run there; a shell `cd` alone does not move the harness session. Report the path, name, verified base and relevant bookmarks. New work starts as an independent JJ change; if a fresh work bookmark is needed, use a distinct meaningful name and do not repoint the base or any existing bookmark.

**Safe decision path:** On permission, compatibility, ref verification, creation or adoption failures, report the blocker and any state left behind. Do not continue in the current checkout, bypass permissions, reset, or retry with alternative paths automatically. Offer “work in the current checkout” versus “stop and resolve the blocker” when appropriate. Use an available blocking question capability, loading it via native tool discovery if listed but unloaded; if unavailable or it errors, present numbered options in chat and wait. Never call a user-facing question tool just to test availability.

## 4. Retire only when authorized

Completion does not authorize deletion. Respect harness lifecycle authority. Stop workers, leave the target, and move any active harness session to a surviving workspace before removal. Verify the registered name, absolute path, and run ownership, and prove integration when required. Preserve recovery references and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked files. JJ snapshots the working copy on removal, but ignored and still-untracked files are not protected. Never remove unrelated, ambiguously owned, still-referenced, or non-disposable contents.

For authorized retirement that deletes the files, run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_name")`. Verify both deregistration and disappearance of the exact directory; deletion failures can be warnings despite a successful exit. Retain any remaining state and report incomplete cleanup. Do not force-delete files or use a fallback remover. Use `jj workspace forget` only when intentionally unregistering while preserving files. Handle bookmark deletion separately and preserve best, archive, recovery and still-needed references.
