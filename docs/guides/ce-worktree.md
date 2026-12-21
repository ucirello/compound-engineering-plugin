# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current workspace.

`ce-worktree` is the **isolation** skill, a JJ workflow tool rather than a core-loop step. Check for existing isolation first, then prefer the harness's supported colocated JJ workspace capability. When the harness allows manual creation and adoption, use `jj workspace add --colocate`. Do not create an additional workspace behind the harness's back.

There is no bundled script. Run JJ from the absolute root of the workspace the command targets.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation, then uses harness-native isolation or creates a colocated JJ workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers isolation |
| What it produces | The verified name and absolute path of a reused or newly created workspace |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse verified existing isolation under its existing name rather than nesting, renaming, or recreating it.

```text
# New work from verified trunk, e.g. 20261008-account-notifications
/ce-worktree for the account-notifications feature

# Already isolated: report verified workspace name and path, stay here
/ce-worktree

# Isolate at an existing bookmark
/ce-worktree isolate feature/account-notifications

# Isolate at the verified PR head, e.g. 20261008-pr-1234; keep its bookmark
/ce-worktree isolate PR 1234

# Isolate at an existing revision, e.g. 20261008-review-abcdef1
/ce-worktree isolate abcdef1
```

Workspace names are separate from bookmarks. Preserve existing PR and source bookmarks and use the verified target revision.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating a workspace when isolation already exists can put work in the wrong directory
- A manually created workspace is useful only if the harness can adopt it under its supported lifecycle
- The workspace destination belongs under the local ignored `.tmp/` parent
- A meaningful date-prefixed name makes the workspace easy to find again

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Resolve the absolute root with `jj workspace root`, verify the registration with `jj workspace list`, and account for harness-provided isolation. Check colocation with `jj git colocation status` from that root. Reuse compliant existing isolation under its verified name. If it is at a different target revision or another requirement is unmet, report the blocker through the skill's decision path without switching, renaming, or recreating that workspace.

**2. Prefer the harness tool.** Request a colocated JJ workspace with the selected date-prefixed name and verified base. Verify its name, absolute path, and colocation, and respect the harness's ownership. If the harness cannot honor the required name or colocation, report the compatibility blocker without bypassing it.

**3. Manual JJ creation.** When manual creation and session adoption are supported, use the verified base and an absolute destination under the existing local `.tmp/` parent. Run creation from the source workspace's absolute root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$destination")
(cd "$destination" && jj git colocation status)
```

Capture the local creation date once. Derive a meaningful kebab-case slug from the task, PR, revision, or caller-supplied name; normalize a date-prefixed input without adding a second prefix. Use `YYYYMMDD-<slug>` for both the JJ name and destination basename. Check registered names and destinations and use `-2`, `-3`, and so on if needed. Preserve the selected identity on retry or resume, including across midnight. Adopt the new workspace using the supported harness mechanism. On permission or sandbox failure, report the failure and use the existing decision path before working in the current workspace.

---

## Quick Example

You are in a harness-managed colocated JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the registration and colocation, reports the existing name and path, and continues in place.

In a plain terminal checkout, the same new-work prompt can create `20261008-fix-login` at the verified base under the local `.tmp/` workspace parent, verify colocation from that directory, and move into it.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

`ce-work` and `ce-code-review` share the same order by calling this skill: detect first, defer to the harness, then verify any new workspace.

---

## Chain Position

On-demand isolation. Callers pass meaningful task, PR, or revision context for the stable date-prefixed workspace name.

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
| `isolate <bookmark\|tag\|commit>` | Create a workspace at that verified ref |
| `isolate PR <n>` | Create a workspace at the verified PR head while retaining its bookmark |

Before retiring an authorized, disposable run-owned workspace, stop its workers, leave its directory, and move any active harness session to a surviving workspace. Respect the harness's lifecycle authority. Confirm the exact registered name, absolute path and ownership; prove integration when required; preserve recovery references and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked content. A JJ snapshot does not preserve ignored files or files left untracked. Completion alone does not authorize removal.

```bash
(cd "$surviving_root" && jj workspace list)
(cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
(cd "$surviving_root" && jj workspace list)
test ! -e "$verified_workspace_path" && test ! -L "$verified_workspace_path"
```

Require both deregistration and directory disappearance. If either fails, retain the remaining state and report the blocker; do not force-delete it. Use `jj workspace forget` only to unregister a workspace while preserving its files. Bookmark deletion is separate; preserve any bookmark still needed for recovery or other references.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
