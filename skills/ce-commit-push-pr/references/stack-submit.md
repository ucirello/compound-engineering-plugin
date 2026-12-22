# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

Use the workspace cwd and `GIT_DIR` convention from `references/context.md` for all JJ and `gh` calls below. Construct commits and bookmarks with JJ. The retained `gh stack` interface owns GitHub stack registration and submission, including explicit manager operations that can update the colocated checkout. Before those operations, verify `jj git colocation status`, exact targets and collision safety; run checkout-changing manager operations only from a clean workspace without ignored or untracked files at risk. Snapshot and reconcile the resulting state with JJ, verifying with `jj status`, `jj log` and `jj bookmark list` before proceeding. If the manager cannot identify the intended checkout or adopt the verified bookmarks, report the compatibility residual; do not invoke Git directly or create a second stack.

## Probe

```bash
command -v gh
gh stack view --json
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Classification can change the colocated checkout. Record the original JJ working change, work bookmark and tip **before** classifying, protect unpublished work with a recovery bookmark, and restore the verified original change with JJ before constructing layers. If classification cannot safely run from the current workspace, stop with a residual and preserve the work.

- **In a stack** (exit 0 — parent now checked out) — plan the layers from the verified original change. To extend, the manager must register each new branch above its exact named parent with `gh stack add`; verify the manager sees that parent as its current head before invoking. Exit **5** means that parent is not the top: residual. Never clear it with `gh stack top`, which succeeds only by parenting the new layer onto a different layer.
- **Standalone** (exit 2 — nothing checked out) — resolve `<parent-branch>` first: run `gh pr view "<n>" --json headRefName,headRefOid,author`, then make sure a local branch sits **at `headRefOid`**. Create it when absent. When that name already exists, verify it is at that commit and stop with a residual otherwise: the name may belong to an unrelated or stale branch, and resetting it can drop unpushed commits. From a branch with no PR, fetch and verify that ref directly; there is no PR author to check there, so the branch can only serve as a trunk. Then run `gh stack init --base "<parent-branch>" …` to keep the parent as an untouched trunk, or list the parent's branch first to adopt it as the bottom layer — the latter only when `author` is the current user.
- **Unproven** — a residual, not a guess: a wrong "standalone" is what creates the second stack, as are exit 6 and exit 9.

Use the `init` form chosen here in place of the generic one shown in construction, whose `--base` would leave an adopted parent unmanaged. In construction, `<base>` is the parent's tip. `references/branch-creation.md` starts from the repo default and must not be followed when a parent was named. Require a branch name taken from a PR to match `[A-Za-z0-9._/-]+` and pass it as an argv value; stop with a residual on a name that fails.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

Any explicit new upstack branch the user already directed must base from the **authoritative parent tip** after fetch: prefer `<parent>@<tracking-remote>` when that tip is current for the confirmed stack layer; if the latest parent work is only local, use the verified local parent bookmark. Begin the JJ layer with `(cd "$workspace_root" && jj new "<parent-tip>")` only when no unrelated, excluded or ignored work is at risk. If there are colliding paths, stop and ask the user to handle them, or report the blocker in pipeline mode. Do not stash or remove them. Do not follow the default-base flow for an upstack layer.

## Retrospective construction

Before ordinary Step 3 (commit and push), inspect the **complete change set** against the resolved base: existing commits and working changes, including newly snapshotted files. Derive the **smallest useful set of linear, independently reviewable layers** in dependency order, foundation first. Each layer must be coherent against its parent and must not depend on an upstack layer. Use whole-file groups or existing commit boundaries.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom-layer path from the original JJ bookmark or ancestry. If starting on the default without a named parent, follow `references/branch-creation.md`, including its unpushed-local-commit decision. From a feature bookmark, fetch and verify the exact base tip from Topology instead; a parent already verified locally may be used directly. Keep the original tip on a recovery bookmark before any operation that could move it. Do not treat existing feature commits as unpushed default commits or carry the whole feature tip into the bottom layer. Every upstack layer starts from its immediate parent.

For uncommitted whole-file groups already based correctly, use successive scoped `jj commit` calls per `references/commit-and-push.md`: each leaves the remaining files in the new working change above its parent. When existing unpublished commits must be rearranged, preserve the original tip and working change, use JJ to assemble only the approved layers in dependency order, and verify each owned diff against its parent. Keep recovery state until the constructed top is verified complete. Files named by `exclude:<paths>` belong to no layer; do not move or overwrite them. If positioning the work or registering the stack would touch those files, preserve them and report the residual.

Read the complete **Message standards** section in `references/commit-and-push.md` before composing any layer's message. Use the applicable parent history, and include the already-known plan Implementation Unit ID only when the layer maps to that unit. Create each local bookmark at its verified committed layer tip. For a new stack, register the completed bookmarks bottom-to-top with `gh stack init`; for a managed extension, register via `gh stack add` at the verified parent, then move only that new layer's bookmark to the exact JJ commit and verify the manager still reports the intended parent and head.

For committed work whose existing commit boundaries already match the plan, create or reuse one branch at each planned commit tip and adopt them bottom-to-top with `gh stack init --base "<base>" "<bottom-branch>" "<next-branch>" ...`. Reuse the original feature branch only when its unchanged tip is one of those planned tips. If unpublished commits need rearrangement, keep a recovery branch at the original tip before rewriting. After construction, run `gh stack view --json`; verify the reported order matches the plan and the top layer contains the complete original change set before submit.

## Submit (ready / non-draft)

Apply the **Project publishing gate** before submitting the stack.

Before submit, resolve the ordinary `pr_teaching_archive` / `archive:on|off` gate. If archival is on, stop with a residual before `gh stack submit`; do not create an explainer commit after submission or silently disable requested archival. The user can rerun with `archive:off` to use the safe post-submit description path until stack archival has a manager-aware route.

Before submit, inspect the stack's open PRs (`gh stack view --json` / `gh pr view`) for any **existing draft** layers. If any draft already exists that the author did not explicitly ask to open this run, do **not** pass `--open` (GitHub documents `--open` as also marking existing PRs ready for review). In that case, submit with `gh stack submit --auto` only, then treat the remaining drafts as a hard residual before babysit when babysit is on. Never mark someone's work-in-progress drafts ready.

When no existing drafts are present (or the user explicitly authorized opening every layer):

```bash
gh stack submit --auto --open
```

`--auto` alone creates drafts, and babysit skips drafts by default. When babysit is on, a draft-only outcome is a hard residual (or a step to mark the PRs ready) before the babysit handoff. Never treat drafts as a successfully shipped stack.

After submit, map every PR created in this run back to its head branch and explicit PR URL. For each new PR, pass that URL to ordinary PR-description composition so PR mode derives the immediate parent and exact head, then apply the result with `gh pr edit "<pr-url>"`. Never rely on the restored current branch to select the PR. Existing stack PRs retain their titles and bodies unless the current invocation explicitly requested a rewrite; `mode:pipeline` keeps the documented conservative no-rewrite default. Do not invent stack-specific title improvements in this skill.

## Forbidden on managed members

```bash
gh pr merge …
```

Landing uses `gh stack merge` only, run by `ce-babysit-pr` under `posture:stack-land` or by the user.

## Ownership

Step 5 exclusively owns stack submission and the post-submit description steps above, for PRs created in this run. No earlier step submits.
