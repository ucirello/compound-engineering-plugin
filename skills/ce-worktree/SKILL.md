---
name: ce-worktree
description: Set up or reuse an isolated Jujutsu workspace for new work or for an existing bookmark, PR, or revision. Use when starting isolated work or isolating an existing ref.
---

# Workspace Isolation

**Done when:** the caller is working in a verified isolated JJ workspace and has its registered name, absolute path, and base or target revision, or has received a blocker.

**Order:** detect existing isolation → prefer compatible harness-native creation → manually create only with supported adoption. Run JJ from the absolute root of the workspace each command targets.

## 1. Detect existing isolation

Resolve the absolute workspace root with `jj workspace root`. From that root, inspect registrations with `jj workspace list -T 'name ++ "\t" ++ root ++ "\t" ++ current_workspace ++ "\n"'`. Match the current registration to the resolved path, and check the harness's session metadata for preexisting isolation. A name alone does not establish whether this is the primary checkout. If the location, registration, or harness ownership is unclear, stop and report it before creating anything.

For existing isolation, verify `jj git colocation status` from that root. Keep its registered name, path, working-copy state, and bookmarks. For new work with no explicit base, reuse it as-is. If the caller specifies a base or target, resolve it as below and verify that the working copy is already at that revision or has it as its sole parent. If colocation is missing or the workspace is at a different base, report the mismatch through the decision path below. Do not switch revisions, retrofit colocation, rename, or nest a workspace to satisfy the request.

## 2. Resolve the exact base or target

- **New work:** use the caller's requested base, otherwise the repository's verified trunk. Prefer the configured default remote's default bookmark and refresh that exact bookmark using the fetch safeguards below. If the refresh is unavailable, disclose it and use a verified local copy of that same base if available. With no configured default, use the repository's documented trunk (or `main` if that is the verified default); stop if the choice is ambiguous.
- **Bookmark, tag, or revision:** resolve the exact named target. Where local and remote bookmarks disagree, use the caller's intended target or report the ambiguity. A bookmark being used in another workspace is not a conflict: JJ creates a distinct working-copy commit from the specified revision. Keep the source bookmark unchanged.
- **PR:** read the PR's `headRefOid`, `headRefName`, `headRepository`, `headRepositoryOwner`, and `isCrossRepository` with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)`. Use the exact verified head commit if present. Otherwise fetch the exact head bookmark from the verified head repository, using the fork for a cross-repository PR. Verify the fetched commit matches the requested head SHA. If the head moved, the repository is inaccessible, or the exact SHA is unavailable, stop and report it rather than using the base, a merge ref, or a different head. Record the verified head repository and bookmark for any later delivery.

When fetching a base or PR, preserve existing PR and source bookmarks. A tracked remote bookmark can update its local counterpart on fetch, so use a uniquely named fetch remote at the verified URL if refreshing an existing remote would alter a protected bookmark. Never repoint an existing remote or track the fetch bookmark. Fetch only the exact bookmark with `jj --config git.abandon-unreachable-commits=false git fetch --remote "exact:$remote" --branch "exact:$bookmark"` and resolve the fetched remote bookmark, not a same-named local bookmark.

Pin the selected base to a single full commit ID, for example `jj log --no-graph -r "$revision" -T 'commit_id ++ "\n"'`. Require one result and resolve any conflicted or ambiguous ref before creation. When reusing an existing workspace, verify against the pinned revision and report the result without continuing to creation. Workspace identity is independent of bookmarks; a later delivery workflow owns any separate bookmark creation or movement.

## 3. Select one name and destination

For new creation only, capture the local date once with `date +%Y%m%d`. Normalize a task description, PR, revision, or caller-supplied name to a meaningful lowercase kebab-case slug. Strip an existing `YYYYMMDD-` prefix from caller input before applying the captured date. For example, on 2026-10-08:

| Input | Workspace name and destination basename |
|---|---|
| Fix email validation | `20261008-fix-email-validation` |
| PR 214 | `20261008-pr-214` |
| Review revision `efcb657` | `20261008-review-efcb657` |
| Caller name `20261007-Refresh_Reports` | `20261008-refresh-reports` |

Use the same dated identity for the JJ name and directory basename, under the existing absolute local `.tmp/` workspace parent (use `$workspace_root/.tmp/workspace` if there is no established layout). Verify the parent resolves inside the source workspace and is ignored and free of tracked content before creating anything. Keep temporary and error artifacts under that workspace's ignored `.tmp/`.

Check both JJ registrations and destination paths, including symlinks, before choosing the name. On a collision with another workspace or any occupied path, try `-2`, then `-3`, and so on. Record the chosen name, absolute destination, verified base ID, and run ownership in resumable state before attempting creation. Keep them on retry or resume, even across midnight. If a previous attempt partially succeeded, inspect the exact registration and path before retrying; never overwrite or silently choose a new destination.

## 4. Create, verify, and adopt

If a harness-native tool can create a colocated JJ workspace with the selected name, destination, and exact base, use it. Check its documented capability before invoking it; if it can only create a different kind of workspace or cannot honor the required inputs, report the compatibility blocker. Respect the harness's lifecycle and ownership.

When no harness-native creation applies and the environment supports manual creation and adoption, create from the source workspace's absolute root with:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$destination")
```

In either case, verify that the new workspace is registered under the exact selected name at the exact absolute destination, and that its new working-copy commit has the verified base as its parent. From the new root, verify colocation explicitly:

```bash
(cd "$destination" && jj git colocation status)
```

Adopt through the harness's supported session move when applicable (in a plain terminal, work from the verified root). Report the exact name, path, and base or target. If creation, verification, or adoption fails, report any partial state and stop. Do not work in the source checkout without permission or try another location automatically.

**Decision path:** Explain the blocker and offer to stop and resolve it or work in the current workspace if the user explicitly approves. Use the host's blocking question capability if listed; discover it if listed but unloaded. If unavailable or the call fails, present the options and wait for a reply. Do not use a question call as a capability probe.

## Retire an authorized run-owned workspace

Completion alone does not authorize cleanup. Respect the harness's ownership and retirement contract; when that contract requires the harness to handle removal, use its supported path rather than deleting behind it.

1. Stop workers and other activity in the target. Move any active harness session to a surviving workspace via the supported session move, and leave the target directory in all shells used for cleanup.
2. Verify the target's exact registered name, canonical absolute path, and run ownership against the creation record and current registrations. Verify the target is no longer in use. Inspect `jj status`, the tracked diff, and conflicts from the target's absolute root. Inventory filesystem content as well, including ignored and untracked files that JJ's removal snapshot does not protect. Stop on unrelated, ambiguously owned, or non-disposable content.
3. Prove integration when required by the workflow. Keep needed PR, source, best, archive, and recovery bookmarks; create an authorized recovery reference for any state that must remain reachable. Copy required evidence to an ignored local `.tmp/` directory under a surviving workspace, outside the target, and read it back before removal.
4. For authorized manual removal, recheck the identity and run from the surviving workspace's absolute root:

   ```bash
   (cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
   ```

5. Verify both that the registration is gone and that the exact directory path has disappeared. Treat warnings, failures, or partial cleanup as blockers; report what remains and preserve it for recovery. Do not force-delete the path. Bookmark deletion is a separate action requiring its own authorization.

Use `jj workspace forget` only when the intended operation is to unregister a workspace and preserve its files.
