# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current workspace.

`ce-worktree` is the **isolation** skill, a JJ workflow tool rather than a core-loop step. It checks for existing isolation first, then prefers the harness's supported colocated JJ workspace capability. In a standalone shell it uses `jj workspace add --colocate`. Do not nest workspaces or create a workspace behind the harness's back.

There is no bundled script. The agent runs [native JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) from the appropriate absolute workspace root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing workspace, prefers the harness's colocated JJ capability, or creates a colocated workspace under local `.tmp/` |
| When to use it | Starting work that should stay off the current workspace, or when `ce-work` / `ce-code-review` offers isolation |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with its name, path, and base reported |
| Skip when | Single-task work that fits in the current workspace |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse existing verified isolation under its existing name.

```text
# New work. Detect isolation first; if needed, create a dated workspace from the verified base.
/ce-worktree for the account-notifications feature

# Already isolated: report path and workspace name, stay here
/ce-worktree

# Attach a workspace to an existing bookmark
/ce-worktree isolate feature/account-notifications

# Attach a workspace to the exact verified PR head
/ce-worktree isolate PR 1234

# Attach a workspace at an existing commit
/ce-worktree isolate abcdef1
```

Verify the requested base, bookmark, PR head, or revision before creating isolation. Preserve existing PR and source bookmarks.

---

## The Problem

"Make a workspace" is often the wrong default, because the agent may already be isolated:

- Nesting a workspace makes ownership and cleanup harder to verify
- A workspace created outside the harness's ownership contract may be invisible to it
- The local `.tmp/` parent must be ignored
- A date and meaningful slug make the workspace identifiable during retries and cleanup

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Resolve the absolute root with `jj workspace root` and identify its registration with `jj workspace list`. Check colocation with `jj git colocation status` from that root. Report existing isolation and reuse it under its current name. If the workflow requires colocation and the existing workspace lacks it, report the blocker. Do not rename, recreate, or silently modify it to enforce naming or colocation.

**2. Prefer the harness tool.** Request a colocated JJ workspace with the dated name below through the supported harness capability. Verify the registered name, path, and colocation while respecting its ownership and session lifecycle. If it cannot satisfy the requirements, report the compatibility blocker and use the safe stop/decision path.

**3. Native JJ creation.** In a standalone checkout, use the verified base revision and an absolute owned destination under the existing ignored local `.tmp/` parent. Capture the local date once. Normalize a meaningful slug from the task, PR, revision, or caller-supplied name, without adding a second date prefix. Example identities: `20261008-account-notifications`, `20261008-pr-1234`, `20261008-review-abcdef1`. Use the same identity for the workspace name and directory basename. Check both workspace registrations and destination paths for collisions; append `-2`, `-3`, and so on rather than overwriting. Keep the selected identity through retries, resumes, and midnight.

**New work** uses the verified approved base. **Attach** uses the verified named bookmark, tag, commit or PR head. For repository-scoped `gh` queries, run from the absolute target root with `GIT_DIR=$(jj git root)`.

If creation or verification fails on permissions or sandbox restrictions, report the failure and ask whether to work in the existing workspace or stop. Do not continue there implicitly.

---

## Quick Example

You are in a harness-managed JJ workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the existing workspace, reports its path and name, and continues in place.

In a standalone shell, after verifying the base and selecting an unused dated identity, create and verify it:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$absolute_destination") &&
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

The skill sets the order: detect first, defer to the harness, and avoid nesting or creating state it cannot manage. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers supply a meaningful task, PR, or revision identity for the dated workspace name.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, derive a meaningful slug from context. |
| `<work description>` | New work: create a dated workspace from the verified base |
| `isolate <bookmark\|tag\|commit>` | Attach a workspace to that verified revision |
| `isolate PR <n>` | Attach a workspace to the verified PR head |

Clean up only an authorized, disposable workspace that the run owns. Stop workers, verify its exact registered name and absolute path, prove integration when required, and preserve recovery references. Inspect tracked changes, conflicts, and ignored or untracked content. Copy required evidence outside the workspace and read it back; the removal snapshot does not protect ignored or untracked files.

Leave the target directory and move any active harness session to a surviving workspace before removal. Respect harness-owned lifecycle authority. From the surviving workspace's absolute root run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")`. Verify both deregistration in `jj workspace list` and directory disappearance. If either check fails, preserve the remaining state and report the blocker. Use `jj workspace forget` only to unregister while preserving files. Keep bookmark deletion separate; retain needed best, archive, and recovery references.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
