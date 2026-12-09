---
name: ce-worktree
description: Set up an isolated Jujutsu workspace for fresh work or for an existing bookmark, tag, PR, or revision. Use when starting isolated work or isolating an existing ref.
---

# Worktree Isolation

Ensure the current work happens in an isolated workspace without disturbing the user's main checkout. The harness may already have created isolation at session start.

**Done when:** the caller is working in a verified isolated JJ workspace and has its absolute path, registered name, and relevant base or bookmark, or a blocker has been reported instead.

**Order of operations:** detect existing isolation → prefer harness-managed colocated JJ creation → use native JJ creation only when the harness does not own creation and can adopt the workspace.

**Two modes, set by the caller's need:**

- **New work (default):** start a fresh JJ working-copy change on verified trunk, or on the explicit base the caller gave. This is the isolation option offered by `ce-work` and `ce-code-review`.
- **Isolate an existing ref:** start at the exact PR head, bookmark, tag, or revision the caller named. Leave existing PR/source bookmarks unchanged. If another workspace is already being used for that ref, report its path and let the caller choose whether to work there or, only if a clean separate workspace is essential, create an independent working-copy change at the same commit. Do not repoint the other workspace or its bookmark.

## Step 0: Detect existing isolation

Resolve the current workspace's absolute root with `jj workspace root`. From that root, get the current registered name and any recorded roots:

```bash
(cd "$workspace_root" && jj --ignore-working-copy workspace list \
  -T 'if(current_workspace, "* ", "  ") ++ name ++ "\t" ++ if(root, root.absolute()) ++ "\n"')
```

Use the current registration and the harness's session/workspace inventory to identify linked or harness-provided isolation. Compare resolved absolute paths; a workspace name, directory basename, or another registration alone does not establish isolation or ownership. If the current directory is inside a submodule or nested repository, make sure the resolved JJ root is for the intended project before proceeding.

If the current workspace is already isolated, verify colocation with `(cd "$workspace_root" && jj git colocation status --ignore-working-copy)`. Reuse it under its verified existing name if it meets the task's requirements. For an existing-ref request, check that the working-copy change is at or based on the requested revision as the task requires. If the workspace lacks a valid JJ registration or required colocation, or the requested ref does not match, report the blocker through the safe decision below. Do not rename, recreate, switch revisions, or otherwise modify existing isolation to make it fit.

## Step 1: Verify the revision and choose the workspace name

Run repository commands from the absolute root of the workspace they target.

- **Fresh work:** prefer the configured trunk or the verified default bookmark of the intended remote, commonly `origin`. Refresh the exact remote bookmark when applicable, using the fetch safeguards below. Missing `origin`, a local-only repository, or an unavailable fetch does not block fresh work if the corresponding local base is verified; disclose that it was not refreshed. Use `main` only if verified as the intended local default. An explicit base must resolve as given.
- **Bookmark, tag, or revision:** resolve the exact requested ref and verify that it is unambiguous and points to a single commit. Do not substitute another ref.
- **PR:** query the verified base repository for the PR number, head repository, head ref, and full head OID. Run repository-scoped `gh` with the JJ-derived `GIT_DIR`. For example, from the absolute source root:

  ```bash
  (cd "$workspace_root" && git_dir=$(jj git root) && test -n "$git_dir" &&
    GIT_DIR="$git_dir" gh pr view "$pr_number" --repo "$base_repo" \
      --json number,headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)
  ```

  If the commit is missing locally, fetch that exact head branch with `jj git fetch` from a verified remote for the **head** repository, including for fork PRs. Do not fetch a same-named branch from the base repository as a substitute. If configuring a missing head remote is needed, respect repository permissions and do not repurpose an existing remote. Confirm the fetched head matches the verified PR head OID; resolve a race by rechecking the PR, not guessing. If the head cannot be obtained and verified, stop. For work intended to update the PR, carry its verified head repository, branch, and OID into the shipping handoff so it can target the same PR; workspace creation neither moves a bookmark nor authorizes a push.

**Fetch safeguards:** JJ fetch can update tracked local bookmarks or abandon commits no longer reachable on the remote. Preserve existing local bookmarks and working copies. Check the remote bookmark's tracking state before fetching. Use a verified untracked remote bookmark (a separately named fetch remote for the same verified repository if needed and authorized) and fetch only the intended branch from the source root. Disable automatic tracking for this fetch with the [per-remote setting](https://docs.jj-vcs.dev/latest/config/#automatic-tracking-of-bookmarks); in this example the verified remote name is a simple TOML key:

```bash
(cd "$workspace_root" && jj git fetch \
  --config "remotes.$verified_remote.auto-track-bookmarks='~glob:*'" \
  --config git.abandon-unreachable-commits=false \
  --remote "exact:$verified_remote" --branch "exact:$verified_branch")
```

