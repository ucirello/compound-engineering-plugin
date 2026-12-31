# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. Resolve `jj workspace root` from the absolute target directory; use the verified absolute root for all later JJ commands. If this session lacks a writable target but OpenCode exposes a writable JJ workspace for the named repo, verify and use that workspace. Otherwise report the blocker. Use latest JJ; never invoke Git directly. For repository-scoped GitHub CLI calls run from the verified absolute workspace and scope the call with `GIT_DIR=$(jj git root)` after checking backing-root resolution. Keep temporary state and error output under the verified ignored workspace `.tmp/`; absent JJ use local `.tmp/`.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Resolve ambiguity before implementing. **Do not edit the plan body to record progress** — use JJ commits and the task tracker. Legacy `- [ ]` / `- [x]` marks or a `status:` field are not implementation state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Bookmark.** Resolve the remote default with repository metadata (for GitHub, `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)`), or use verified local `main`/`master` evidence when there is no remote. Use `jj bookmark list --all-remotes` and `jj log -r '@ | @-'` to identify the actual working copy, its parent and any relevant bookmark. JJ has no checked-out branch: never infer which bookmark to move from name alone.

   Preserve a verified invoked feature bookmark. Otherwise create a unique feature bookmark from the work description using `jj bookmark create <name> -r <verified-parent>`. When the remote default exists, fetch it first with `jj git fetch --remote origin -b <default>`. Use the fetched default when no local commits need preserving and the working-copy diff can be preserved exactly; otherwise base work on the current verified parent. Use `jj new` only for a clean working copy, or explicitly reconcile an authorized move of dirty work before editing. Re-read the workspace, parent, bookmark and diff after any move. Never advance the default bookmark without explicit session authorization.

   **Pre-work scope.** Record `jj status`, exact working-copy diff/paths and conflict state, and whether the verified feature history contains unpublished commits (`jj log -r '<default>@origin..<verified-parent>'`; record `unknown` when the remote baseline is unavailable). Preserve those paths and commits. Incremental commits include only verified owned paths; pass every pre-work file not committed by this run as `exclude:<paths>` to shipping, and ship locally via `ce-commit` when pre-existing unpublished commits would otherwise be included (see `references/shipping-workflow.md`).
   - A unit that must edit a file that was already dirty is the one case a commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: commit those files with the user's edits included, or leave them uncommitted (an exclusion for the rest of the run, named in the final summary as unshipped). In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming it, so the user's WIP stays intact and commit-or-stash-and-rerun is a clean recovery.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use OpenCode's native task tracking when available, following `references/work-intake.md`. If unavailable, continue without simulating a task list in chat.

## Isolation and cleanup

Preserve existing verified isolation and its ownership, name and bookmarks. Ordinary inline units stay in the canonical workspace; ordinary native subagents use OpenCode-owned isolation when supported or the safe shared-workspace contract. Use `ce-worktree` when explicitly requested or when multi-PR delivery requires a separate group workspace. A cross-model transaction may create a separate run-owned JJ workspace for its bounded attempt, sharing repository history but never the canonical working copy.

For `ce-worktree` calls capture and persist the local date once. Normalize a supplied name once (or derive a meaningful kebab-case slug), prefix `YYYYMMDD-` once, and reuse across retries/resume. Use the name as the absolute destination basename; check paths and registrations and add numeric suffixes on collisions. For agent-owned creation verify the ignored `.tmp/` parent and exact base, then run:

```sh
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Verify the registration, exact `@-` base, empty working-copy diff and reported colocation before use. Do not recreate an existing workspace or bypass a failed isolation check silently.

Remove only authorized disposable run-owned workspaces; OpenCode owns lifecycle for any workspace it provisioned. Stop workers and move sessions/cwd to a surviving workspace. Verify registered name, absolute path, ownership and required integration, or explicit abandonment of the exact attempt. Pin recovery refs, copy required evidence out of the target and read it back. Inspect tracked changes, conflicts, and ignored/untracked files independently; the removal snapshot does not protect ignored or otherwise unsnapshotted content. Preserve anything unexplained. From the absolute surviving root run `jj workspace remove <verified-name>`, then verify both deregistration (`jj workspace list`) and disappearance of the exact directory. Preserve partial state on failure; no destructive fallback. `jj workspace forget` only unregisters while preserving files.
