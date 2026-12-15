# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill, a JJ workflow tool rather than a core-loop step. It checks for existing isolation first, prefers a supported harness-native colocated JJ workspace, and otherwise uses `jj workspace add --colocate` where the harness can adopt the workspace. Nesting isolation or creating a workspace the harness cannot see is worse than working where you already are.

There is no bundled script. Run JJ from the relevant workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation, prefers a supported harness-native colocated JJ workspace, else creates one with `jj workspace add --colocate` under the source workspace's ignored `.tmp/` tree |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with its absolute path, registered name, and relevant bookmark reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If this checkout is already a linked worktree, every form works in place rather than nesting.

```text
# New work, e.g. workspace 20261008-account-notifications from the verified trunk
/ce-worktree for the account-notifications feature

# Already isolated: report the existing path and name, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Attach at the exact PR head, e.g. workspace 20261008-pr-1234; keep source bookmarks unchanged
/ce-worktree isolate PR 1234

# Attach at an existing commit, e.g. workspace 20261008-review-abcdef1
/ce-worktree isolate abcdef1
```

Verify the exact source revision and report any existing isolation before creating a workspace. Keep PR and source bookmarks unchanged.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating nested workspaces can conflict with an existing isolation boundary
- A workspace created outside the harness lifecycle may be invisible to it
- If `.tmp/` is not ignored, workspace artifacts may be captured in the source change
- Arbitrary generated names hide what the workspace is for

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Verify the current workspace's absolute root and registration with `jj workspace root`, `jj workspace list`, and harness metadata as applicable. Reuse existing isolation under its verified name even if it predates the naming convention. Do not rename, recreate, or silently change it for naming or colocation; report incompatibilities through the skill's safe decision path.

**2. Prefer the harness tool.** Use its supported colocated JJ workspace capability and respect its ownership and session lifecycle. Request and verify the required dated name for new workspaces; unsupported naming is a compatibility blocker. Verify colocation with `jj git colocation status` from the created workspace's absolute root.

**3. Native JJ creation.** If no existing isolation or harness creation applies, use an absolute owned destination under the caller's workspace-local ignored `.tmp/` parent, or `$workspace_root/.tmp/workspaces/` when none is set. Capture the local creation date once and use `YYYYMMDD-<meaningful-kebab-case-slug>` for both the registered name and destination basename. Derive the slug from the task, PR, or revision. Normalize caller names (for example, `Fix Email Validation` becomes `20261008-fix-email-validation`) without double-prefixing. Check names and destinations for collisions and append `-2`, `-3`, and so on without overwriting state. Preserve the selected name across retries, resumes, and midnight.

**New work** starts from the verified trunk. **Attach** starts from the verified bookmark, tag, commit, or PR head. For repository-scoped PR queries, use `GIT_DIR=$(jj git root)` in the source workspace. Preserve the exact PR-head identity and any existing PR/source bookmark for later push routing.

If creation, verification, or session adoption fails, report the failure and use the skill's safe decision path. Do not silently continue in the source workspace or bypass permissions.

---

## Quick Example

You are in a harness-managed JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the registered workspace and reports its existing name and path before continuing in place.

In a plain terminal with no harness-native creation, verify the base and use:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Verify the destination and registration before adopting the workspace in the active harness session.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill defines the order: detect first, defer to the harness, do not nest or create state the harness cannot see. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass a meaningful task, PR, or revision slug, or the already-selected dated name when resuming.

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
| `isolate <bookmark\|tag\|commit>` | Create isolation at that verified revision |
| `isolate PR <n>` | Create isolation at the verified PR head without renaming its bookmarks |

Use `jj workspace list` from an absolute workspace root to inspect registrations. For authorized cleanup, stop workers and verify the exact registered name, absolute path, and run ownership. Inspect tracked changes, conflicts, ignored and untracked files, and prove integration when the workflow requires it. Preserve recovery references and copy and read back required evidence outside the target. Removal snapshots working-copy state, but does not protect ignored or left-untracked files. Do not remove unrelated, ambiguously owned, still-referenced, or non-disposable content. Respect harness-owned lifecycle authority and move any active session to a surviving workspace before removal.

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
(cd "$surviving_workspace_root" && jj workspace list)
```

Verify both deregistration and disappearance of the target directory. If either fails, preserve what remains and report the blocker; do not force-delete the directory. Use `jj workspace forget` only to unregister while preserving files. Handle bookmark cleanup separately and preserve needed recovery, best, and archive references. See the [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