Resolve the selected base to one full commit ID before creation, for example with `(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r "$selected_ref" -T 'commit_id ++ "\n"')`. Use that verified ID as `$base`.

For every new workspace:

1. Capture the local date once (`date +%Y%m%d`). Derive a meaningful lowercase kebab-case slug from the task, PR, or revision. Normalize caller-supplied names too: remove any leading `YYYYMMDD-` before normalizing the slug and applying the captured date once. Collapse spaces, slashes, and other separators into hyphens and trim leading/trailing hyphens. For example, `Fix Email Validation` and `20261008-Fix Email Validation` both yield `20261008-fix-email-validation` on October 8, 2026. Other examples: `20261008-pr-214` and `20261008-review-efcb657`.
2. Use that dated identity as both the JJ workspace name and the absolute destination's basename. For terminal creation, use `$workspace_root/.tmp/workspace/$name`. Check the source root's effective ignore rules for `.tmp/` before writing any temporary files or workspace directories. If needed and permitted, add `/.tmp/` to the root `.gitignore`, preserving existing rules. Keep receipts and other temporary files in the workspace-local ignored `.tmp/` tree.
3. Check JJ registrations and the destination for collisions, including existing directories and symlinks. Append `-2`, `-3`, and so on until both are free; use the same suffix for the registration and basename. Never overwrite existing state or use timestamps, PIDs, or random identifiers to get a different name.
4. Record the selected name, absolute destination, and base before creation. Reuse them across retries and resumes, even across midnight. If an interrupted attempt left state behind, inspect both the registration and directory. Reuse a verified workspace from this run; report partial or ambiguously owned state. Only select the next suffix if a verified collision occurred before this run created anything at the destination.

## Step 2: Create and adopt

If the harness manages isolation, use its supported capability for creating a **colocated JJ workspace** at the verified base. Request the exact dated name and verify that the returned absolute path has the same basename. Use the harness's session adoption and lifecycle tools. A generic worktree tool without support for the required JJ colocation, name, or base is a compatibility blocker. Do not bypass harness ownership with terminal creation.

If the harness does not own creation and can adopt the result, use [JJ workspace creation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace-add) from the absolute source root, for an absolute owned destination:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
```

For either creation path, verify the exact registered name and absolute root against the workspace list and verify the new working copy's sole parent is `$base`. Check colocation from the new workspace's absolute root:

```bash
(cd "$destination" && jj git colocation status --ignore-working-copy)
```

Confirm the reported status is colocated. Adopt the verified workspace using the supported OpenCode session move (or confirm native creation already adopted it); a shell `cd` alone does not move the session. Confirm the active session is rooted there and report the absolute path, registered name, and base or source bookmark. Pass PR head details to the caller when applicable.

### Safe decision on a blocker

If detection, permissions, creation, verification, or adoption fails, report what failed and preserve any state already created. Do not proceed in the current checkout, retry alternative paths, or work around permissions automatically. Offer “work in the current checkout” and “stop and resolve the blocker” as choices. Match the host's blocking question tool by capability and use host tool discovery if the matching capability is listed but unloaded. If it is unavailable or an actual question call fails, present numbered options in chat and wait for the reply. A non-interactive invocation should return the blocker to its caller.

## Retire an authorized run-owned workspace

Completion alone does not authorize removal. For harness-owned isolation use its supported cleanup lifecycle; do not bypass it with terminal commands. Before any removal:

1. Stop workers using the target. Verify the exact registered workspace name, absolute path, run ownership, and cleanup authorization. Do not retire a workspace that is ambiguously owned or still needed by another session or workflow.
2. Inspect ignored and untracked content on disk by comparing the target's filesystem inventory with `jj --ignore-working-copy file list` from the absolute target root. Then inspect tracked changes and conflicts with `jj status` and `jj diff` from the same root. JJ snapshots working-copy state during removal, but ignored files and files left untracked are outside that snapshot. Preserve unrelated and non-disposable content; if it cannot be preserved safely, keep the workspace.
3. Prove integration where the workflow requires it. Preserve recovery references and copy required evidence outside the target directory, then read it back before removal. Keep bookmark deletion separate and preserve best, archive, and recovery bookmarks and any references still needed.
4. Leave the target directory and move any active harness session to a surviving workspace. For a workspace whose lifecycle this run owns, remove it with JJ from that surviving workspace's absolute root:

   ```bash
   (cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
   ```

Verify both deregistration from the surviving workspace and disappearance of the exact target directory; a successful exit can still be accompanied by a directory-deletion warning. If cleanup fails or is incomplete, retain the remaining state and report the blocker. Use [`jj workspace forget`](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace-forget) only to unregister a workspace while preserving its files.
