# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. Resolve its absolute root with `jj workspace root` and run workspace-scoped commands from that root. If this session has no writable workspace, but the user named a repository and the harness exposes a remote repo-work surface with a writable JJ workspace, use it as canonical for verification, commits, and handoff. Otherwise report that no writable workspace is available; do not synthesize file changes from a non-repo scratch directory.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ commits and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Bookmark.** Determine the remote default from verified host repository metadata; for GitHub use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)`. Otherwise use an existing `main` or `master` when unambiguous. Inspect `jj bookmark list --all-remotes` and `jj log -r '@ | @-'` from the absolute workspace root. JJ has no checked-out branch; resolve the feature bookmark from the task and the actual ancestry, including an empty `@` above the bookmarked commit.

   If on the default line, detached from a feature bookmark, or uncertain, choose a fresh feature bookmark from the plan or work description. When a remote default exists, fetch the exact branch with `jj git fetch --remote origin --branch <default>` and verify `<default>@origin`. Base new work on that revision when the current committed tip has no local commits beyond it and changing the base preserves all pre-existing edits. Keep the current tip when local commits must remain visible for idempotency and shipping, the remote is absent, or moving dirty work cannot be proven safe. Create the feature bookmark at the verified base, preserving default and other source bookmarks. Record and verify the bookmark and workspace revisions after any move. The host advances only the accepted feature bookmark on verified scoped commits.

   Otherwise continue on the invoked feature bookmark without renaming it or asking. Detect existing isolation first. Use `ce-worktree` for requested isolation, or the applicable isolated worker or PR group protocol; do not make unrequested branch-switch workspaces. Existing isolation names and bookmarks stay intact. Commit on the real default only when explicitly authorized.

   **Pre-work scope.** Before any move or edit, record `jj status`, `jj diff --summary -r @`, conflicts, and check relevant on-disk ignored or untracked paths. Record commits between the verified remote default and the committed local tip with `jj log -r '<verified-remote-default>..<verified-committed-tip>'` (unknown without a verified remote). For the shipping decision also verify reachability from the exact remote feature bookmark when present. Keep these files and revisions untouched by workspace or bookmark setup. Do not publish or absorb unrelated work.
   - Incremental commits explicitly select only work-owned files, so untouched WIP never enters a commit; the standalone handoff passes every pre-work file this run did not commit as `exclude:<paths>`, and ships locally via `ce-commit` when pre-existing unpushed commits are on the feature line (`references/shipping-workflow.md`).
   - When a unit needs to edit a pre-dirty file, standalone asks once whether to include the prior edits or leave the file uncommitted and list it as unshipped. Return-to-Caller Mode does not ask or edit it: return `status: blocked` naming the collision and preserve the user's WIP.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.
