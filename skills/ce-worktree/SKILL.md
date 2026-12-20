---
name: ce-worktree
description: Set up or reuse an isolated Jujutsu workspace for fresh work, a bookmark, a pull request, or a revision.
---

# Workspace Isolation

Keep work out of the user's main working copy. **Done when** the OpenCode session is in a verified isolated JJ workspace and the caller has its absolute path, registered name, base commit, and source bookmark or PR (if any), or receives a blocker.

## Step 0: Detect and honor existing isolation

1. Check the current OpenCode location and its workspace ownership first. Discover the absolute JJ root with `jj workspace root`, then run JJ commands from that absolute root. For example, inspect the registered names and paths without snapshotting:

   ```bash
   (cd "$workspace_root" && jj --ignore-working-copy workspace list -T 'if(current_workspace, "* ", "  ") ++ name ++ "\t" ++ if(root, root.absolute()) ++ "\n"')
   ```

2. Use the harness's ownership information and the current registration to distinguish the main workspace from an existing isolated workspace. For an ordinary JJ workspace, the main workspace holds the repository at `.jj/repo` (a directory); a linked workspace has a `.jj/repo` pointer file. The registration name alone is not proof. If the evidence is missing or contradictory, stop before creating anything.
3. Reuse verified existing isolation under its current name and path; don't nest workspaces. Check colocation with `(cd "$workspace_root" && jj --ignore-working-copy git colocation status)`. An existing workspace does not have to match the new naming convention. Do not rename, recreate, or change colocation to make it match. If the existing workspace is incompatible with the task or isn't already at the requested ref (an empty `@` directly above the exact commit counts), preserve it and use the blocker decision below. Don't change its checkout or bookmarks automatically.

## Step 1: Resolve the exact base

