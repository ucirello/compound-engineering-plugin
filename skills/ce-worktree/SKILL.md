---
name: ce-worktree
description: Use an isolated JJ workspace for fresh work or for an existing bookmark, PR, tag, or commit. Reuse existing isolation when it meets the task's requirements.
---

# Workspace Isolation

**Done when:** the caller can work in verified isolation and has its absolute path, registered JJ workspace name, base revision, and relevant bookmark or PR head, or has been told what blocks isolation.

## 1. Detect existing isolation

Determine the source's absolute root with `jj workspace root`; run subsequent repository commands with the relevant workspace's absolute root as the working directory. Check the current harness session's workspace record and `(cd "$workspace_root" && jj --ignore-working-copy workspace list -T 'name ++ " " ++ root ++ "\n"')` for the registration matching that root. A linked JJ workspace has a `.jj/repo` pointer file to the shared repository; the primary workspace has a `.jj/repo` directory. Use the registration and linked layout to detect existing isolation even when it wasn't created by the harness. A non-default name can be a renamed primary workspace; colocation alone does not prove isolation or harness ownership. If reported isolation or the workspace layout cannot be verified, treat it as a compatibility blocker.

When already isolated, work in place under the verified existing name, even if it predates the naming rule below. Check colocation with `jj git colocation status`. If colocation is missing or the harness cannot use the workspace, report the compatibility blocker; don't rename, convert, or nest a workspace.

## 2. Resolve the exact starting revision

- **Fresh work:** resolve the caller's chosen base or the repository's trunk. Prefer the verified default branch of `origin`, refreshing that branch with `jj git fetch --remote origin --branch "$base_branch"` when available. A missing remote or failed fetch does not block use of a verified local copy of the same base; report that the base was not refreshed. If the repository has no configured default, use `main` only after verifying it. The separate JJ working-copy change is the starting point for work; a publication bookmark is a separate decision.
- **Existing bookmark, tag, or commit:** resolve the exact named revision to a single commit ID. JJ can start independent changes from the same revision in multiple workspaces; it does not require moving the bookmark or changing the other workspace.
- **PR:** verify the head repository, branch, and commit ID with repository-scoped `gh` from the source root, e.g. `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr_number" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository,url)`. If the exact head is not local, use `jj git fetch` for the verified head branch from a named remote matching the head repository, including the fork when applicable. Configure a fork remote only if authorized. Verify that the fetched head matches the recorded commit ID; stop if it cannot be resolved or the PR moved during resolution. Preserve existing PR and source bookmarks. Record the publication remote, branch, and starting commit for an authorized follow-up that updates the same PR; the workspace name is never a PR push target.

For an existing isolated workspace, resume work in place when it already meets the caller's needs. An empty working-copy change directly on the requested base is already aligned. If alignment is needed, inspect tracked changes, conflicts, and files outside tracking (including ignored files) first. Only with a clean disposable working copy, no risk to local files, and authority to align it, start a fresh change on the verified base with `(cd "$workspace_root" && jj new "$verified_base")`. If the current workspace contains work or alignment is uncertain, report the blocker rather than displacing work.

## 3. Select a name and create if needed

1. Capture the local date once with `date +%Y%m%d`. Form `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR, or revision. Normalize caller-supplied names to lowercase words separated by single hyphens; strip any supplied date prefix before applying the captured date. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`.
2. Use the exact same identity for the workspace name and the destination basename under the source root's ignored local `.tmp/` hierarchy. Confirm the intended directory is ignored using the repository's ignore rules, and that the parent resolves under the source root without symlink escapes. If an ignore rule is missing, arrange the `.tmp/` ignore rule before creating anything; stop if that cannot be done. Check both exact JJ registrations and destination filesystem entries (including symlinks). For an unrelated collision, try `-2`, then `-3`, and so on, using the same date and slug. Record the chosen name, destination, and verified base in resumable run state under the source root's ignored `.tmp/`, outside the destination. Reuse them on ordinary retries and resumes, even across midnight. If creation reports a collision, recheck both sources: adopt a verified workspace from this run, advance the suffix only for a proven unrelated collision with no partial state from this run, or report ambiguity. Never overwrite or blindly retry partial creation.
3. Prefer the harness's supported colocated JJ workspace primitive. Request the verified base, exact selected name and absolute destination; use the harness's supported adoption path and record the session and lifecycle owner. If a native workspace primitive exists but cannot honor JJ colocation, the prescribed name or destination, or the exact base, report that compatibility blocker. Do not bypass it with a shell-created workspace.
4. If there is no native creation primitive, fall back to JJ only when the harness supports adopting that workspace (or when working directly without a harness). From the source root:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$destination")
   ```

5. In the destination, verify `jj workspace root`, the exact registered workspace name, the starting revision (`@-` for a fresh workspace), and `jj git colocation status`. Confirm the name equals the destination basename. Move the harness session to the verified absolute root via its supported mechanism, if needed, and confirm the session is operating there before reporting success. Record the verified name, root, and whether this run or the harness owns the workspace.

For fresh work that requests a branch, create a new meaningful local JJ bookmark at the new working-copy change after verifying isolation and checking that the bookmark name is unused. Keep the bookmark name independent of the dated workspace identity. Never move an existing bookmark to satisfy a fresh-branch request.

If creation, verification, or session adoption fails, report the concrete blocker; don't proceed in the current checkout or retry another path automatically. Use the host's blocking question capability, if available, when offering the choice to explicitly work in the current checkout or stop and resolve the blocker. Discover a listed but unloaded capability through the host's tool discovery. If unavailable or the question call fails, present the options in chat and wait.

## 4. Retire an authorized run-owned workspace

Completion by itself does not authorize deletion. Respect harness lifecycle ownership; never independently remove a harness-owned, unrelated, ambiguously owned, or still-referenced workspace.

1. Stop workers using the target. Leave the directory and move any active harness session to a verified surviving workspace. Confirm the exact target registration and absolute path against the recorded creation ownership and the target's JJ root and identity. If any of these no longer match, stop.
2. Prove integration when required by the caller, retain recovery references, and copy required results or evidence to a surviving location outside the target; read them back there. Inspect `jj status` from the target root for tracked changes and conflicts, and compare an on-disk inventory (including hidden paths, without following symlinks) against `jj file list -r @` for ignored or untracked content. Removal snapshots the working copy, but that snapshot does not protect ignored or untracked files. Stop if unresolved conflicts or non-disposable content remain, ownership or authority is unclear, or the required integration or recovery evidence is missing.
3. From the surviving workspace's absolute root, run `(cd "$surviving_root" && jj workspace remove "$verified_workspace_name")`. Verify both deregistration with `jj workspace list` and disappearance of the recorded directory. A warning can leave files behind even when the command exits successfully. Report incomplete cleanup and retain any remaining state; never force-delete it. Keep bookmark deletion separate and retain bookmarks needed for recovery or publication.

Use `jj workspace forget` only for authorized unregister-only operations intended to preserve the directory and its files.

See the [JJ workspace command reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).
