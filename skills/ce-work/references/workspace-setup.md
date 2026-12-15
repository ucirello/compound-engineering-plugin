# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. If this session has no writable workspace, but the user named a repository and OpenCode exposes a remote repo-work surface with a writable JJ workspace, treat that workspace as canonical. Otherwise report the blocker. Resolve the workspace root to an absolute path; run every JJ command from its target root, e.g. `(cd "$workspace_root" && jj status)`. Use [JJ workspace documentation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/).

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ history and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Bookmark.** Determine the remote default from repository metadata, e.g. `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)`. Otherwise use a verified `main` or `master` when one exists. Inspect JJ bookmarks and commits at both `@` and its parent `@-`; the empty working-copy tip itself is not a branch. Resolve the exact intended feature bookmark and remote association before moving it.

   If on the default or no feature bookmark is verifiable, create a feature bookmark named from the plan or work description. With a verified remote/default, fetch it with `jj git fetch --remote "$remote" --branch "exact:$default"` and resolve its full commit ID. Start from that exact revision when there are no local-only commits, or from the local committed tip when local history must stay visible or there is no remote. Preserve any in-progress change: when advancing to the remote base would require rebasing dirt, inspect and reconcile safely first; stop on conflict or uncertain ownership. Create a new working-copy change on the verified base when the current change is clean, and create the feature bookmark without moving the default. Verify its target and move only that bookmark to each accepted canonical commit.

   Otherwise continue on the invoked feature bookmark. For a user-requested workspace, load `ce-worktree`; use the isolation rules below for authorized multi-PR groups and model-specific units. Commit on the default only when the user explicitly authorized that in this session.

   **Pre-work scope.** Before editing, record `jj status` and `jj diff --summary` plus an inventory of ignored and untracked files. Record whether the committed tip carries commits not on the remote default using `jj log -r "$remote_base..$committed_tip"` with verified IDs ("unknown" without a remote). Preserve this set across feature placement. Enforce this without asking the user to choose:
   - Incremental commits are limited to work-owned paths, so untouched WIP remains in the working-copy change. The standalone handoff passes every pre-work file this run did not commit as `exclude:<paths>`, and ships locally via `ce-commit` when pre-existing unpushed commits are on the feature bookmark (`references/shipping-workflow.md`).
   - A unit that must edit a file that was already dirty is the one case a commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: commit those files with the user's edits included, or leave them uncommitted (an exclusion for the rest of the run, named in the final summary as unshipped). In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming it and leave the user's work intact. To recover, the caller can describe or split the existing work into a separate JJ change, then rerun once the conflicting edits are safely preserved and the target file is clean relative to the intended base. Move existing work aside only with authorization and verify its recovery reference before rerunning.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.

## Isolated workspaces and retirement

Detect existing isolation first. Reuse it under its verified name when compatible; do not rename or recreate it or change existing PR/source bookmarks. When OpenCode supplies isolation, use only its supported colocated JJ mechanism and verify its name, root and base. Honor its ownership; move/adopt the session through the supported OpenCode workspace/session interface and confirm its location before further edits. An unsupported colocation or naming capability is a compatibility blocker; use the existing safe shared/serial decision where permitted.

For new `ce-worktree` workspaces, including caller-selected names for PR groups or model-specific units, capture the local date once and use `YYYYMMDD-<meaningful-kebab-case-slug>` (e.g. `20261008-fix-email-validation`, `20261008-pr-214`, `20261008-review-efcb657`). Normalize task-, PR- or revision-derived input and strip an existing date prefix before adding the captured date; preserve the chosen identity across retries, resumes and midnight. Use the same identity for registration and destination basename under the existing absolute local `.tmp/` parent. Check registrations and destination existence; append `-2`, `-3`, etc. for collisions without overwriting. From the verified source and base:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify the registration, absolute root, exact parent revision and colocation before work. Do not create a parallel workspace from uncommitted dependencies. Keep scratch paths local under the relevant workspace's `.tmp/`.

For an authorized run-owned retirement, stop workers and leave the target; move any active OpenCode session to a verified surviving workspace first. Verify target registration, exact absolute path and ownership; prove integration, preserve recovery references, and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, ignored and untracked files: removal snapshots the working-copy change but does not protect ignored or still-untracked files. Preserve ambiguous, unrelated, still-referenced or non-disposable state; completion alone does not authorize deletion, and harness-owned removal follows the harness's lifecycle contract. When eligible, use `(cd "$surviving_root" && jj workspace remove "$verified_name")`, then verify both deregistration and directory disappearance. On failure or incomplete cleanup, preserve remaining state and report the blocker. Use `jj workspace forget` from the surviving root only for unregistering while preserving files. Keep bookmark deletion separate; retain recovery and still-needed bookmarks.
