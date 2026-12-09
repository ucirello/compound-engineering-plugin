# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. Confirm the workspace with `jj workspace root`; resolve its absolute root and run every subsequent workspace-scoped command there, e.g. `(cd "$workspace_root" && jj status)`. For repo-scoped GitHub CLI calls use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`; verify root acquisition before mutation. If the user named a repository and OpenCode exposes a writable remote JJ workspace, it may be canonical for verification, commits and handoff. Otherwise report that repo-local writes are blocked.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ commits and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Branch.** Determine the remote default via repository metadata (for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh repo view --json defaultBranchRef)`). Otherwise use `main` or `master` when verified. Inspect `jj bookmark list --all-remotes` and bookmarks on `@` and `@-`; an empty `@` is normally the editable layer above the task head. Verify the task bookmark by repository evidence rather than assuming a current branch.

   If on the default or without a verified feature bookmark, choose a fresh feature bookmark named from the plan. Fetch the exact default with `(cd "$workspace_root" && jj git fetch --remote "exact:$remote" --branch "exact:$default")` when the remote and its default bookmark are verified. Use that fetched revision when there are no task-head commits beyond it; retain the verified local head when local commits must stay visible or there is no remote. On a clean workspace start an editable change with `jj new <verified-base>`. If the working copy is dirty, preserve its edits; rebase only that editable change onto the verified base when safe and conflict-free, otherwise stop and preserve state. Never rewrite a bookmark on the real default: if it targets a dirty `@`, protect that state and resolve the ambiguity before editing. Create the feature bookmark on the verified base, not on unrelated working-copy dirt. Verify bookmark and parent with `jj bookmark list` and `jj log` before edits.

   Otherwise continue on the invoked feature bookmark without renaming it or asking. Interactive workspace moves use `ce-worktree` only when the user asked for one or `references/multi-pr-delivery.md` needs a separate group session. Native worker isolation follows the rules below. Commit on the real default only when the user explicitly authorized it.

   **Pre-work scope.** Before moving or editing, record `jj status`, `jj diff --name-only`, any files left untracked, and `jj log -r "<verified-remote-default>..<verified-task-head>"` (unknown without a remote). Pre-existing work stays intact and outside publication.
   - Incremental commits use only owned paths. Pass every pre-work path the run did not commit as `exclude:<paths>`; ship locally via `ce-commit` when pre-existing unpushed commits are on the task bookmark (`references/shipping-workflow.md`).
   - If a unit must edit a file that was already dirty, standalone mode asks once at the first commit whether to include those files with the user's edits or leave them uncommitted. Return-to-Caller Mode does not edit those files or ask; return `status: blocked` and name the collision.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.

## Isolated execution and cleanup

Detect isolation before creating anything. Reuse verified existing isolation under its existing name; do not rename, recreate or modify it to meet new-creation rules. Ordinary native worker isolation stays OpenCode-owned; request supported colocated JJ isolation and honor the tool's adoption and lifecycle contract. Verify from the isolated absolute root with `jj git colocation status` and confirm its repository, registered name and exact base (an empty `@` above the pinned base is expected). A missing capability, denied permission, mismatched base or failed colocation takes the safe decision path in the execution strategy or cross-model contract.

For a new workspace requested through `ce-worktree`, follow its naming, adoption and base-selection contract. Capture the local date once; normalize any caller name without double-prefixing to one `YYYYMMDD-<meaningful-kebab-case-slug>` identity (e.g. `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`), preserving PR/source bookmarks. Use that identity as both registration and destination basename under the existing local `.tmp/` parent; check both registrations and destinations, adding `-2`, `-3`, etc. as needed and retaining the chosen identity on retry or resume. Request and verify it for harness creation; unsupported naming is a blocker. Only when the workflow owns explicit creation (e.g. isolated cross-model units) and native adoption is supported, use:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

See [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Stop the worker and move any active OpenCode session to a surviving workspace before removal. Confirm cleanup authority, exact registration, absolute path and run ownership; prove integration when required and pin recovery refs. Inspect changes, conflicts, ignored files and files left untracked; preserve any non-disposable content. Copy and read back required evidence outside the target. If the harness owns cleanup, use its lifecycle. When this run owns destructive removal, run `(cd "$surviving_root" && jj workspace remove "$verified_name")`, then independently verify deregistration and directory disappearance. `jj workspace forget` is only for unregistering while preserving files. On failure retain remaining state and report; do not force-delete or remove any unrelated or still-referenced assets. Bookmark cleanup is separate; keep needed recovery references.
