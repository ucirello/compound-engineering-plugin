# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current workspace.

`ce-worktree` is the **isolation** skill. It detects existing isolation first, then prefers the harness's supported colocated JJ workspace capability, and uses `jj workspace add --colocate` when no harness owns the lifecycle.

There is no bundled script. The agent runs [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) from the target workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing workspace, prefers a compatible harness tool, else creates a colocated JJ workspace under the local `.tmp/` workspace parent |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with its name, path and base revision reported |
| Skip when | Single-task work that fits in the current workspace |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse verified existing isolation when it matches the request. If a requested target differs, report the mismatch and return to the caller for a decision without switching or nesting.

```text
# New work. Detect isolation first. If none, select a name such as 20261008-account-notifications and verify the trunk base.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report the existing name and path, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Isolate a verified PR head, using a name such as 20261008-pr-1234 and retaining the PR bookmark
/ce-worktree isolate PR 1234

# Isolate a verified revision, using a name such as 20261008-review-abcdef1
/ce-worktree isolate abcdef1
```

If matching isolation already exists, report its name and path and follow the existing reuse decision; do not force a second workspace or change a source bookmark.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Nesting can put work outside the directory tree the session is using
- Bypassing a harness workspace tool prevents the harness from managing that workspace
- The local `.tmp/` parent must be ignored so its contents are not snapshotted
- A dated meaningful slug makes the workspace identifiable on resume

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Inspect `jj workspace root`, `jj workspace list`, and `jj git colocation status` from the absolute workspace root. Reuse verified existing isolation under its existing name; do not rename, recreate, or silently modify it to enforce naming or colocation.

**2. Prefer the harness tool.** Use the harness's supported colocated JJ workspace capability where available and preserve its ownership and lifecycle. Request and verify the required name and colocation. An unmet requirement is a compatibility blocker; use the existing safe decision path.

**3. Native JJ creation.** Confirm the local `.tmp/` parent is ignored and resolve the exact base revision for fresh work, a bookmark, tag, commit, or PR. Preserve source and PR bookmarks. Repository-scoped `gh` calls run from the relevant root with `GIT_DIR=$(jj git root)`. Capture the local date once. Normalize a caller-supplied name or derive a meaningful kebab-case slug from the task, PR, or revision; prefix `YYYYMMDD-` once. The workspace name and absolute destination basename must match. Check both registrations and destinations for collisions and append `-2`, `-3`, etc. before creating anything; keep the chosen identity across retries, resumes and midnight.

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_owned_destination")
(cd "$absolute_owned_destination" && jj git colocation status)
```

Verify colocation and adopt the workspace using the harness's supported session mechanism when applicable.

If creation or verification fails on compatibility, sandbox, or permissions, report the blocker and use the existing decision path for working here or stopping; do not continue in the current workspace without authorization.

---

## Quick Example

You are in a harness-managed colocated JJ workspace created at session start. `/ce-worktree` verifies existing isolation, reports its name and path, and continues in place.

In a terminal with no harness workspace capability, the same prompt verifies the ignored `.tmp/` workspace parent and exact base, creates a workspace such as `20261008-fix-email-validation` using the commands above, and switches to its absolute root.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill establishes the order: detect first, defer to the harness, and avoid nested or unmanaged state. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass a meaningful slug or dated name; the skill applies the naming and collision rules above.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a named JJ workspace from the verified trunk base |
| `isolate <bookmark\|tag\|commit>` | Base the workspace on that verified ref |
| `isolate PR <n>` | Base the workspace on that verified PR head, preserving the PR bookmark |

List and remove workspaces from a surviving workspace's absolute root:

```bash
(cd "$surviving_root" && jj workspace list)
(cd "$surviving_root" && jj workspace remove "$verified_workspace_name")
```

Remove only disposable, authorized run-owned workspaces; defer harness-owned removal to the harness. Stop workers, verify the registered name, absolute path and ownership, prove integration when required, and preserve recovery refs and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, and ignored and untracked content: the removal snapshot does not protect files left ignored or untracked. Leave the target and move active harness sessions to a surviving workspace before removal. Verify both deregistration and directory disappearance. On incomplete removal, report the blocker and preserve what remains. Use `jj workspace forget` only to unregister while preserving files. Bookmark deletion is separate; preserve recovery, archive and best bookmarks and any refs still needed.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
