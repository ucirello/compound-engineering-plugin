# Workspace Setup

Read this after input triage identifies code work and before any branch move, implementation edit, worker dispatch, or commit. It covers choosing a writable checkout, clarifying the plan, placing the branch, recording what was already in progress before work began, handling a unit that must edit an already-dirty file, and setting up the task list. Return to the main `SKILL.md` flow: the canonical checkout, the branch, the pre-work paths and commits, the exclusions, and the task state.

## Writable Checkout

Resolve the absolute root with `jj workspace root`, verify the workspace is writable, and detect existing isolation and ownership before doing workspace setup. Run each subsequent JJ command from its target workspace's absolute root. If this session has no writable workspace but a named repository has a writable JJ workspace through a supported host surface, use that workspace as canonical for verification, commits and handoff. Otherwise report that no writable workspace is available.

## Prepare the Work

1. **Read Plan and Clarify** _(skip for a bare prompt)_ — read `references/work-intake.md` for how to size the read, what to pull from the plan, and when to stop and ask. Treat the plan as a decision artifact, not an execution script: ask anything unclear before implementing rather than after. **Do not edit the plan body during execution** — progress lives in JJ commits and the task tracker, and legacy `- [ ]` / `- [x]` marks or a `status:` field are not state.

2. **Setup Environment**

   Discover the baseline and intended feature bookmark now. Finish placement only after engine selection; a cross-model run must record its pre-placement state and resulting canonical baseline before dispatch. Before the first implementation edit, verify the work lands on an authorized feature bookmark and no pre-existing work enters the unit or shipping scope. Report bookmark placement in one line.

   **Bookmark.** Verify the repository and remote default via host metadata, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)`. Otherwise use a verified `main` or `master` when available. Inspect `jj bookmark list --all-remotes` and full IDs/bookmarks on both `@` and `@-`: JJ has no checked-out branch and an empty `@` may sit above the relevant bookmark. Resolve the intended feature bookmark from the user's or caller's context and exact revision. Do not infer ownership from neighboring bookmarks.

   If on the default, unbookmarked, or uncertain, create a distinct feature bookmark named from the work. Fetch the verified remote default with `jj git fetch --remote "$remote" --branch "$default"` when available. Use the fetched `<default>@<remote>` as base when there are no local commits beyond the default; otherwise retain the verified local parent to preserve history for idempotency and shipping checks. When switching an empty workspace to the chosen base, use `jj new "$base"`; when `@` has prior WIP, preserve that workspace state and its local parent rather than switching or rebasing it implicitly. Verify the resulting ancestry and exact feature bookmark with `jj log` and `jj bookmark list`. Never move or publish the real default without explicit user authorization.

   Continue on the verified invoked bookmark without renaming it or asking. Reuse existing isolation as-is. For user-requested isolation, load `ce-worktree` and follow its colocated creation, date-prefixed naming, verification and lifecycle rules; for workers or PR groups follow the applicable execution or multi-PR reference.

   **Pre-work scope.** Before moving or editing, record `jj status`, `jj diff --summary` and any untracked/ignored files that must be preserved; check unsent commits using `jj log -r "$remote_default..$local_parent"` with verified IDs (unknown without a remote). Nothing in that set is yours to include or publish. Keep it untouched and enforce these exclusions without asking the user to choose:
   - Incremental commits select only owned paths; pass every pre-work file this run did not commit as `exclude:<paths>`. When pre-existing unpushed commits are on the feature bookmark, ship locally via `ce-commit` per `references/shipping-workflow.md`.
   - A unit that must edit a file that was already dirty is the one case an owned-path commit cannot separate. Ask once, at the first commit that would include such a file, and cover every such file in that one question: include the user's edits or leave those files in the working copy and exclude them from shipping. In Return-to-Caller Mode do not ask and do not edit the file — return `status: blocked` naming the path and preserve the user's working change. Resume when the caller supplies a verified baseline where the unit's scope is safe.

3. **Create Task List** _(skip if triage already built one or routed as Trivial)_ — use the platform's task-tracking capability when available (`TaskCreate`/`TaskUpdate`/`TaskList` in Claude Code, `update_plan` in Codex, or the equivalent elsewhere), and follow `references/work-intake.md` for how tasks are derived, named, and ordered. If no such capability exists, continue without simulating a task list in chat.
