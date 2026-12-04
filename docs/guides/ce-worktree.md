# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill, a JJ workspace tool rather than a core-loop step. Check for existing isolation first, then prefer the harness's supported colocated JJ workspace capability. Use `jj workspace add --colocate` only where the harness permits manual creation and session adoption.

There is no bundled script. The agent runs inline JJ from the target workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation, prefers the supported harness capability, else creates a colocated JJ workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | An existing or newly created isolated workspace, with its absolute path, registered name, and pinned revision or verified PR route |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If this checkout is already a linked worktree, every form works in place rather than nesting.

```text
# New work. Detect isolation first. A new workspace could be 20261008-account-notifications.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report path and workspace name, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Attach at a verified PR head (workspace example: 20261008-pr-1234; preserve its source bookmark)
/ce-worktree isolate PR 1234

# Attach at a verified commit (workspace example: 20261008-review-abcdef1)
/ce-worktree isolate abcdef1
```

An existing isolated workspace keeps its registered name and path. Verify that it meets the workflow's compatibility requirements and report a blocker when it does not; do not rename, recreate, or silently modify it.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating a second workspace inside existing isolation is unnecessary and can confuse ownership.
- Manual creation the harness cannot adopt prevents it from listing, opening, or cleaning up the workspace.
- The local `.tmp/` parent must be ignored.
- Generated names without a meaningful slug hide what the workspace is for.

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** From the absolute root, verify the current JJ workspace and registration with `jj workspace root` and `jj workspace list`, and check colocation with `jj git colocation status`. When already isolated, use the existing workspace under its verified name, subject to compatibility and working-copy safety checks.

**2. Prefer the harness tool.** Request and verify supported JJ colocation and the required new name. Keep the harness's ownership and lifecycle contract. An incompatible capability is a blocker, never permission to bypass the harness.

**3. Explicit JJ creation.** Verify the base revision and an ignored local `.tmp/` parent. Capture the local creation date once. Normalize the task, PR, revision, or caller-provided name to `YYYYMMDD-<meaningful-kebab-case-slug>` without double-prefixing a supplied name. Use that identity as both the registered workspace name and destination basename. Check registrations and directories for collisions; add `-2`, `-3`, etc. Preserve the selected name and date on retry or resume.

**New work** uses the verified trunk base. **Attach** uses the verified bookmark, tag, commit, or PR head. Preserve existing PR and source bookmarks. When querying a PR with repository-scoped `gh`, set `GIT_DIR=$(jj git root)` in the target workspace.

If creation, colocation, naming, or harness adoption cannot be verified, report the blocker and use the skill's safe decision path before continuing in the current checkout.

---

## Quick Example

You are in a harness-managed JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the existing registration and colocation, reports the path and workspace name, and continues in place.

In a plain terminal checkout with no native tool, the same prompt verifies the base and destination, creates the workspace, and checks colocation:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill defines the order: detect first, defer to the harness, and avoid nesting. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass a meaningful task, PR, or revision slug for the dated workspace name.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a named JJ workspace from verified trunk |
| `isolate <bookmark\|tag\|commit>` | Create a workspace at that verified revision |
| `isolate PR <n>` | Create a workspace at that verified PR head |

List from a surviving workspace. Remove only an authorized, disposable, run-owned workspace after stopping workers, leaving the target, and moving any active harness session to the survivor. Honor harness-owned lifecycle authority. Verify the registered name, absolute path and ownership, prove integration when required, preserve recovery references, and copy and read back required evidence outside the target. Inspect tracked changes, conflicts and ignored or untracked files; a removal snapshot does not protect ignored or untracked content.

```bash
(cd "$surviving_workspace_root" && jj workspace list)
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify that the registration and directory both disappeared. If either remains, preserve the remaining state and report the blocker; do not force-delete it. Use `jj workspace forget` only for unregistering while preserving files. Treat bookmark deletion separately and preserve bookmarks and recovery references still needed.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
