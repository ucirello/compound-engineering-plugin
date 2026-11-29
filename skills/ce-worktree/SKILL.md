---
name: ce-worktree
description: Set up isolated JJ workspaces for fresh work or for an existing bookmark, PR, or revision. Use when starting isolated work or isolating an existing ref.
---

# Worktree Isolation

Ensure the current work happens in an isolated workspace without disturbing the user's primary workspace. The harness may already have isolated the session.

**Done when:** the caller is working in verified existing or newly created isolation and its absolute path, registered workspace name, and base or target revision have been reported, or a blocker has been reported instead.

**Order of operations: detect existing isolation → prefer the harness's native colocated JJ capability → use native JJ when the harness allows it.** Never create a workspace the harness cannot adopt. Use the [JJ workspace CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Run workspace-scoped JJ commands from the absolute root of the workspace they operate on.

**Two modes, set by the caller's need:**

- **New work (default).** No ref named — start a fresh working-copy change from the verified base (normally trunk). This is available to `ce-work` and `ce-code-review` when the user picks the worktree option.
- **Isolate an existing ref.** The caller names a PR, bookmark, tag, or commit — start from its exact verified revision. A separate JJ working-copy change can share the same parent as work in another workspace without checking out or moving the source bookmark there. Report if the target is already in use elsewhere and leave that workspace alone; for isolated edits create or reuse a separate working-copy change above the target. Do not reuse another workspace's mutable working-copy change as the editing surface.

## Step 0: Detect existing isolation

Resolve the current absolute root with `jj workspace root` (this discovery command can start from a subdirectory). If there is no JJ workspace, use the blocker path; any temporary material in that case belongs in local `.tmp/`. From the resolved root, identify the current registration and check colocation:

```bash
(cd "$workspace_root" && jj workspace list -T 'if(current_workspace, "current ") ++ name ++ " " ++ if(root, root.absolute(), "<unrecorded>") ++ "\n"')
(cd "$workspace_root" && jj git colocation status)
```

Match the current registration to the resolved path. Use the harness's session/workspace state and JJ's linked workspace layout (`.jj/repo` is a repository pointer file in a linked workspace, rather than the primary repository directory) to tell existing isolation from the primary workspace. Colocation alone does not distinguish them, and the workspace name need not be `default` or dated. If ownership, registration, or whether the workspace is already isolated is uncertain, report the blocker before creating anything.

If already isolated, report its verified path and existing name and work in place. Do not nest, rename, recreate, or convert the workspace to enforce fresh-creation rules. If the workflow requires colocation and this workspace lacks it, use the blocker path. In existing-ref mode, resolve the requested revision using Step 1. If the working copy is clean, conflict-free, disposable for this task, and not already a fresh change above that revision, use `(cd "$workspace_root" && jj new "$verified_base")`. If retargeting would leave unrelated work behind, disturb a bookmark, or violate the harness lifecycle, stop for a decision.

## Step 1: Resolve the base or target

- **New work:** Prefer the caller-approved base; otherwise identify the default branch of the verified `origin` remote or the configured JJ `trunk()` if the repository uses a different remote. If no remote is available, use the verified local default branch, falling back to local `main` if that is the repository's base. Refresh a known remote branch with `(cd "$workspace_root" && jj git fetch --remote "$base_remote" --branch "exact:$base_branch")` and resolve the corresponding remote bookmark. A missing remote or fetch failure need not abort fresh work if a verified local base for that default branch is available; disclose that it was not refreshed. For an explicitly named base, retain the requested revision and report if it cannot be verified.
- **Existing bookmark, tag, or commit:** Resolve the exact named ref. If a needed remote bookmark or tag is missing locally, use `jj git fetch` with the verified remote and `--branch` or `--tag` from the absolute source root. Stop on a missing, conflicted, or ambiguous target.
- **PR:** Resolve the base repository, head repository, branch, and full head commit ID with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr_number" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)`; pass `--repo` with the verified PR repository when the checkout is ambiguous. If the exact commit is absent, fetch the verified head branch from the remote whose URL matches the head repository. For a fork with no matching configured remote, use `jj git remote add` from the absolute source root with an unused remote name and the verified fork URL if authorized; do not reuse a remote pointing at a different repository. Confirm the fetched commit matches the PR's exact head ID. If the head moves, reverify the same PR before proceeding; if the exact head cannot be obtained, report the blocker.

Pin the resolved parent with `(cd "$workspace_root" && jj log --no-graph -r "$candidate_revision" -T 'commit_id ++ "\n"')` and require exactly one full commit ID. Preserve existing source and PR bookmarks. Carry the verified PR head repository, remote, and branch forward for the publish workflow so fixes can be pushed to the correct PR; creating a workspace does not authorize a push.

## Step 2: Select one name for new isolation

