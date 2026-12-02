# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. Confirm its absolute root with `jj workspace root` and run subsequent JJ commands with that root as cwd. If this session has no writable workspace but exposes authorized remote work with a writable JJ workspace, use that as canonical. Otherwise report that no writable workspace is available; do not synthesize changes elsewhere. Consult the [JJ Git command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in git commits and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Branch.** Resolve the default from verified repository metadata; for GitHub, first resolve `git_dir=$(jj git root)` successfully from the target root, then run `GIT_DIR="$git_dir" gh repo view --json defaultBranchRef`. Otherwise use `main` or `master` when one exists. Inspect `jj log -r '@ | @-'` and `jj bookmark list --all-remotes` to resolve the current bookmark and its remote. An empty `@` may sit directly above the bookmarked commit.

   On the default bookmark, detached, or uncertain, choose a fresh feature bookmark from the plan or work description. When the verified remote default exists, use `jj git fetch --remote origin --branch <default>`. If there are no unique committed local changes, rebase only the mutable, unbookmarked working change with `jj rebase -r @ --onto <verified-default-commit>` if necessary, preserving its edits and stopping on conflicts. Otherwise retain local history or the no-remote base. If `@` already represents a pre-existing committed change, preserve it and start on its child with `jj new <verified-base>`; do not re-describe or rebase that change. Create and verify the new bookmark at the current working change's parent, then advance only that bookmark as units commit. Never move the real default bookmark without explicit authorization.

   Otherwise continue on the invoked branch without renaming it or asking. Use a worktree only when the user asked for one this session (`ce-worktree`) or when `references/multi-pr-delivery.md` builds a PR group in its own checkout or session, and commit on the default branch only when the user explicitly authorized that in this session.

   **Pre-work scope.** Before any bookmark/base change or edit, capture `jj status` and `jj diff --summary` and reconcile configured snapshot exclusions with the actual file inventory so existing unsnapshotted paths are known. Check `jj log -r '<default>@origin..@-'` for pre-existing committed work ("unknown" without a verified remote); inspect `@` too if it is an already-described change. Record these paths and commits. Preserve them through any relocation.
   - Incremental commits use literal work-owned path filesets, so untouched WIP remains in the working change; the standalone handoff passes every pre-work file this run did not commit as `exclude:<paths>`, and ships locally via `ce-commit` when pre-existing unpushed commits are on the branch (`references/shipping-workflow.md`).
   - A unit that must edit a file that was already dirty is the one case a commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: commit those files with the user's edits included, or leave them uncommitted (an exclusion for the rest of the run, named in the final summary as unshipped). In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming it, so the user's WIP stays intact and commit-or-stash-and-rerun is a clean recovery.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.
