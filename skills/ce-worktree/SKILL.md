---
name: ce-worktree
description: Isolate work in a Jujutsu workspace, either for a new task or at an existing bookmark, tag, PR head, or commit.
---

# Workspace Isolation

**Done when:** work can continue in a verified isolated workspace and its absolute path, registered name, selected revision, and any relevant bookmark are reported. Otherwise report the blocker. Do not work in the primary checkout unless the user explicitly chooses that alternative.

Run each JJ command from the absolute root of the workspace it operates on. Use the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and [Git interoperability guide](https://docs.jj-vcs.dev/latest/git-command-table/) for native operations.

## 1. Detect existing isolation and identify the target

Determine the absolute workspace root with `jj workspace root` from the workspace root as established by the host or by locating the nearest `.jj` ancestor. Correlate it with the current registration and the harness's workspace/session record:

```sh
(cd "$workspace_root" && jj workspace list -T 'if(current_workspace, "* ", "  ") ++ name ++ "\t" ++ root ++ "\t" ++ target.commit_id() ++ "\n"')
```

Verify that the current registration points to the actual root and that it is separate from the user's primary checkout. Registration alone does not prove isolation; if a registration lacks a path, verify it through the harness or directly at the recorded checkout before acting. If the current directory belongs to a managed workspace that is not a usable JJ workspace, or isolation is uncertain, take the safe decision path below.

- **New work:** an explicit base wins; otherwise resolve the repository's actual trunk or remote default bookmark. If an appropriate remote exists, prefer refreshing that exact bookmark with `jj git fetch` from the source workspace. If refresh is unavailable, continue from the same verified local base if available and report that it was not refreshed. Do not silently substitute another revision. A new workspace starts a separate working-copy change; keep any task bookmark separate from the base bookmark.
- **Isolate a ref:** resolve the exact bookmark, tag, commit, or PR head to one full commit ID. For a PR, query the known base repository and PR number and verify the head repository, head branch and head OID, including for forks. Run repository-scoped `gh` with a checked Git root from the workspace, e.g.:

  ```sh
  (
    cd "$workspace_root" &&
      GIT_DIR=$(jj git root) &&
      test -n "$GIT_DIR" &&
      GIT_DIR="$GIT_DIR" gh pr view "$pr_number" --repo "$base_repo" \
        --json headRefName,headRefOid,headRepository,headRepositoryOwner
  )
  ```

  If the commit is missing, use `jj git fetch --remote "$head_remote" --branch "$head_branch"` from the workspace root after verifying the remote identifies the exact head repository. Adding a missing fork remote requires authorization. Recheck the fetched head against the PR OID; if it differs, re-resolve the PR target before proceeding. If follow-on work needs a local `pr-<n>` bookmark and none exists, create it at the verified head only if authorized. Preserve existing PR and source bookmarks. For push-back, record the verified remote, actual head bookmark and commit separately from any local `pr-<n>` alias. Do not imply that creating the alias sets up push tracking or that inspection authorizes a push.

If the current workspace is already isolated, reuse it under its verified existing name even if it predates the naming convention below. Do not nest, rename, recreate, or modify it just to enforce naming or colocation. For an explicitly selected ref, an empty `@` directly above the verified commit is already aligned. Select a different base with `(cd "$workspace_root" && jj new "$verified_base")` only after confirming it is safe to do so: preserve unrelated tracked, untracked and ignored work, and stop on dirty, conflicted, or ambiguous state. Verify the new parent after selection.

If another workspace is actively working on the requested mutable line, report its verified path and resolve ownership before proceeding. Reuse it only with the appropriate authorization and harness adoption. If a separate checkout is essential, isolate the exact commit for independent work without moving the shared bookmark; do not create a second writer for the same line.

## 2. Choose one name for new isolation

Capture the local creation date once (`date +%Y%m%d`). Use `YYYYMMDD-meaningful-kebab-slug` for both the registered name and destination basename. Derive the slug from the task, PR number, or revision: `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`. Normalize a caller-supplied name to lowercase kebab case; remove any existing date prefix before applying the captured date. On resume, reuse the recorded date and selected name instead of normalizing again.

For native creation, use the absolute source workspace path under `.tmp/workspace/`; keep all temporary files, including errors and fallback artifacts, in workspace-local `.tmp/`. Confirm that the local ignore rules cover `.tmp/` as a directory, with no tracked content or effective exception at the destination. If missing, arrange a local ignore rule without changing the user's tracked checkout; if that cannot be done safely, stop. For a harness-managed location, use the harness's supported owned parent. Check both `jj workspace list` and the complete destination path (including symlinks); append `-2`, `-3`, and so on for collisions. Do not overwrite or take over unknown partial state. Record the chosen identity before creation and preserve it across retries, resumes, and midnight; no timestamps, PIDs or random suffixes.

## 3. Create, verify and adopt

1. **Prefer harness-owned creation.** Use the harness's native lifecycle only when it supports a colocated JJ workspace at the verified revision with the required name and basename. A generic Git-worktree-only tool is insufficient. If the harness owns creation but cannot satisfy the contract, report the compatibility blocker. Do not bypass the harness's ownership or create workspace state it cannot adopt.
2. **Use native JJ creation** when no harness-owned creation lifecycle applies and the result can be used directly by the caller or adopted through the harness's supported session mechanism. Create from the absolute source root with the exact verified commit ID:

   ```sh
   (cd "$workspace_root" &&
     jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
   ```

3. **Verify before work.** From the new absolute root run `(cd "$absolute_destination" && jj git colocation status)` and confirm it reports colocation. Confirm the registered name and root with `jj workspace list`, the destination basename, and that the new working copy has the exact verified parent. In OpenCode, use the supported session-move capability for the current session with the verified absolute destination where available. Check the new session location after the move takes effect, and run subsequent commands from that root. Shell `cd` alone does not adopt a harness session.

If creation, verification or adoption fails, report the actual failure. Do not silently work in the current checkout, retry through another location or tool, or clean up partial state without the safeguards below. Offer “work in the current checkout” or “stop and resolve the blocker” through the host's blocking question capability if available. Use native discovery if listed but unloaded. If absent or the question call fails, present the numbered options in chat and wait for the answer.

## 4. Retire authorized disposable workspaces

Completion does not authorize deletion. Respect the harness's lifecycle authority; have it perform or authorize JJ-owned removal, and stop if its lifecycle cannot do so safely. Stop workers and leave the target; first move any active harness session to a surviving workspace. From that surviving absolute root, verify the exact registered name, target path, and run ownership. Verify required integration and preserve archive/recovery references for changes that must survive. Copy required evidence outside the target (for temporary evidence, use the surviving workspace's `.tmp/`) and read it back.

Inspect the target for tracked changes, conflicts, untracked and ignored files. The removal snapshot does not protect ignored or still-untracked files. Do not remove ambiguous, unrelated, referenced, or non-disposable content. When the target is verified and removal authorized, use JJ:

```sh
(cd "$surviving_workspace_root" && jj workspace remove "$verified_name")
(cd "$surviving_workspace_root" && jj workspace list)
test ! -e "$verified_absolute_destination" && test ! -L "$verified_absolute_destination"
```

Verify both deregistration and directory disappearance; a deletion failure can be reported as a warning. If either check fails, preserve remaining state and report incomplete cleanup. Do not force-delete the directory or use another removal mechanism. Use `jj workspace forget` only for unregistering while preserving files. Bookmark deletion is a separate action; preserve best, archive, recovery, and still-referenced bookmarks.
