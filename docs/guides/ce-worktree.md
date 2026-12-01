# `ce-worktree`

> Put the work in an isolated Jujutsu workspace without disturbing the current checkout.

`ce-worktree` is the **isolation** skill. It checks for existing isolation first, then prefers the harness's supported colocated JJ workspace capability. When the harness supports agent-created isolation, the agent can use [`jj workspace`](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) directly and adopt the workspace through the harness's session mechanism.

---

## TL;DR

| Question | Answer |
|----------|--------|
| What does it do? | Detects existing isolation or creates a colocated JJ workspace under the local `.tmp/` workspace layout |
| When to use it | Starting work that should stay off the current checkout, or when `ce-work` / `ce-code-review` offers a worktree |
| What it produces | Either "already isolated, work here" or a new isolated JJ workspace, with its registered name, absolute path, and revision reported |
| Skip when | Single-task work that fits on a branch in the current checkout |

---

## Example invocations

Empty or a work description means **new work**. `isolate` plus a ref means **attach**. Reuse verified existing isolation rather than nesting.

```text
# New work. Detect isolation first; otherwise create a dated workspace from verified trunk.
/ce-worktree for the account-notifications feature

# Already isolated: report the existing workspace name, path, and revision
/ce-worktree

# Attach a worktree to an existing branch
/ce-worktree isolate feature/account-notifications

# Attach a worktree to a PR head on a local pr-1234 branch (so later commits can push back)
/ce-worktree isolate PR 1234

# Attach a worktree at an existing commit
/ce-worktree isolate abcdef1
```

Treat workspace identity separately from revision selection. Preserve existing PR and source bookmarks and avoid disturbing any other workspace attached to them.

---

## The Problem

"Make a worktree" is often the wrong default, because the agent is usually already in one:

- Nesting a new workspace may discard the benefits of existing isolation.
- A workspace the harness has not adopted may be invisible to its tools and lifecycle.
- Workspace files belong under the local ignored `.tmp/` parent.
- Meaningful names make isolated work easy to identify and resume.

## The Solution

Isolation is an ordered decision, not a create script.

**1. Detect existing isolation.** Resolve the absolute `jj workspace root` and verify its registered identity and harness ownership. Reuse and report the existing name, even if it has no date prefix. Do not rename, recreate, or modify existing isolation to satisfy new-workspace rules. In attach mode, verify the requested revision and use the existing workspace only when it is safe to do so.

**2. Prefer the harness tool.** Request the verified base and dated name through the harness's supported colocated JJ workspace capability. Verify the registration, destination basename, and `jj git colocation status` from the created absolute root. If required naming or colocation cannot be supported, report the compatibility blocker through the skill's existing decision path; respect harness ownership.

**3. Use the JJ workspace command when permitted.** Confirm local `.tmp/` is ignored, resolve the exact base, and set the absolute destination to `$workspace_root/.tmp/worktrees/$name`:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

Use the same `YYYYMMDD-<meaningful-kebab-case-slug>` for the registered workspace name and destination basename. Capture the local creation date once, normalize caller-supplied names without double-prefixing, and check both registered names and destination paths for collisions before appending `-2`, `-3`, and so on. Preserve the selected name across retries, resumes, and midnight. Resolve the actual trunk for new work and the requested branch, tag, commit, or PR head for attach. Keep PR/source bookmarks unchanged by workspace naming. For repository-scoped `gh`, run from the target workspace with `GIT_DIR=$(jj git root)`.

Verify isolation and adopt it through the harness's supported session mechanism before continuing. If creation fails on sandbox or permissions, report it and use the existing work-here-or-stop decision.

---

## Quick Example

You are in a verified harness-managed workspace. `ce-work` offers isolation. `/ce-worktree` reports its existing name and path and continues in place.

For new isolation, examples are `20261008-fix-email-validation` for a task, `20261008-pr-214` for a PR, and `20261008-review-efcb657` for a revision. On October 8, a caller name of `20261001-Fix_Email_Validation` normalizes to `20261008-fix-email-validation`. A collision with `20261008-pr-214` can yield `20261008-pr-214-2`; keep that name when resuming the next day. The PR's bookmark stays the same.

---

## When to Reach For It

Use `ce-worktree` when:

- The work should stay off the current checkout
- `ce-work` or `ce-code-review` offered a worktree

Skip it when:

- The work fits on a branch in the current checkout
- You are already isolated and do not need a second, parallel workspace (the skill detects this)

The skill coordinates isolation in order: detect first, defer to the harness, and verify the workspace before use. `ce-work` and `ce-code-review` share that order by calling this skill.

---

## Chain Position

On-demand isolation. Callers supply a meaningful task, PR, or revision slug and preserve the selected dated identity on resume.

```text
/ce-work         ->  /ce-worktree   (optional isolation before implementation)
/ce-code-review  ->  /ce-worktree   (review a PR without touching in-progress work)
```

---

## Reference

| Argument | Effect |
|----------|--------|
| _(empty)_ | Detect isolation. If none, new-work fallback needs a name from context. |
| `<work description>` | New work: create a dated JJ workspace from verified trunk |
| `isolate <branch\|tag\|commit>` | Attach a JJ workspace to the verified revision |
| `isolate PR <n>` | Attach a JJ workspace to the verified PR head |

Stop workers before cleanup and move any active harness session to a surviving workspace. Verify the exact registered name, absolute path, run ownership, authorization, and integration where required. Preserve recovery references and copy and read back required evidence outside the target. Check tracked changes, conflicts, and ignored or untracked files; the removal snapshot does not protect ignored or untracked content. Leave unrelated, ambiguous, referenced, or non-disposable state intact and follow harness-owned lifecycle rules.

```bash
(cd "$surviving_workspace_root" && jj workspace list)
(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
```

Verify both deregistration and directory disappearance. If cleanup is incomplete, preserve remaining state and report the blocker. Use `jj workspace forget` only to unregister while preserving files. Handle bookmark deletion separately; keep recovery, archive, best, and any still-needed bookmarks.

---

## See Also

- [`/ce-work`](./ce-work.md): offers this skill as its isolation option
- [`/ce-code-review`](./ce-code-review.md): offers worktree isolation for concurrent review
- [`/ce-commit`](./ce-commit.md): commit in the isolated tree without shipping
