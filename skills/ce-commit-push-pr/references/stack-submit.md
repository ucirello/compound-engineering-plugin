# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

Use `context.md` for the absolute target workspace root and `GIT_DIR=$(jj git root)` on every repository-scoped `gh` call below. Build and name commits with JJ; use `gh stack` for its stack metadata and submission. Before any stack command that checks out branches, verify colocation with `jj git colocation status` and verify the CLI will target this workspace rather than another checkout or a bare/shared backend. Do not run a checkout-capable command against uncertain checkout state. If colocation, clean state, or an unambiguous checkout context cannot be established without moving unrelated work, report the compatibility residual; never fall back to Git.

## Probe

```bash
command -v gh
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh stack view --json)
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Classification changes the CLI checkout, so record the work bookmark, exact commit, `@` change ID, and intended layer range **before** classifying. If owned changes are uncommitted, record their whole-file groups in recoverable local JJ changes before allowing a checkout; do not move any excluded paths. Verify `jj status` and the relevant bookmarks after any CLI checkout; continue using the verified original IDs for construction, not the checked-out parent as the source. Before running any checkout-capable command, preserve the original state and check ignored/untracked paths for collisions as well as tracked changes and conflicts.

- **In a stack** (exit 0 — parent now checked out) — plan the layers from the recorded work tip, then register them from the requested parent as described in construction below. Exit **5** from `gh stack add` means that parent is not the top: residual. Never clear it with `gh stack top`, which would parent the new layer onto a different layer.
- **Standalone** (exit 2 — nothing checked out) — resolve `<parent-branch>` and its commit using `gh-stack-cli.md`. Create a bookmark at `headRefOid` when absent. If the name exists at another commit, stop with a residual rather than moving it. From a branch with no PR, fetch and verify that exact remote bookmark; it can only serve as a trunk. Then run `gh stack init --base "<parent-branch>" …` to keep the parent as an untouched trunk, or list the parent's bookmark first to adopt it as the bottom layer — the latter only when `author` is the current user.
- **Unproven** — a residual, not a guess: a wrong "standalone" is what creates the second stack, as are exit 6 and exit 9.

Use the `init` form chosen here in place of the generic one shown in construction, whose `--base` would leave an adopted parent unmanaged. In construction, `<base>` is the parent's tip. Do not use `branch-creation.md` when a parent was named. Require a branch name taken from a PR to match `[A-Za-z0-9._/-]+` before it reaches a command and pass it as a literal argument, never as shell source.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

Any explicit new upstack branch must start from the **authoritative parent tip** after fetch: use `<parent>@<tracking-remote>` when it is current for the verified layer; use the local parent bookmark when its verified latest work has not yet been pushed. Build on that exact parent and register the new layer with `gh stack add` from that parent. Do not guess the remote or use the default-branch creation path. If a switch would overwrite uncommitted or ignored files, stop and report the colliding paths; do not stash or remove them.

## Retrospective construction

Before ordinary Step 3 (commit and push), inspect the **complete change set** against the resolved base: existing commits plus owned working-copy changes. Derive the **smallest useful set of linear, independently reviewable layers** in dependency order, foundation first. Each layer must be coherent against its parent and must not depend on an upstack layer. Use whole-file groups or existing commit boundaries; do not force a hunk-level split.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom-layer path from the work bookmark and exact tip recorded before classification. If starting on the default bookmark without a named parent, follow `branch-creation.md`, including its unpushed-local-commit decision. For an existing feature, fetch the resolved base from Topology and use its exact remote tip unless a verified local parent was chosen. Keep a recovery bookmark at the original tip before any operation that could change it. Do not carry the entire feature tip into the bottom layer or treat feature commits as unpublished default-bookmark commits. Every layer must start at its exact immediate parent.

Use path-scoped `jj commit` from `commit-and-push.md` to capture uncommitted groups bottom-to-top, retaining unselected changes in `@`. Before composing **each** layer description, follow that reference's complete Go guidance and inspect several JJ subjects and bodies at the layer's task-relative history anchor. Include the layer's known plan unit when applicable. Preserve the original change set with the recovery reference until the top is verified. Files in `exclude:<paths>` belong to no layer; if checkout or construction cannot leave them exactly as found, stop with a residual.

Create or reuse a JJ bookmark at each verified layer tip. For a fresh stack, make those refs available through colocation and adopt them bottom-to-top with `gh stack init --base "<base>" "<bottom-branch>" "<next-branch>" ...`, including the already-matching-commit case. Reuse the original bookmark only when its unchanged tip is a planned tip. For an existing managed stack, register each new layer with `gh stack add` from its intended parent, then use JJ to place the planned unpublished layer commits atop that parent and advance only the new layer bookmark. Verify the checkout context again before adding the next layer; do not let the CLI choose a different parent. After construction, run `gh stack view --json` and verify immediate-parent relationships and that the top contains the complete owned change set before submit.

## Submit (ready / non-draft)

Apply the **Project publishing gate** before submitting the stack.

Before submit, resolve the ordinary `pr_teaching_archive` / `archive:on|off` gate. If archival is on, stop with a residual before `gh stack submit`; do not create an explainer commit after submission or silently disable requested archival. The user can rerun with `archive:off` to use the safe post-submit description path until stack archival has a manager-aware route.

Before submit, inspect the stack's open PRs (`gh stack view --json` / `gh pr view`) for any **existing draft** layers. If any draft already exists that the author did not explicitly ask to open this run, do **not** pass `--open` (GitHub documents `--open` as also marking existing PRs ready for review). In that case, submit with `gh stack submit --auto` only, then treat the remaining drafts as a hard residual before babysit when babysit is on. Never mark someone's work-in-progress drafts ready.

When no existing drafts are present (or the user explicitly authorized opening every layer):

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh stack submit --auto --open)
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
