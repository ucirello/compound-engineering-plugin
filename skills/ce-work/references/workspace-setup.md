# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Repo-local implementation writes require a writable JJ workspace. Resolve its absolute root using `jj workspace root`. Run all JJ commands in that root, e.g. `(cd "$workspace_root" && jj status)`; do not substitute `jj -R` for the working directory. If this session has no writable workspace, but the user named a repository and the harness exposes a writable JJ workspace for it, use that as canonical for verification, commits, and delivery. Otherwise report that no writable JJ workspace is available.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ changes and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Two things must hold before the first edit: the work lands on a feature bookmark, and nothing the user did not offer up gets committed or published by this run. Neither is a question for the user. State the verified bookmark in one line.

   **Bookmark.** Determine the remote default with repository metadata, e.g. `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)`, or verify `main` or `master` when one can be confirmed. JJ has no checked-out branch: inspect `jj log -r '@ | @-'` and `jj bookmark list -r '@ | @-'` and identify the invoked feature bookmark by evidence. An empty `@` above its tip is normal. A bookmark pointing at dirty `@` needs scope reconciliation before it can be used for shipping.

   If work is on the default bookmark, has no bookmark, or is ambiguous, create a unique feature bookmark named from the plan or work description. Fetch a verified remote default with `jj git fetch --remote <remote> --branch <default>`, then resolve `<default>@<remote>` to its exact commit. Use the fetched default when the pre-work parent has no commits beyond it; otherwise retain the verified local parent for idempotency and delivery scope, including when there is no remote. Where switching bases is needed, move a clean working-copy change with `jj new <verified-base>` only after preserving the original state. Leave unrelated WIP intact; if the needed transition cannot preserve it, stop with the collision. Create the feature bookmark at the verified base with `jj bookmark create <feature> -r <verified-base>` and read it back. Never move the default or another existing bookmark to make room.

   Otherwise continue on the invoked feature bookmark without renaming it or asking. Use isolation when requested (`ce-worktree`) or when `multi-pr-delivery.md`, `execution-strategy.md`, or `cross-model-execution.md` calls for it. Follow their verified colocation, naming, and lifecycle rules. Commit on the default bookmark only when the user explicitly authorized that in this session.

   **Pre-work scope.** Before editing, record `jj status`, `jj diff --summary`, and unsnapshotted paths, including any JJ warnings about untracked files. Record whether the verified pre-work parent contains commits absent from the remote default with `jj log -r '<default>@<remote>..<pre-work-parent>'`; use “unknown” without a verified remote. Nothing in that set is yours to commit or publish. Preserve it in place; do not stash, discard or implicitly checkpoint it.
   - Incremental `jj commit` calls name only work-owned paths, so untouched WIP stays in the working-copy change. The standalone handoff passes every pre-work file this run did not commit as `exclude:<paths>` and ships locally via `ce-commit` when pre-existing unpushed commits are on the bookmark (`references/shipping-workflow.md`).
   - A unit that must edit a file that was already dirty is the one case a commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: commit those files with the user's edits included, or leave them uncommitted (an exclusion for the rest of the run, named in the final summary as unshipped). In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming it, so the user's WIP stays intact until they separately commit or isolate it.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.
