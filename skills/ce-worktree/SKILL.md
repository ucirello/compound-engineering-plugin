---
name: ce-worktree
description: Set up isolated JJ workspaces for fresh work or for work based on an existing bookmark, PR, or commit. Use when starting isolated work or isolating an existing ref.
---

# Workspace Isolation

Keep the work in an isolated workspace without disturbing the user's main workspace. **Done when:** the caller is working in verified isolation and has its absolute path, registered name, and relevant bookmark or revision, or has been told what blocks isolation.

**Order of operations:** detect existing isolation → prefer the harness's supported colocated JJ workspace capability → use native JJ when the harness does not own workspace creation and can adopt the result. Use [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace); run JJ and repository-scoped `gh` from the applicable workspace's absolute root. Never run Git directly.

## Step 0: Detect existing isolation

Resolve the absolute root with `jj workspace root`. From that root, inspect the current registration with `jj workspace list -T 'if(current_workspace, name ++ "\n")'`. Use the registered root and harness session context to establish whether this is already an isolated workspace. A `.jj/repo` pointer to a shared store identifies a linked JJ workspace; a workspace name alone does not establish ownership or isolation.

If already isolated, stay in place under its verified existing name, even if the name is not date-prefixed. Check `jj git colocation status` there; report an unmet colocation requirement through the safe decision below. Do not rename, recreate, colocate in place, or nest another workspace just to satisfy creation requirements. For an explicitly requested ref, verify that the working copy is already based on it or, if a new base is needed, inspect tracked changes, conflicts, and ignored or untracked files before starting a new working-copy change with `jj new "$verified_base"`. If that would interfere with existing work or the harness's lifecycle, stop for a decision.

If an applicable workspace for the target ref already exists elsewhere, report its location and determine whether to reuse it before opening any additional workspace. Never assume that another workspace is available to this session or disposable.

## Step 1: Resolve the base and choose the workspace identity

- **New work (default):** use the verified trunk revision. Prefer the configured trunk or the default branch of the intended remote. Refresh the selected remote branch with `jj git fetch --remote "$remote" --branch "$branch"` when available. A missing remote or failed refresh can be non-fatal if the intended local base can still be verified; report that it was not refreshed. If no trunk or remote default is known, check whether local `main` is the intended base before using it.
- **Isolate an existing ref:** resolve the named bookmark, tag, commit, or PR head to its exact commit ID. For a PR, verify the repository context and read the head metadata using:

  ```bash
  (cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && export GIT_DIR &&
    gh pr view "$pr" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)
  ```

  If the exact commit is absent locally, fetch the verified head branch from the matching named remote using `jj git fetch` and verify the advertised commit ID again. For a fork, verify the actual head repository; if needed and authorized, configure a matching remote with `jj git remote add`. If the exact commit still cannot be obtained, report the blocker without substituting another revision. For a push-capable PR workflow, separately verify the head repository, branch, bookmark and push authority; create or track a local bookmark only when required for that workflow and verify it points to the intended head. Keep existing PR and source bookmarks unchanged. Do not infer a publish target from the workspace name.

Use `jj log --no-graph -r "$selected_ref" -T 'commit_id ++ "\n"'` to confirm a single exact base. Report the bookmark when relevant, even though the isolated working copy is a new change above the verified revision.

When selecting an identity for a **new** workspace, capture the local creation date once (`date +%Y%m%d`). Normalize the task, PR, revision, or caller-supplied name to a meaningful lowercase kebab-case slug. Strip any existing date prefix before applying the captured date so the name is `YYYYMMDD-<slug>` with one prefix. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`.

Use the same identity as the registered workspace name and the destination directory basename. For native JJ creation, use `"$workspace_root/.tmp/workspace/$name"`; verify that `.tmp/` is ignored and the destination has no tracked content before creating anything, adding `.tmp/` to the workspace-root `.gitignore` only if needed. A harness-owned destination must comply with its supported lifecycle and use ignored local `.tmp/` storage. Before creation, check both JJ registrations (`jj workspace list -T 'name ++ "\n"'`) and the absolute destination, including symlinks. On collision, check `-2`, `-3`, and so on until both are free. Record the selected name, verified base and absolute destination for the caller; reuse them across retries, resumes and midnight. If a creation attempt left state behind, verify ownership and completeness before resuming. An unrelated collision that arose after selection requires confirming the collision and recording the next available suffix; partial or ambiguous state requires a decision.

## Step 2: Create, verify, and adopt

If the harness supplies a supported colocated JJ workspace primitive, request the verified base and selected dated name through it. Verify the resulting absolute root, registered name, matching basename, base and colocation before working there. If the harness owns workspace creation but cannot satisfy those requirements, report the compatibility blocker. Do not bypass it with a Git-only tool, a shell workaround, or a second workspace.

If the harness does not own workspace creation and can work in a JJ-created workspace, create it from the absolute source root and verify colocation from the result:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify the name and destination using the JJ registration (`jj workspace root --name "$name"`) and check that the new working-copy change is based on the exact verified revision. Adopt the workspace through the harness's supported session move or directory mechanism (in OpenCode, use the available session move capability and confirm the next tool call runs in the destination). A shell `cd` in one tool call does not move the harness session. Report the actual absolute path, registered name, and relevant bookmark or exact revision.

**Safe decision:** If creation, colocation, verification, or adoption fails, or the permissions or workspace state are unsafe, report the failure. Do not proceed in the original workspace or retry with alternative paths automatically. Use the host's blocking question capability to offer the applicable options, such as working in the current workspace or stopping to resolve the blocker. Match a tool listed in the current host by capability; if listed but unloaded, use host tool discovery to load it. If no such tool is listed or a real question call fails, present numbered options in chat and wait for the reply.

## Retire a workspace only when authorized

Completion alone is not cleanup authorization. Respect the harness's ownership and lifecycle. For an authorized, run-owned JJ workspace being retired with its files:

1. Verify the exact registered name, absolute path and run ownership. Stop workers, leave the target, and move any active harness session to a surviving workspace. Prove integration when the caller requires it. Preserve recovery references and copy required evidence outside the target, then read it back.
2. Inspect tracked changes and conflicts with `jj status` from the target's absolute root. Inspect the actual files on disk against `jj file list` to account for ignored and untracked files as well. JJ removal snapshots the working copy, but that snapshot does not protect ignored files or files left untracked. Retain any unrelated, ambiguously owned, still-referenced, or non-disposable content.
3. From the surviving workspace's absolute root, run `(cd "$surviving_root" && jj workspace remove "$verified_name")`. Let JJ manage colocated metadata. Verify both that the registration is gone and that the absolute path no longer exists. Directory deletion can fail with only a warning; on failure or incomplete cleanup, preserve the remaining state and report the blocker. Never force-delete the directory or fall back to Git. Use `jj workspace forget` only to unregister while preserving files. Bookmark deletion is separate; preserve best, archive, recovery and other still-needed bookmarks.
