# `ce-worktree`

> Put the work in an isolated, colocated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill rather than a core-loop step. Check for existing isolation first, then prefer the harness's supported colocated JJ workspace capability. Use inline `jj workspace add --colocate` only when the harness lifecycle permits it. Don't nest workspaces or create one the harness cannot adopt.

There is no bundled script. Run JJ from the relevant workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation, prefers the supported harness capability, or creates an explicitly colocated JJ workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with its path, registered name, and relevant bookmark reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse existing isolation under its verified name rather than nesting.

```text
# New work. Detect isolation first. If none, use a name such as 20261008-account-notifications.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report the path and existing workspace name
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Attach to a verified PR head: workspace 20261008-pr-1234; leave the PR bookmark unchanged
/ce-worktree isolate PR 1234

# Attach at a verified revision: workspace 20261008-review-abcdef1
/ce-worktree isolate abcdef1
```

If the requested work is already isolated elsewhere, report that path instead of taking over the workspace or moving its bookmark.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Nesting a workspace can put it under the wrong checkout and obstruct cleanup
- A workspace created outside the harness's lifecycle may be invisible to the active session
- Workspace files must stay under an ignored local `.tmp/` directory
- Random names hide what the workspace is for and make resuming harder

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Match the absolute `jj workspace root` against JJ workspace registrations and the harness session. Report the verified name and path, including a legacy name. Do not rename, recreate, or change colocation simply to enforce a new-creation rule. Report incompatible isolation through the skill's safe decision path.

**2. Prefer the harness tool.** Request supported colocated JJ isolation with the exact chosen name. Verify the registration, destination, base, and colocation from the created root using `jj git colocation status`. Unsupported naming or colocation is a compatibility blocker, not permission to bypass harness ownership.

**3. Native JJ creation.** When inline creation is appropriate, resolve the exact base (trunk for fresh work, the requested bookmark, tag, revision, or verified PR head for attach). Use the ignored, workspace-local destination `$workspace_root/.tmp/workspaces/$name`. Run `(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")`. Verify colocation from the absolute destination with `jj git colocation status` before adopting the workspace into the harness session. For repository-scoped PR lookups run `GIT_DIR=$(jj git root) gh …` from the target workspace root.

Use `YYYYMMDD-<meaningful-kebab-case-slug>` as both the registered name and the destination basename. Capture the local date once and normalize caller-supplied names without adding a second date prefix. Check registrations and destination paths; use `-2`, `-3`, and so on for collisions without overwriting anything. Record and reuse the selected identity across retries, resumes, and midnight boundaries. Workspace naming does not rename any PR or source bookmark.

If creation, verification, or adoption fails, do **not** continue in the current checkout without the existing safe decision. Report the blocker and ask whether to work here anyway or stop; do not bypass permissions or fall back to Git.

---

## Quick Example

You are in a harness-managed JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the workspace and reports its existing path and name without nesting or renaming.

In a terminal without a harness workspace tool, the same prompt verifies the base and creates a colocated workspace with a name and destination basename such as `20261008-fix-login`; then it verifies colocation before working there.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

Why a skill at all, when the agent already knows `jj workspace add --colocate`? The skill is the order: detect first, defer to the harness, do not nest or create phantom state. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass a meaningful task, PR, or revision slug; the skill resolves the dated workspace identity.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a dated JJ workspace from the verified trunk |
| `isolate <bookmark\|tag\|commit>` | Create the workspace from that verified revision |
| `isolate PR <n>` | Create the workspace from the verified PR head; preserve its bookmark |

Use `jj workspace list` to inspect registrations. Completion does not authorize deletion. For authorized, run-owned cleanup, stop workers, leave the target, and move any active harness session to a surviving workspace. Verify the exact registered name, absolute path, ownership, and integration where required. Preserve recovery references and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked contents; the removal snapshot does not protect ignored or still-untracked files. Never remove unrelated, ambiguously owned, still-referenced, or non-disposable content. Respect the harness's lifecycle authority.

From the surviving workspace's absolute root, run `jj workspace remove "$verified_name"`. Confirm both deregistration and directory disappearance; a directory deletion failure can be a warning. Retain remaining state and report any blocker, without force deletion or Git fallback. Use `jj workspace forget` only to unregister while preserving files. Handle bookmark retirement separately, preserving best, archive, and recovery bookmarks and still-needed references. See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
