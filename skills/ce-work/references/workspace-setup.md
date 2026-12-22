# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation requires a writable JJ workspace. Resolve its absolute workspace root and run each JJ command from it: `(cd "$workspace_root" && jj …)`. If the user named a repository and OpenCode exposes a writable JJ surface for it, use that surface as canonical. Otherwise report that no writable workspace is available.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ commits and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature branch, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. A branch move is a one-command undo, so do it and say so in one line.

   **Bookmark.** Verify the remote and default branch via repository metadata, e.g. `(cd "$workspace_root" && export GIT_DIR="$(jj git root)" && gh repo view --json defaultBranchRef)`. If unknown, `main` or `master` is only a candidate; verify it against local/remote bookmarks and project conventions before using it as the default. Inspect `jj bookmark list --all` and `jj log -r '@ | @-'` to resolve task and default bookmarks. An empty `@` above a bookmarked parent is normal. JJ does not check out a branch or move a bookmark automatically when committing.

   If on the default or without a verified feature bookmark, choose a unique feature bookmark from the task. Fetch a verified remote default with `jj git fetch --remote "<remote>" --branch "<default>"`. Use its exact revision when no local commits need preserving, otherwise keep the current committed base so existing work stays visible. If the working-copy parent needs updating, use `jj rebase -r @ -d "<verified-base>"` only after verifying the exact base, mutable working copy and preservation of dirty paths; stop for uncertain or conflicting state, without reset or discard. Create the feature bookmark at the verified starting base, verify its target, and advance only that bookmark after owned commits. Never move the default bookmark without explicit authorization.

   Otherwise keep the verified feature bookmark. Ordinary standalone isolation requires a user request (`ce-worktree`) or a multi-PR group under `references/multi-pr-delivery.md`; worker isolation follows the selected engine's separate rules. Detect and reuse verified existing isolation by its existing name. For new `ce-worktree` isolation, use its date-prefixed name and basename, collision checks, colocated creation, and verification rules.

   **Pre-work scope.** Before changing the base or editing, record `jj status`, the working-copy diff, additional ignored/untracked paths relevant to preservation, and any commits in `jj log -r '<verified-remote-default>..<pre-work-committed-base>'` (`unknown` without a verified remote comparison). Keep that state out of this run's commits or publication unless separately authorized. Preserve WIP without stashing or discarding:
   - Incremental JJ commits are path-limited to work-owned files; the standalone handoff passes every pre-work file this run did not commit as `exclude:<paths>`, and commits locally via `ce-commit` when pre-existing unpushed commits are on the branch (`references/shipping-workflow.md`).
   - A unit that must edit a file that was already dirty is the one case a path-limited commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: commit those files with the user's edits included, or leave them uncommitted (an exclusion for the rest of the run, named in the final summary as unshipped). In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming it and preserve the user's WIP for resumption.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.