- **Fresh work:** Use the caller's explicit base, otherwise the verified default bookmark of the repository's configured upstream. If the repository has no usable upstream default, use a verified local trunk (such as `main` when that is the project's trunk). Refresh the exact upstream bookmark with `jj git fetch` when authorized and safe for existing local bookmarks. Missing network access, remotes, or upstream refs do not preclude fresh work from the verified local equivalent; report that fallback and never silently substitute for an explicit ref.
- **Bookmark, tag, or revision:** Resolve the requested ref exactly to one commit. If it is missing locally and the caller authorized fetching, fetch only the matching bookmark or tag from the verified remote using `jj git fetch`. Don't pick a different ref on failure. A JJ workspace starts with its own working-copy change above the selected commit; the source bookmark can stay where it is even if another workspace uses it.
- **PR:** Verify the base repository, head repository (which may be a fork), head bookmark, and exact head commit. For example, from the source root, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "$pr" --repo "$base_repo" --json headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,url)`. If the exact commit isn't already present, fetch the head bookmark from the verified head repository with `(cd "$workspace_root" && jj git fetch --remote "exact:$head_remote" --branch "exact:$head_bookmark")`, without repointing an existing remote. Verify the resulting commit against the PR head and recheck the PR if the fetch disagrees; don't substitute the base repository's branch, a merge ref, or a stale local branch. If the exact head can't be obtained or the fork's identity is unclear, stop. Return the actual head bookmark and remote for any authorized PR follow-up so the caller does not publish fixes to a workspace-named branch or to the base repository.

Resolve the selected ref from the absolute source root (e.g. `(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r "$ref" -T 'commit_id ++ "\n"')`), and record the single full commit ID as `base`. Creation does not create, rename, delete, or repoint existing PR or source bookmarks. For any fetch, check tracking first: if refreshing an existing remote would move a local bookmark or rewrite other work, use the exact commit already present or a separately authorized fetch route that preserves existing local refs and work; otherwise report the blocker.

## Step 2: Select one dated workspace identity

1. For a new workspace, capture the local creation date once with `date +%Y%m%d`. Use `YYYYMMDD-<meaningful-kebab-case-slug>`, with a slug derived from the task, PR, or revision: `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`. Treat a caller-supplied name as a slug, not a path: strip any existing leading date prefix, lowercase it, collapse separators and other non-alphanumeric runs to a single hyphen, and trim leading/trailing hyphens. For example, `20261008-Fix/Email Validation` becomes `20261008-fix-email-validation` on that date. If normalization leaves nothing meaningful, use the task, PR, or revision instead. A previously selected identity in the run record is reused as-is.
2. Use that exact name for both the JJ registration and the absolute destination's basename. Keep the caller's verified, owned workspace parent under the source root's ignored `.tmp/` (default: `$workspace_root/.tmp/workspace`). Confirm `.tmp/` is ignored and the destination isn't tracked before creating anything. If the ignore rule is missing, add `.tmp/` to `.gitignore` only when authorized; otherwise report the blocker. Do not use system temp directories, including on failure.
3. Before selecting a name, check both JJ workspace registrations and the destination filesystem, including symlinks and other non-directory entries. Use the first candidate free in both places; if the initial name collides, append `-2`, `-3`, and so on. Record the chosen date, name, destination, verified base, and lifecycle owner in the run's handoff or receipt under ignored `.tmp/` outside the destination **before** attempting creation. Retries and resumes use that identity even after midnight. If an attempt leaves a partial workspace or a race claims the selected identity, inspect the recorded path and registration. Resume only a verified matching workspace owned by the run; otherwise retain the state and report the collision or mismatch. Don't overwrite it or silently allocate another identity.

## Step 3: Create, verify, and adopt

- **Prefer a native harness workspace capability.** If provided, request a colocated JJ workspace with the recorded name, absolute destination, and exact base. Follow its ownership and adoption contract. If it cannot create a workspace with those properties or the requested permissions are denied, report a blocker. Don't bypass the tool with a shell workspace.
- **Use JJ directly when the harness has no creation capability and can adopt the result.** Establish an authorized way to move the current OpenCode session before creating anything. Use the available native session move capability (for example, OpenCode's `session.move` with the absolute destination), or the caller's supported adoption mechanism. A shell `cd` alone doesn't adopt the workspace.

  ```bash
  (cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
  ```

From the new workspace's absolute root, verify that `jj workspace root` equals the physical destination, `jj workspace list` identifies the expected registration, `jj log` shows the exact verified base as the single parent of `@`, and `(cd "$destination" && jj git colocation status)` explicitly reports colocation. Confirm that the session has adopted that root before continuing work. When verifying or adopting fails, retain the partial state and report exactly what succeeded and what remains.

**Blocker decision:** When requested isolation is unavailable, don't proceed in a different workspace. Report the reason and offer applicable choices, such as explicitly authorizing use of the current workspace or stopping to resolve the blocker. Use a blocking question capability already listed by the host (load it with host tool discovery if needed). If none is available or a real question call fails, present numbered options in chat and wait. Don't retry a denied operation via another tool or guess an alternative path.

## Retiring a workspace

Only retire a verified run-owned workspace when the caller or workflow authorizes deleting its files. Completion alone isn't authorization. For harness-owned isolation, honor its lifecycle authority; proceed only through an authorized lifecycle path that supports JJ-owned removal.

1. Stop workers and consumers. Verify the exact registered name, canonical absolute path, and run ownership using the receipt, JJ registration and the target's own root. Verify integration when the workflow requires it. Never remove a workspace with unknown ownership, active references, or content that isn't disposable.
2. Inspect `jj status`, `jj diff`, and `jj resolve --list` from the target's absolute root. Compare a filesystem inventory (including hidden files) against `jj file list` to account for ignored and untracked files. Removal snapshots the working copy, but that snapshot does not protect ignored files or files left untracked. Preserve recoverable refs for any state that must survive; copy required evidence and any out-of-snapshot files that must survive to an owned location outside the target under local `.tmp/`, then read them back and confirm the refs resolve. Block removal if content or conflicts remain unaccounted for.
3. Move the active OpenCode session and command working directory to a surviving workspace outside the target. From that surviving absolute root, remove only the verified registration:

   ```bash
   (cd "$surviving_root" && jj workspace remove -- "$verified_workspace_name")
   ```

4. Check both that the registration is gone (`jj workspace list` from the surviving root) and that the exact target path no longer exists, including as a symlink. A successful exit can still leave files after a deletion warning. If either check fails, retain remaining state and report the blocker; don't force-delete the directory or run separate backend cleanup. Keep bookmark deletion a separate decision and preserve best, archive, recovery, and still-needed references.

Use `jj workspace forget` from a verified surviving root only for an authorized **unregister-only** operation that must leave the files in place.

See the [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and [JJ for Git experts](https://docs.jj-vcs.dev/latest/git-experts/).
