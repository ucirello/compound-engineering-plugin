# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

## Probe

Use the absolute workspace root and the scoped `gh` command form from [Context](context.md) for all commands. Check colocation with `jj git colocation status` before any stack-manager operation that checks out branches, and preserve JJ's working state. If the installed manager cannot operate safely in this workspace or policy disallows its required behavior, report a compatibility residual using the required/soft split below. Never fall back to the Git executable.

```bash
command -v gh
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh stack view --json)
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Classification can move the underlying checkout, so record the original JJ working change, feature bookmark and exact tip before classifying. Never allow the manager to switch a workspace that has unrelated edits, conflicts, or ignored/untracked paths that could collide. If isolation is necessary, load `ce-worktree` to reuse compatible isolation or create an explicitly colocated JJ workspace at the verified revision. Let that skill choose the stable `YYYYMMDD-<meaningful-kebab-case-slug>` name and matching local destination basename, verify colocation from the new absolute root and leave the original bookmarks unchanged. Resume construction from the captured original revisions, not the checkout changed by classification.

- **In a stack** (exit 0 — parent now checked out) — plan the layers from your restored work branch, then check the parent out again and run `gh stack add` from there, so the layer sits above the parent the user named. Exit **5** means that parent is not the top: residual. Never clear it with `gh stack top`, which succeeds only by parenting the new layer onto a different layer.
- **Standalone** (exit 2 — nothing checked out) — resolve `<parent-branch>` with `gh pr view "<n>" --json headRefName,headRefOid,headRepository,headRepositoryOwner,author`. Verify the exact head via `jj git fetch` of that bookmark from the matching head remote. Use `jj bookmark create <parent-branch> -r <headRefOid>` when absent. If a conflicting local name exists or the exact head cannot be obtained, stop with a residual. For a branch with no PR, fetch and verify the exact ref; it can serve only as a trunk. Run `gh stack init --base "<parent-branch>" …` to leave the parent as an untouched trunk, or list it as the first layer to adopt it only when its PR author is the current user.
- **Unproven** — a residual, not a guess: a wrong "standalone" is what creates the second stack, as are exit 6 and exit 9.

Use the `init` form chosen here in place of the generic one shown in construction, whose `--base` would leave an adopted parent unmanaged. In construction, `<base>` is the parent's tip. `references/branch-creation.md` branches from the repo default and must not be followed when a parent was named. Validate PR branch names against `[A-Za-z0-9._/-]+` and pass them as literal arguments; stop with a residual if validation fails.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

An explicit new upstack layer must start at the **authoritative parent tip**: prefer the fetched `<parent>@<tracking-remote>` if current; when the confirmed parent is ahead with unpublished work, use its verified local tip. For a managed parent, register the layer through `gh stack add` from that parent (including its exit-5 rule above). Otherwise create a JJ bookmark at the exact planned layer tip and adopt it during initialization. Do not use the default-branch flow for an upstack layer. If a switch would overwrite unrelated or ignored files, stop with a residual; never stash or remove them.

## Retrospective construction

Before ordinary Step 3 (commit and push), inspect the **complete change set** against the resolved base: existing commits plus tracked and owned new working files. Derive the **smallest useful set of linear, independently reviewable layers** in dependency order, foundation first. Each layer must be coherent against its parent and must not depend on an upstack layer. Use whole-file groups or existing commit boundaries.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom parent from the original bookmark and captured tip. If construction starts on the default bookmark and no parent was named, follow the base resolution in `references/branch-creation.md`, including the unpushed-local-commit decision. On an existing feature bookmark, fetch and verify the repo's default bookmark unless Topology has already verified an explicit parent. Preserve the original tip with a recovery bookmark before operations that could move it. Feature commits between the bottom parent and original tip belong in the layer plan, not in the local-default carry decision or all in the bottom layer. Each upstack layer has its immediate predecessor as parent.

Construct uncommitted whole-file groups without moving the original working copy: capture its exact snapshot and keep a local recovery reference until completeness is verified. For each layer, follow the full message instructions and source excerpts in [Committing and pushing](commit-and-push.md), anchoring the style sample at verified parent history. Describe the layer's own outcome and identify its plan Implementation Unit when exactly one is already in hand, using the repository's syntax. From the absolute workspace root:

```sh
(cd "$workspace_root" && jj new --no-edit -m "<message composed from the standards above>" "<verified-parent-tip>")
(cd "$workspace_root" && jj restore --from "<original-snapshot>" --into "<new-layer-change-id>" -- <owned-layer-paths>)
```

Capture the new layer's stable change ID from the creation result and verify its updated commit, parent, files and lack of conflicts before naming it. Repeat in dependency order. Use only paths whose entire desired state belongs in that layer, including intended deletions. `exclude:<paths>` files belong to no layer and remain untouched; compare the final tree to the original with those paths excluded. Register exact layer commits by their bookmarks; allow manager checkout only where doing so preserves original and unrelated state.

For committed work whose boundaries already match the plan, create or reuse one bookmark at each planned commit tip and adopt them bottom-to-top with `gh stack init --base "<base>" "<bottom-branch>" "<next-branch>" ...`. Reuse the original feature bookmark only when its unchanged tip is one of those tips. For an existing managed stack, add from the verified parent as above and advance only the run-owned layer bookmark to its exact commit, checking that the manager sees the same commit. If unpublished commits need rearrangement, keep a recovery bookmark at the original tip before rewriting. After construction, run `gh stack view --json` and verify parent relationships against exact JJ commits and the plan, including the complete original change set at the top.

## Submit (ready / non-draft)

Apply the **Project publishing gate** before submitting the stack.

Before submit, resolve the ordinary `pr_teaching_archive` / `archive:on|off` gate. If archival is on, stop with a residual before `gh stack submit`; do not create an explainer commit after submission or silently disable requested archival. The user can rerun with `archive:off` to use the safe post-submit description path until stack archival has a manager-aware route.

Before submit, inspect the stack's open PRs (`gh stack view --json` / `gh pr view`) for any **existing draft** layers. If any draft already exists that the author did not explicitly ask to open this run, do **not** pass `--open` (GitHub documents `--open` as also marking existing PRs ready for review). In that case, submit with `gh stack submit --auto` only, then treat the remaining drafts as a hard residual before babysit when babysit is on. Never mark someone's work-in-progress drafts ready.

When no existing drafts are present (or the user explicitly authorized opening every layer):

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh stack submit --auto --open)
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
