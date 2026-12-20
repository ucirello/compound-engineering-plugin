# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill rather than a core-loop step. It checks for existing isolation first, then prefers the harness's supported colocated JJ workspace capability. Where direct creation is appropriate, it uses `jj workspace add --colocate`. Preserve the harness's ownership and session-adoption rules.

There is no bundled script. The agent runs JJ from the applicable workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation, prefers supported harness creation, otherwise uses `jj workspace add --colocate` under local `.tmp/workspace/` by default |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new colocated workspace, with path, registered name and base reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If this checkout is already a linked worktree, every form works in place rather than nesting.

```text
# New work. Detect isolation first. If none, create for example 20261008-account-notifications.
/ce-worktree for the account-notifications feature

# Already isolated: report the absolute path and existing workspace name, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Isolate a verified PR head (for example 20261008-pr-1234); keep PR bookmarks unchanged
/ce-worktree isolate PR 1234

# Isolate a verified revision (for example 20261008-review-abcdef1)
/ce-worktree isolate abcdef1
```

If the requested work is already isolated, report the existing path and name and follow the skill's reuse rules. Do not rename or recreate existing isolation to apply the creation convention.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating another workspace when already isolated can put the work outside the intended session
- Direct creation that bypasses the harness can prevent it from adopting or managing the workspace
- Keep newly created workspaces under the local ignored `.tmp/` parent
- Auto-generated names like `worktree-jolly-beaming-raven` hide what the tree is for

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Use the harness's session context and `jj workspace root` and `jj workspace list` from the current absolute root. Report and reuse verified existing isolation under its existing name. Follow the safe decision path if isolation is incompatible with the requested operation.

**2. Prefer the harness tool.** Request a colocated JJ workspace with the dated name below and verify the resulting registration, basename and colocation without bypassing harness ownership. Unsupported naming or colocation is a compatibility blocker.

**3. Direct JJ creation.** Where allowed, verify the base revision and the absolute destination under the ignored local `.tmp/` parent. Capture the local creation date once and use `YYYYMMDD-<meaningful-kebab-case-slug>` as both registered name and destination basename. Derive the slug from the task, PR or revision; normalize caller input without adding a second date prefix. Check registrations and directories for collisions; try `-2`, `-3`, and so on without overwriting. Record the selected identity and keep it across retries, resumes and midnight boundaries. Establish how OpenCode will adopt the workspace before creating it; a shell `cd` does not move the session.

**New work** starts from verified trunk. **Attach** starts from the verified bookmark, tag, commit or PR head. Keep existing PR and source bookmarks unchanged. Run repository-scoped `gh` from the target absolute workspace root with `GIT_DIR=$(jj git root)`.

If creation or verification fails, report the blocker and follow the skill's decision path before proceeding in the current workspace. Do not bypass permissions or harness lifecycle authority.

---

## Quick Example

If `ce-work` offers isolation in a workspace already provided by the harness, `/ce-worktree` reports its verified absolute path and registered name and continues in place.

For direct creation, after selecting the name, verifying the base and checking the destination:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Verify the exact registered name, absolute destination and base, then confirm that the session has adopted that root.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill enforces the order: detect first, defer to the harness, and avoid nested or unadopted isolation. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers supply a meaningful task, PR or revision identity for the dated workspace name.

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
| `isolate <branch\|tag\|commit>` | Attach a worktree to that ref |
| `isolate PR <n>` | Create at the verified PR head; preserve existing bookmarks |

Use `jj workspace list` from the surviving workspace's absolute root. Before authorized cleanup, stop workers, leave the target and move any active harness session to a surviving workspace. Verify the exact registered name, absolute path and run ownership; prove integration when required, preserve recovery references, copy required evidence out and read it back. Inspect tracked changes, conflicts, and ignored and untracked files. A removal snapshot does not protect ignored files or files left untracked. Leave unrelated, ambiguously owned, still-referenced or non-disposable work in place. Respect harness-owned cleanup.

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance; a deletion warning can accompany a successful exit. If cleanup is incomplete, retain remaining state and report the blocker. Use `jj workspace forget` only to unregister while keeping files. Bookmark deletion is separate; preserve best, archive, recovery and other needed references.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
