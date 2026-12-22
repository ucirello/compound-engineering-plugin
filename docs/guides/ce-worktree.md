# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill. Check for existing isolation first, then prefer the harness's supported colocated JJ workspace capability. In a plain terminal without harness-managed isolation, use `jj workspace add --colocate`. Avoid nesting isolation or creating state outside the harness's ownership contract.

There is no bundled script. The agent runs JJ commands from the target workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Reuses existing isolation, prefers the harness's colocated JJ support, or creates a colocated JJ workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with its absolute path and registered name reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse an already isolated checkout under its verified existing name rather than nesting, renaming, or recreating it.

```text
# New work, e.g. 20261008-account-notifications, from verified trunk.
/ce-worktree for the account-notifications feature

# Already isolated: report the existing path and registered name, stay here.
/ce-worktree

# Isolate at an existing bookmark.
/ce-worktree isolate feature/account-notifications

# Isolate at the verified PR head, e.g. 20261008-pr-1234.
/ce-worktree isolate PR 1234

# Isolate at a verified revision, e.g. 20261008-review-abcdef1.
/ce-worktree isolate abcdef1
```

Keep existing PR and source bookmarks unchanged. The workspace name identifies the isolation, while its verified base identifies its starting revision.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Creating a second workspace while already isolated can strand state outside the active session
- A workspace created outside the harness lifecycle may be invisible to its listing, adoption, and cleanup tools
- If local `.tmp/` is not ignored, the extra tree can become part of the working copy
- An unrelated generated name hides what the workspace is for

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Check the harness and JJ workspace registration from the absolute root. Reuse verified existing isolation and report its path and existing name. Do not rename or recreate it to enforce the conventions for new workspaces.

**2. Prefer the harness tool.** Request a colocated JJ workspace under the required name through the harness's supported capability. Verify the name, destination and colocation from the workspace root, and use the supported session adoption mechanism. If the harness cannot deliver the required colocation, naming or adoption, report the compatibility blocker through the skill's decision path.

**3. Native JJ creation.** Only when neither applies. Verify that local `.tmp/` is ignored and resolve the exact base for the task. Use one `YYYYMMDD-<meaningful-kebab-case-slug>` identity for the registered name and destination basename. Capture the local creation date once, normalize caller-supplied names without double-prefixing, and check both registrations and destinations for collisions. Append `-2`, `-3`, etc. as needed; preserve the selected name across retries and resumes, including across midnight.

New work starts from the verified trunk; attach starts from the verified bookmark, tag, commit, or PR head. Preserve the PR/source bookmark and its tracking relationship. If you need repository-scoped `gh`, run it from the target workspace's absolute root with `GIT_DIR=$(jj git root)`.

If creation fails on sandbox or permissions, report the failure and ask whether to work here anyway or stop.

---

## Quick Example

You are in a harness-managed workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the existing isolation and reports its path and name before continuing in place.

In a plain terminal checkout with no harness workspace tool, the same "new work" prompt confirms `.tmp/` is ignored and resolves the base. With the absolute source root, absolute owned destination, selected dated name, and verified base set:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$destination")
(cd "$destination" && jj git colocation status)
```

Verify the registration and colocation before switching or adopting the new session location.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill is the order: detect first, defer to the harness, and avoid nesting or creating invisible state. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers selecting a new workspace name use the same date-prefixed identity and collision rules.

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
| `isolate <bookmark\|tag\|commit>` | Isolate at that verified ref |
| `isolate PR <n>` | Isolate at the verified PR head; preserve the PR bookmark |

List registrations from the workspace root:

```bash
(cd "$workspace_root" && jj workspace list)
```

Before authorized cleanup, stop workers, verify the exact registered name, absolute path and run ownership, and prove integration if required. Preserve recovery references and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked files; removal snapshots the working copy but does not protect ignored or remaining untracked files. Keep unrelated, ambiguously owned, shared, or non-disposable state. Honor harness-owned cleanup authority; completion alone does not authorize deletion.

Leave the target and move any active harness session to a surviving workspace before running `(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")`. Verify both deregistration and directory disappearance; a warning can leave the directory behind. On incomplete cleanup, preserve the remaining state and report the blocker. `jj workspace forget` is only for unregistering while preserving files. Keep bookmark cleanup separate and retain any recovery and still-needed references.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
