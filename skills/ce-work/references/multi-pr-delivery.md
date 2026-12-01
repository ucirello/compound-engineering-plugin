# Multi-PR Delivery

Read this when the plan's execution profile says the work ships as several PRs and this run is standalone, before building the task list. A `mode:return-to-caller` run does not use this file: it builds every unit on one branch and returns, and its caller owns how the work splits into PRs.

**Outcome:** every PR group of the plan ends this run merged, in an open PR, built and waiting on a dependency, or not yet built because a start wait is unmet, and the report names each wait. The only things left for a person are confirming a deployment and merging when the user did not grant merging.

A run that a coordinator handed one named group builds and ships only that group, from the branch it was given, and returns that group's state. The rest of this file is how a run decides which groups to build and how they land.

## Group state

Each group carries one identity: the plan's file name without its extension plus the group's label, the `PR<N>` that starts the group's heading. The group's PR description carries it as one line, `Plan group: <plan path> <label>`, and its branch name ends with `<plan file name>-<label>` (lowercased). Match that identity exactly, with the label as a whole token, so `PR1` never matches `PR10` and another plan's `PR1` never matches this one. Read each group's state through it:

- **merged** when a merged PR carries it;
- **open** when an open PR carries it;
- **built** when an unpublished branch carries it and holds the group's finished work: every unit of the group is present and its verification passes. A branch carries the marker before its work is done, so a branch without finished work is a build in progress: resume its unfinished units on that branch;
- **unbuilt** otherwise.

Squash merges leave no ancestry, so commit history is not evidence of a merged group. Skip merged and open groups, and do not rebuild a built one. Local JJ workspaces of the same repository share bookmarks; a separate remote session may hold unpublished work the canonical workspace cannot see. Inspect PRs through the repository-scoped GitHub interface; for `gh`, use `GIT_DIR=$(jj git root)` from the applicable absolute JJ workspace root. Treat a group with no PR and no visible bookmark as unbuilt only when no current or prior session may still be building it. Earlier reports name those sessions. Stop and report if ownership, identity, or group state is uncertain rather than duplicating a build or silently skipping one.

## Which groups to build

Each group's `Waits on:` line names the PRs it waits on and the kind of each wait.

- **Merge order only** does not stop a group from being built. A group that uses an earlier group's code is built on top of that group's built branch, so it starts once that group is built. Groups that share no code are built at the same time.
- **Needed before start** holds the group until the wait is met. A wait on a merge is met when that PR merges. A wait on a deployment is met only when the user confirms the deployment, because no skill observes deploys.

Each group is built and verified with the normal implementation loop and execution strategy, against its own units and the requirements they trace to. Read the plan's `Deferred / Open Questions` entries as open review items for the group. When the group settles one, remove its entry, and remove the review subsection and the section once they are empty.

## Publishing in merge order

- **The project allows stacked PRs:** open the built groups as one stack, bottom to top in merge order, through `ce-commit-push-pr` with explicit stack intent and one layer per group, each with its units, its marker line, and any deploy dependency.
- **It does not** (for example squash merges with a fresh branch from the default branch per PR, or no force-push): publish a group once every group it waits on has merged, on a fresh feature bookmark from the verified updated default that carries only that group's changes. Retain the exact preexisting group/source bookmarks for recovery. Reapply only the group's verified delta using JJ (for example, duplicate the group's exact contiguous revisions onto the updated default, excluding predecessors). Later groups stay built until then. Before publishing, rerun the group's final validation and `references/shipping-workflow.md` code review on the exact new head with the plan group and verified base. If the merged predecessor changes and breaks the group, rebuild it rather than publish it, and say so in the report.

Each group's PR gets its own code review with `plan:<path>` and `plan_group:<label>`, its own final validation, and a description naming any deployment that must be live before it merges. Never merge past a deploy dependency on the user's behalf.

## Waiting and resuming

When the host can wake this session on a change to a PR, keep a watch on each PR that a waiting group depends on, and continue when it merges. When it cannot, end with the report. Re-running `ce-work` on the same plan continues from there, because the state rules above read what already exists.

## Separate sessions

Use an explicit OpenCode capability for a separate durable session when available and authorized; an OpenCode subagent for the current turn is not proof a separate session can keep watching hours of CI, review, and merge. Do not dispatch another harness.

When the active host lets the agent start such sessions, hand each group to its own session automatically and coordinate from this one. Reuse verified existing isolation under its existing name; never rename the group's bookmark to name a workspace. For a fresh group workspace, request `ce-worktree` with a meaningful `YYYYMMDD-<plan-slug>-<pr-label>` name. Capture the local creation date once, normalize without double-prefixing, and reuse the selected name through retries/resumes. The registered name and absolute `.tmp/` destination basename must agree; check both for collisions and add `-2`, `-3`, etc. Ce-worktree must create with `jj workspace add --colocate` or the supported OpenCode colocated JJ capability and verify `jj git colocation status` and the exact group base from the resulting root. Unsupported naming or colocation is a compatibility blocker for that route; follow the main-thread path without modifying the existing isolation or source bookmarks. If a run-owned workspace is later retired with authorization, follow the integration, evidence, ownership, and `jj workspace remove` rules in `references/cross-model-execution.md`; harness-owned sessions use their assigned lifecycle.

- **What a session receives:** the plan path, its group label, the branch it builds on, the marker convention, the user's constraints and publishing authority for this run (for example, leave changes local, or open no PR), and the instruction to build only that group and ship it within that authority. A session does not inherit this conversation, so a limit not passed here does not exist for it.
- **What the coordinator does:** keeps the group states; starts a group's session once the group it builds on is built and its start waits are met; watches each PR whose session the host does not let watch it.
- **When a session cannot reach the branch:** a chain that builds on a branch the host's sessions cannot reach, such as a local branch from a cloud session, is built in the main thread.

Without such sessions, or when the host's rules require the user to ask first, the main thread does all of the above itself.

## Report

List every group with its label, its state (merged; open, with its link; built and waiting; building in a session, naming where; blocked), what it still waits on, and for a blocked group what only the user can do. When every group is merged, say the plan is complete.
