# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill, a JJ workflow tool rather than a core-loop step. It detects existing isolation first, then prefers the harness's supported colocated JJ workspace capability. If neither applies and the harness permits local management, it creates a colocated JJ workspace directly.

There is no bundled script. The agent runs JJ from the target workspace's absolute root and adopts the new workspace through the harness's supported session operation when applicable.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing JJ workspace, prefers the supported harness tool, else creates a colocated workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with absolute path, name, and verified base reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If the session already has verified isolation, reuse it under its existing name. When a request targets a different revision, confirm that switching is intended and will preserve existing work.

```text
# New work. Detect isolation first. If none, create a dated workspace from verified trunk.
/ce-worktree for the account-notifications feature

# Already isolated: report the absolute path and registered name, stay here
/ce-worktree

# Attach a workspace to an existing bookmark
/ce-worktree isolate feature/account-notifications

# Attach a workspace to a verified PR head without moving PR or source bookmarks
/ce-worktree isolate PR 1234

# Attach a workspace at an existing commit
/ce-worktree isolate abcdef1
```

If the target is already in use elsewhere, report that path and verify which workspace the user intends to use. Keep existing PR and source bookmarks unchanged.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Nesting an isolated workspace adds unnecessary state
- Creating a workspace outside the harness's supported lifecycle can leave the active session in the original workspace
- If the local `.tmp/` parent is not ignored, the extra tree may be captured in the working copy
- Meaningful dated names make the workspace's purpose visible

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Use harness state and JJ workspace registration to verify the current absolute root and name. Check colocation there with `jj git colocation status`. Reuse verified isolation under its existing name, including older names. If it does not meet a compatibility requirement, report the blocker through the safe decision path without renaming, recreating, or modifying it.

**2. Prefer the harness tool.** When the harness supports colocated JJ workspace creation, request the required dated name and verify it and colocation afterward. Maintain harness ownership and session adoption. Unsupported naming or colocation is a compatibility blocker where the harness owns the lifecycle.

**3. JJ fallback.** When direct management is appropriate, use the skill's ignored local `.tmp/` parent. Verify the exact revision before creation. New work uses the verified trunk; attach uses the specified bookmark, tag, commit, or verified PR head. Keep source and PR bookmarks unchanged.

Capture the local creation date once and derive a meaningful kebab-case slug from the task, PR, or revision: `20261008-fix-email-validation`, `20261008-pr-214`, or `20261008-review-efcb657`. Normalize caller-supplied names without double-prefixing. Check both workspace registrations and destination paths; resolve collisions with `-2`, `-3`, and so on. Use the same final name as the destination basename and preserve it across retries, resumes, and midnight.

If creation fails on sandbox or permissions, report the failure and ask whether to work in the current workspace or stop.

---

## Quick Example

You are in a harness-managed colocated JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the workspace and reports its existing path and name, then continues in place.

In a plain terminal with no native tool, the same prompt checks the local `.tmp/` parent, selects the dated identity, and verifies `base` before creation. With `destination` set to the absolute owned path whose basename is `name`:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill fixes the order: detect first, defer to the harness, and use direct creation only when appropriate. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass a meaningful task, PR, or revision identity for the dated name.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a dated workspace from verified trunk |
| `isolate <bookmark\|tag\|commit>` | Create a dated workspace at that verified ref |
| `isolate PR <n>` | Create a dated workspace at the verified PR head; keep PR bookmarks unchanged |

For authorized cleanup, stop workers and leave the target directory. Move any active harness session to a surviving workspace and use the harness-owned removal lifecycle where applicable. Verify the registered name, absolute path, run ownership, and integration when required. Preserve recovery references; copy required evidence outside the target and read it back. Inspect tracked changes, conflicts, and ignored or untracked files. JJ snapshots tracked working-copy state on removal, but that snapshot does not protect ignored or remaining untracked files. Leave unrelated, uncertain, still-referenced, or non-disposable content alone.

```bash
(cd "$surviving_root" && jj workspace list)
(cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance. If either fails, retain remaining state and report the blocker. Use `jj workspace forget` only to unregister while intentionally preserving files. Treat bookmark deletion as a separate decision and preserve recovery and still-needed references. See the [JJ workspace command reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
