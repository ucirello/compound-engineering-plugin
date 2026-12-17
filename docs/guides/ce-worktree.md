# `ce-worktree`

> Put the work in an isolated JJ workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill, a JJ workflow tool rather than a core-loop step. It detects existing isolation first, then prefers a harness tool that supports named colocated JJ workspaces. When no such harness lifecycle applies, it creates an explicitly colocated JJ workspace and adopts it through the harness's supported session mechanism.

There is no bundled script. The agent runs JJ commands from the target workspace's absolute root.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects an existing workspace, prefers a compatible harness tool, else uses `jj workspace add --colocate` in local `.tmp/` |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated worktree, with path and branch reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. If this checkout is already a linked worktree, every form works in place rather than nesting.

```text
# New work. Detect isolation first. If none, create a workspace such as 20261008-account-notifications from the verified trunk revision.
/ce-worktree for the account-notifications feature

# Already isolated (common in Orca or Cursor): report path and branch, stay here
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Attach a worktree to a PR head on a local pr-1234 branch (so later commits can push back)
/ce-worktree isolate PR 1234

# Attach a worktree at an existing commit
/ce-worktree isolate abcdef1
```

If the named ref is already the subject of work in another workspace, report that path and resolve ownership before proceeding. Preserve existing PR and source bookmarks.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Nesting a workspace can disturb already-isolated work
- Creating one behind the harness's back can leave it unable to list, open, or clean up that workspace
- If local `.tmp/` is not ignored, the extra tree can appear in the working-copy snapshot
- Auto-generated names like `worktree-jolly-beaming-raven` hide what the tree is for

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Correlate the absolute `jj workspace root`, JJ workspace registration, and harness ownership. Reuse verified existing isolation under its existing name. Do not rename, recreate, or modify it just to enforce naming or colocation. In attach mode, verify the target revision and preserve unrelated work before selecting it in place.

**2. Prefer the harness tool.** Request its supported colocated JJ capability and the selected date-prefixed name, and verify both. Preserve harness ownership and session adoption. If the harness owns isolation but does not support the required creation, name, or adoption, report a compatibility blocker through the skill's safe decision path.

**3. Native JJ creation.** Confirm the local `.tmp/workspace/` parent is ignored. Capture the local `YYYYMMDD` date once and normalize the task, PR, revision, or caller-supplied name to a meaningful kebab-case slug without adding a second date prefix. Use the same `YYYYMMDD-slug` as the registration and directory basename. Check both for collisions; use `-2`, `-3`, and so on without overwriting. Preserve the selected name across retries, resumes, and midnight. Examples: `20261008-fix-email-validation`, `20261008-pr-214`, and `20261008-review-efcb657`.

For **new work**, resolve the actual default branch or explicitly chosen base. For **attach**, resolve the exact named bookmark, tag, commit, or PR head. A local `pr-<n>` alias is optional and requires authorization; it is separate from the verified fork, remote, and push destination. Preserve existing PR and source bookmarks. Run repository-scoped `gh` in the target workspace with `GIT_DIR=$(jj git root)`.

If creation or verification fails, the skill reports the blocker and uses the safe decision path rather than continuing in the current checkout or bypassing the harness.

---

## Quick Example

You are in a managed JJ workspace created at session start. `/ce-worktree` verifies existing isolation, reports its path and registered name, and continues in place.

In a plain terminal with no harness isolation lifecycle, after selecting the name and verified base, create and verify the workspace:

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

The skill is the order: detect first, defer to the harness, do not nest or create phantom state. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers supply a meaningful task, PR, or revision identity; new workspace names follow the dated scheme above.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a dated workspace from the verified base |
| `isolate <branch\|tag\|commit>` | Attach a worktree to that ref |
| `isolate PR <n>` | Attach to the exact PR head; optionally create an authorized local `pr-<n>` alias |

To retire a disposable run-owned workspace, stop its workers and move any active session to a surviving workspace. Verify the target's exact registered name, absolute path, ownership, integration when required, and cleanup authorization; use the harness-owned lifecycle where applicable. Preserve recovery references and copy and read back required evidence outside the target. Inspect tracked changes, conflicts, ignored and untracked files; the removal snapshot does not protect ignored files or files left untracked. Do not remove unrelated, ambiguously owned, referenced, or non-disposable state.

```bash
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
(cd "$surviving_workspace_root" && jj workspace list)
test ! -e "$verified_absolute_destination" && test ! -L "$verified_absolute_destination"
```

Verify both deregistration and directory disappearance; deletion failures can be warnings. If cleanup is incomplete, retain remaining state and report the blocker. Use `jj workspace forget` only to unregister while preserving files. Bookmark deletion is separate; preserve best, archive, and recovery bookmarks and any reference still in use.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
