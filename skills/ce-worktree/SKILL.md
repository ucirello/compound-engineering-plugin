---
name: ce-worktree
description: Set up or reuse an isolated colocated JJ workspace for new work or a specified bookmark, PR, tag, or commit.
---

# Workspace Isolation

**Done when:** the session is working in a verified isolated workspace and its absolute path, workspace name, and current revision or verified starting revision have been reported, or a blocker has been reported.

Run repository commands with the intended workspace's absolute root as the working directory. `jj -R` does not change the working directory.

## 1. Detect existing isolation

Use `jj root`, `jj workspace list`, and the harness's session/workspace information to establish the current root, registered workspace name, and whether it is already isolated. Verify colocation with `jj git colocation status` from that root; colocation alone does not establish isolation.

Reuse verified isolation in place under its existing name, including older names. If a target was requested and is already in use elsewhere, report its path and confirm which workspace the caller intends to use. If the target differs from the current revision, only switch this workspace after confirming the requested target and that doing so will preserve its existing work. Never nest a new workspace just because the current isolated workspace has a different name. If verification or compatibility fails, report the blocker without renaming or replacing the existing workspace.

## 2. Resolve the starting revision and reserve the identity

- **New work:** resolve the caller's base, or the repository's verified trunk (for example, `trunk()` if correctly configured). Do not guess a default branch.
- **Existing bookmark, tag, or commit:** resolve the exact requested ref to one commit. Do not move the source bookmark.
- **PR:** confirm the intended repository and PR head SHA, source repository, and source branch via repository-scoped `gh pr view`. Use the exact head SHA if it is already available locally. Otherwise, use a supported JJ fetch from the verified source remote only if existing PR/source bookmarks can be preserved. Verify the exact SHA in JJ after fetching; a branch tip may have moved. If the head cannot be verified or fetched safely, report the blocker. Workspace creation does not grant permission to publish or update a PR.

For every repository-scoped `gh` call, obtain the Git directory from the intended root and stop if lookup fails or is empty. For example, from that root:

```bash
git_dir=$(jj git root) && test -n "$git_dir" &&
  GIT_DIR="$git_dir" gh pr view "$pr_number" --repo "$verified_repository" \
    --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository
```

Resolve the base with `jj log -r "$target" --no-graph -T 'commit_id ++ "\n"'` and require exactly one commit ID. Pin that ID for creation.

For a new workspace, capture the local date once (`date +%Y%m%d`). Derive a meaningful kebab-case slug from the work, PR, or revision, including when normalizing a caller-selected name. Use `YYYYMMDD-meaningful-kebab-slug` (for example, `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`); avoid double-prefixing a supplied dated name. Check `jj workspace list` and the intended destination path, including dangling symlinks. If occupied by unrelated state, try `-2`, `-3`, and so on. The final name must match the destination basename. Retain the chosen name, date, absolute destination, and pinned base in run state across retries and resumes. After an ambiguous failure, recheck both registration and path before retrying; reuse only verified state belonging to this run. A newly confirmed collision requires a fresh collision check before choosing the next suffix.

## 3. Create and adopt the workspace

Prefer the harness's native lifecycle when it can create and track a colocated JJ workspace with the required name, path, and base. Verify its result before adoption. An advertised worktree tool does not establish JJ support. If the harness owns creation but cannot meet these requirements, report the compatibility blocker. Do not create a parallel workspace behind the harness.

Where direct management is supported, use an ignored local `.tmp/` parent (for example `.tmp/rocketclaw/`) inside the source repository. Confirm the applicable ignore rules cover the chosen parent and contents and use `jj file list` to check that the path is not already tracked. If no suitable parent exists, report the blocker. Keep local scratch and diagnostics under `.tmp/` as well.

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

From the destination, verify that `jj root` matches the absolute destination, `jj workspace list` shows the expected registration, colocation is enabled, and the working-copy commit starts from the pinned base. Adopt the workspace with the harness's supported session operation where applicable (for example, OpenCode's session move); verify the session's working directory before proceeding. Report the destination, name, and base.

If creation, verification, or adoption fails, report the failed step and any partial registration or directory. For a sandbox or permission failure, use the host's blocking question capability, if available, to ask whether to stop or continue in the current workspace. Otherwise ask in chat and wait. Do not proceed without the caller's choice.

## Authorized cleanup

Stop workers using the target, and move active sessions and tool working directories to a surviving workspace before cleanup. Use the harness's supported removal lifecycle for harness-owned state; if it cannot safely remove the JJ workspace, report the blocker.

From the surviving root, verify that the registered name and absolute path match the workspace owned by this run and that its work is integrated where required. From the verified target root, use `jj status` to inspect changes and conflicts, and compare a filesystem inventory (including hidden files) with `jj file list` to identify ignored or otherwise untracked files. Preserve recovery references and copy required evidence to a surviving location under local `.tmp/`; read it back before removal. Leave the workspace in place if ownership, integration, file disposition, or recovery is uncertain.

Where direct removal is supported, run from the surviving workspace root:

```bash
(cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
```

JJ snapshots tracked work during removal and deletes the directory; the snapshot does not preserve ignored or remaining untracked files. Verify separately that the name is absent from `jj workspace list` and that the absolute target path is gone. If either check fails, report what remains and retain recovery state. `jj workspace forget` is unregister-only: use it only when intentionally preserving the directory and verify/report that outcome. Bookmark deletion is a separate decision.
