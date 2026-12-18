# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill rather than a core-loop step. It checks for existing isolation first, then prefers the harness's own colocated JJ workspace capability. When neither applies, it uses `jj workspace add --colocate` and adopts the workspace in the harness session when supported.

There is no bundled script. The agent runs JJ from the absolute workspace root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing workspace, prefers the harness tool, else runs `jj workspace add --colocate` under the local `.tmp/` workspace parent |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers workspace isolation |
| What it produces | Either "already isolated, work here" or a new isolated workspace, with absolute path, workspace name, and base reported |
| Skip when | Single-task work that fits in the current workspace |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. In an existing compatible isolated workspace, work in place rather than nesting.

```text
# New work. Detect isolation first; if none, create e.g. 20261008-account-notifications from verified trunk.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report path, name, and revision; stay here
/ce-worktree

# Isolate an existing bookmark
/ce-worktree isolate feature/account-notifications

# Isolate a verified PR head; workspace e.g. 20261008-pr-1234, bookmark pr-1234 stays unchanged
/ce-worktree isolate PR 1234

# Isolate an existing revision; workspace e.g. 20261008-review-abcdef1
/ce-worktree isolate abcdef1
```

If the requested work already has an isolated workspace, report its registered name and path, and take the skill's reuse decision path rather than silently creating another workspace.

---

## The Problem

"Make a workspace" is often the wrong default, because the agent may already be isolated:

- Nesting isolation can put work somewhere the active session is not using
- Bypassing the harness can leave it unable to find, adopt, or clean up the workspace
- Keep workspace destinations in the ignored local `.tmp/` area
- A dated task, PR, or revision slug makes the workspace identifiable

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Resolve the absolute workspace root with `jj workspace root`, identify the registered workspace, and verify colocation with `jj git colocation status` from that root. Reuse verified existing isolation under its current name; do not rename, recreate, or silently modify it to meet new-creation rules. Report incompatibility through the skill's safe decision path.

**2. Prefer the harness tool.** If the harness owns isolation, use its supported colocated JJ capability and verify the resulting state, including the requested name for new creation. If it cannot satisfy these requirements, report the compatibility blocker; honor its ownership and lifecycle.

**3. Create with JJ only when neither applies.** Confirm the local `.tmp/` parent is ignored. Verify the base revision. Capture the local creation date once and use `YYYYMMDD-<meaningful-kebab-case-slug>` as both the workspace name and destination basename. Normalize caller-supplied names without double-prefixing; check registrations and destination paths and append `-2`, `-3`, etc. on collisions. Keep the selected identity across retries and resumes, even after midnight.

The two modes share the creation path. **New work** starts from the task's verified base or configured trunk. **Attach** starts from the verified bookmark, tag, revision, or PR head. Keep existing source and PR bookmarks unchanged. Run repository-scoped `gh` as `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`.

On creation, adoption, or permission failure, report the blocker and take the skill's safe decision path before continuing without isolation.

---

## Quick Example

You are in a harness-managed workspace created at session start. `ce-work` offers isolation. `/ce-worktree` verifies the existing workspace, reports its path, registered name, and revision, and continues in place.

In a plain terminal workspace with no native tool, the same prompt verifies the base, confirms `.tmp/` is ignored, and creates and verifies the workspace:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_owned_destination")
(cd "$absolute_owned_destination" && jj git colocation status)
```

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered workspace isolation

Skip it when:

- The work fits in the current workspace
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill keeps isolation ordered: detect first, defer to the harness, and avoid nesting or creating state the session cannot adopt. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers pass or select a meaningful task, PR, or revision name using the same dated identity rules for new creation.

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
| `isolate <bookmark\|tag\|commit>` | Isolate the verified revision in a dated workspace |
| `isolate PR <n>` | Isolate the verified PR head in a dated workspace without renaming its bookmark |

Use JJ from an absolute workspace root:

```bash
(cd "$surviving_workspace_root" && jj workspace list)
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Remove only an authorized, disposable, run-owned workspace and respect harness-owned cleanup. Stop workers, leave the target, and move any active harness session to the survivor. Verify the registered name, absolute path, and ownership; prove integration where required, preserve recovery references, and copy required evidence outside the target and read it back. Inspect tracked changes, conflicts, and ignored/untracked content: removal snapshots the working copy but does not protect ignored or still-untracked files. After removal, verify both deregistration and directory disappearance; if either fails, keep the remaining state and report the blocker. Use `jj workspace forget` only when unregistering while keeping files. Handle bookmark deletion separately and preserve needed references.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers workspace isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