Capture the local creation date once (`date +%Y%m%d`). Form `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR, or revision. Normalize a caller-supplied name by lowercasing, replacing separators with hyphens, trimming edge hyphens, and treating any existing leading date prefix as a prefix rather than part of the slug. For example, `Fix/Email_Validation` or `20261008-fix-email-validation` becomes `20261008-fix-email-validation` on that date. PR and revision examples: `20261008-pr-214`, `20261008-review-efcb657`.

Use that same identity as the JJ workspace name and destination directory basename. Check the repository-wide registrations (`jj workspace list` from the absolute source root) and the exact destination, including dangling symlinks. Before selecting the name, append `-2`, `-3`, and so on to resolve a collision at either location. Keep the selected date, name, absolute path, and base in the caller's run record outside the target so retries and resumes reuse them across midnight. For temporary run records, use ignored local `.tmp/`. If an attempt partially created a workspace, reverify the existing registration, path, colocation, base, and run ownership before reusing it. A race or inconsistent state after selection is a blocker; do not overwrite state or silently allocate another name.

## Step 3: Create and adopt the workspace

Prefer the harness's supported colocated JJ workspace capability. Request the pinned base, selected name and matching basename, respect its placement and lifecycle contract, and verify the actual path and registration. If the harness owns workspace creation and cannot accept and verify a colocated JJ workspace with that name, report the compatibility blocker. A tool that creates only a Git worktree does not satisfy the requirement.

Use direct JJ creation only in a standalone shell or where the harness explicitly supports adopting a JJ workspace created with shell. Use the absolute destination under the established local `.tmp/` workspace parent, or `$workspace_root/.tmp/$workspace_name` when there is no existing parent layout. First ensure the root's `.tmp/` directory is ignored and the resolved parent is inside that local directory, without a symlink escaping the workspace. Check applicable ignore rules for the directory itself, including directory-only rules. If it is not ignored, ensure the repository-root `.gitignore` has an effective `/.tmp/` rule before writing temporary files there; stop if the required ignore change is unauthorized or the path already holds tracked content.

From the source workspace's absolute root, create the workspace and verify colocation from the new root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$absolute_destination") &&
  (cd "$absolute_destination" && jj git colocation status)
```

For either creation path, confirm the status explicitly says colocated. Confirm the absolute root and registration match the selected path and name (`jj workspace root` and `jj workspace list` from the created root), and verify the parent of its new working-copy change is the pinned base. Adopt the verified workspace through the harness's supported session move/adoption capability if present and permitted (for example, OpenCode's `opencode.session.move` with the verified absolute destination); in standalone use, enter that directory. A shell `cd` alone does not move a harness session.

For newly created isolation for fresh work, retain the fresh-branch intent by creating a meaningful, unused bookmark on its working-copy change: `(cd "$absolute_destination" && jj bookmark create --revision @ "$work_bookmark")`. A PR fix loop that needs a local anchor can likewise use an unused run-owned bookmark while keeping the verified remote head branch as a separate delivery target. Leave existing PR and source bookmarks in place. Report the path, registered workspace name, base or PR head, and relevant bookmark.

## Blocker path

If creation, verification, or adoption fails, including a compatibility, sandbox, or permission blocker, report the actual failure and any partial state. Do not proceed in the current workspace implicitly or retry through a different path. Offer choices such as working in the current workspace if safe, or stopping to resolve the blocker. Use the host's blocking question capability if listed; if listed but unloaded, use the host's native tool discovery to load it. Never call a user-facing question tool to discover whether it exists. If no such tool is listed or the actual question call fails, present the numbered options in chat and wait for a reply.

## Retire a workspace only when authorized

Clean up only a verified, run-owned, disposable workspace when removal is authorized. Stop workers, prove integration when required, preserve any needed recovery references, and copy required evidence to a location outside the workspace and read it back. From the target's absolute root inspect `jj status` for changes and conflicts, and compare the filesystem, including hidden paths, with `jj file list` to identify ignored or otherwise untracked content. The removal snapshot does not preserve those files; preserve anything needed before continuing. Do not remove unrelated, ambiguously owned, still-referenced, or non-disposable content.

Leave the directory and move any active harness session to a surviving workspace first. Respect harness-owned lifecycle authority and proceed only if it permits removal. From the surviving workspace's absolute root, verify the exact name in `jj workspace list` and match `(cd "$surviving_workspace_root" && jj workspace root --name "$verified_workspace_name")` to the recorded absolute target path and run ownership. Then run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")`. Verify deregistration from the surviving root and independently confirm the target path is absent, including any leftover symlink. A successful exit can still carry a deletion warning; if either check fails, preserve remaining state and report the blocker without forcing deletion or using a fallback.

Use `jj workspace forget` only when the authorized intent is to unregister while preserving files. Keep bookmark deletion separate and retain needed source, PR, best, archive, and recovery bookmarks.
