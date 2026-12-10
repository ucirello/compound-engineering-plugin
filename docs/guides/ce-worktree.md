# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill. It checks for existing isolation first, prefers the harness's supported colocated JJ workspace capability, then uses native JJ when the harness permits it.

There is no bundled script. The agent runs JJ commands from the relevant workspace's absolute root and adopts the workspace through the harness's supported session mechanism.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation or creates a colocated JJ workspace under the workspace-local `.tmp/` parent |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers isolation |
| What it produces | Either "already isolated, work here" or a new workspace, with its name and absolute path reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If already in verified isolation, work in place rather than nesting.

```text
# New work from verified trunk: for example, 20261008-account-notifications.
/ce-worktree for the account-notifications feature

# Already isolated: report the existing name and path, stay here.
/ce-worktree

# Isolate at an existing bookmark; leave its name unchanged.
/ce-worktree isolate feature/account-notifications

# Isolate at a verified PR head: for example, 20261008-pr-1234.
/ce-worktree isolate PR 1234

# Isolate at a verified revision: for example, 20261008-review-abcdef1.
/ce-worktree isolate abcdef1
```

If the target is already in use elsewhere, preserve that workspace and its bookmarks; do not take over its state.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating another workspace from verified isolation can leave the work in a directory the session is not using.
- An unmanaged workspace may be invisible to a harness that owns session isolation.
- The workspace-local `.tmp/` destination parent must be ignored.
- Generated labels hide what the workspace is for; use a meaningful dated name for new workspaces.

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Verify the absolute root, registered JJ workspace, harness ownership and colocation. Keep its verified existing name even when it is undated. Do not rename, recreate, or silently change existing isolation to satisfy a compatibility requirement.

**2. Prefer the harness tool.** Request colocated JJ creation under the required name and verify both. If the tool cannot provide either, report the compatibility blocker through the skill's safe decision path and respect the harness lifecycle.

**3. Native JJ creation.** When allowed, verify the base and use the ignored `.tmp/worktrees/` parent beneath the source workspace root. Capture the local creation date once. Derive `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR, revision, or caller-supplied name; normalize caller input without double-prefixing. Use the same name for the workspace and destination basename. Check both registrations and paths for collisions, trying `-2`, `-3`, and so on without overwriting anything. Keep the chosen identity across retries, resumes and midnight.

Both modes use the verified base commit: trunk for new work, or the actual bookmark, tag, commit or PR head for attach. Keep existing PR and source bookmark names unchanged.

If workspace creation fails on compatibility, sandbox or permissions, report the failure and use the skill's decision path before continuing in the current checkout.

---

## Quick Example

You are in a harness-managed colocated JJ workspace created at session start. When `ce-work` offers isolation, `/ce-worktree` verifies the existing workspace, reports its name and path, and continues there.

In a plain terminal checkout where native JJ creation is allowed, select the verified base and absolute destination before running:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_owned_destination")
(cd "$absolute_owned_destination" && jj git colocation status)
```

Verify the registered name and path, then adopt the workspace in the session before working there.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

`ce-work` and `ce-code-review` share this order by calling the skill: detect first, defer to the harness, and avoid nesting or leaving unmanaged state.

---

## Chain Position

On-demand isolation. Callers pass a meaningful task, PR or revision slug, or the already selected dated identity. Workspace names do not rename source bookmarks.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a workspace from verified trunk |
| `isolate <bookmark\|tag\|commit>` | Create isolation at that verified revision |
| `isolate PR <n>` | Create isolation at the verified PR head |

From a surviving absolute workspace root, inspect registrations and retire only an authorized run-owned workspace. Stop its workers, leave the target and move any active harness session to a survivor. Respect the lifecycle of harness-owned workspaces. Verify the exact registered name, absolute path and run ownership, prove integration where required, preserve recovery references, and copy required evidence outside the target and read it back. Inspect tracked changes, conflicts, and ignored or untracked files. JJ snapshots working-copy state during removal; ignored or still-untracked files are not protected. Preserve unrelated, ambiguous, referenced or non-disposable state.

```bash
(cd "$surviving_workspace_root" && jj workspace list)
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance. If either is incomplete, report the blocker and retain remaining state; do not force-delete the directory. Use `jj workspace forget` only to unregister while deliberately preserving files. Handle bookmarks separately, retaining best, archive, recovery and still-needed references. See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
