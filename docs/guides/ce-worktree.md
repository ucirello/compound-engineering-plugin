# `ce-worktree`

> Put the work in an isolated, colocated JJ workspace without disturbing the current workspace.

`ce-worktree` is the **isolation** skill rather than a core-loop step. It checks for existing isolation first, then prefers the harness's supported colocated JJ workspace capability. If no harness owns workspace creation, it can create an isolated workspace with `jj workspace add --colocate`.

There is no bundled script. The agent runs [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) from the target workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing workspace, prefers the harness's colocated capability, else creates a colocated JJ workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with absolute path, registered name, and relevant bookmark reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If this checkout is already a linked worktree, every form works in place rather than nesting.

```text
# New work. Detect isolation first; otherwise use a name such as 20261008-account-notifications.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report path and branch, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Isolate at the verified PR head without changing its bookmark
/ce-worktree isolate PR 1234

# Attach a worktree at an existing commit
/ce-worktree isolate abcdef1
```

Verify the requested base and leave existing source or PR bookmarks unchanged. If there is already an applicable workspace for the target, report it and resolve whether to reuse it before creating additional isolation.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating another workspace when the session is already isolated can put the work in a directory the session is not using.
- Bypassing the harness leaves it unable to adopt or clean up the workspace.
- Keep workspace destinations in ignored local `.tmp/` and use names that identify the task.

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Resolve the absolute root with `jj workspace root` and verify the existing registration and harness context. Reuse verified isolation under its existing name. Do not rename, recreate, or modify it merely to enforce naming or colocation. Report an unmet compatibility requirement through the skill's safe decision path.

**2. Prefer the harness tool.** Request a colocated JJ workspace with the selected dated name. Verify its registered name and colocation from its absolute root, and adopt it through the harness's supported session mechanism. If the harness cannot satisfy naming or colocation, report the blocker rather than bypassing its lifecycle.

**3. Native JJ creation.** Verify that the local `.tmp/` destination is ignored and that the base resolves to the intended revision. Capture the local creation date once. Normalize the task, PR, revision, or caller-supplied name to `YYYYMMDD-<meaningful-kebab-case-slug>` without double-prefixing. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, and `20261008-review-efcb657`. Check both registrations and destination paths; on collision append `-2`, `-3`, etc. Preserve the selected name across retries, resumes, and midnight. Use the same name for the workspace and destination basename.

The two modes share creation. **New work** starts from the verified trunk revision. **Attach** starts from the verified bookmark, tag, commit, or exact PR head; preserve the source or PR bookmark for subsequent work and verify any fork push target separately.

If creation or verification fails, report the failure and use the skill's safe decision path before doing any work in the current workspace.

---

## Quick Example

You are in harness-managed isolation created at session start. `/ce-worktree` verifies the existing workspace, reports its path and name, and continues in place.

In a plain terminal with no harness workspace tool, after selecting the name, verifying the base, and confirming a collision-free destination:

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

The skill defines the order: detect first, defer to the harness, and avoid nesting or creating unmanaged state. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers supply meaningful task, PR, or revision context for the dated workspace name.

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
| `isolate <branch\|tag\|commit>` | Create or reuse isolation at the verified ref |
| `isolate PR <n>` | Create or reuse isolation at the verified PR head |

Use `jj workspace list` from an absolute workspace root to verify the registration. Cleanup requires authorization and confirmed run ownership of the exact registered name and absolute path. Respect the harness's lifecycle authority. Stop workers, prove integration when required, preserve recovery references, and copy and read back required evidence outside the target directory. Check tracked changes, conflicts, and ignored or untracked files; removal snapshots working-copy state but does not protect ignored or untracked files.

Leave the target and move any active harness session to the surviving workspace before using `(cd "$surviving_root" && jj workspace remove "$verified_name")`. Verify both deregistration and the disappearance of the target path; a successful exit can still carry directory-deletion warnings. Report incomplete cleanup and retain remaining state. Use `jj workspace forget` only for unregistering while preserving files. Bookmark cleanup is separate; retain recovery and still-needed bookmarks.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
