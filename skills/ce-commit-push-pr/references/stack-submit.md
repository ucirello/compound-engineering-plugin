# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

## Probe

Run `gh` with the absolute cwd and `GIT_DIR` from `context.md`. Before any `gh stack` action that can check out a branch or write stack state, verify colocation with `jj git colocation status` and verify that the CLI addresses this workspace's checkout and metadata. A shared Git directory by itself does not prove that a linked workspace's checkout is targeted. Require a clean, conflict-free checkout for CLI checkout operations; preserve the original tip and ignored or untracked files, and stop if the CLI cannot safely operate on this workspace. Re-read `jj status`, bookmarks and commit IDs after each checkout or import-affecting CLI action. Never invoke Git directly to repair or synchronize the stack.

```bash
command -v gh
gh stack view --json
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Classification moves `HEAD`, so record your work branch and its tip **before** classifying and return to them before construction. Construction reads the checked-out branch as the original; if you classify in place, it takes the parent as the original and drops your commits from the layers.

- **In a stack** (exit 0 — parent now checked out) — plan the layers from your restored work branch, then check the parent out again and run `gh stack add` from there, so the layer sits above the parent the user named. Exit **5** means that parent is not the top: residual. Never clear it with `gh stack top`, which succeeds only by parenting the new layer onto a different layer.
- **Standalone** (exit 2 — nothing checked out) — use the head resolution in `gh-stack-cli.md` and verify a local bookmark sits **at `headRefOid`**. When that name already exists at another commit, stop with a residual. For a branch with no PR, fetch and verify that ref directly; there is no PR author to check there, so the branch can only serve as a trunk. Then run `gh stack init --base "<parent-branch>" …` to keep the parent as an untouched trunk, or list the parent's branch first to adopt it as the bottom layer — the latter only when `author` is the current user.
- **Unproven** — a residual, not a guess: a wrong "standalone" is what creates the second stack, as are exit 6 and exit 9.

Use the `init` form chosen here in place of the generic one shown in construction, whose `--base` would leave an adopted parent unmanaged. In construction, `<base>` is the parent's tip. `references/branch-creation.md` branches from the repo default and must not be followed when a parent was named. Require a branch name taken from a PR to match `[A-Za-z0-9._/-]+`, pass it as a literal argument, and stop with a residual if it fails validation.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

Any explicit new upstack branch the user already directed must base from the **authoritative parent tip** after fetch: prefer `<parent>@<tracking-remote>` when current for the confirmed stack layer; if the parent's latest work is only local, use that verified local bookmark. A new unmanaged local name can be created at the exact parent with `jj bookmark create "<branch-name>" -r "<parent-tip>"`; managed layers must also be registered by the stack CLI as described here. Stop if alignment would overwrite uncommitted or ignored files; in `mode:pipeline`, report the blocker without asking. Never stash or remove colliding files. Do not use the default-branch creation flow for a named upstack parent or substitute `origin` for the verified tracking remote.

## Retrospective construction

Before ordinary Step 3 (commit and push), inspect the **complete change set** against the resolved base: existing commits plus tracked and untracked working changes. Derive the **smallest useful set of linear, independently reviewable layers** in dependency order, foundation first. Each layer must be coherent against its parent and must not depend on an upstack layer. Use whole-file groups or existing commit boundaries.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom-layer path from the bookmark associated with the work when retrospective construction began. If construction starts on the resolved default bookmark and no parent was named, follow `references/branch-creation.md` to fetch and resolve its safe base, including the unpushed-local-commit decision. For an existing feature bookmark, fetch the resolved base from Topology with `jj git fetch --remote "<base-remote>" --branch "exact:<base>"`, verify the remote bookmark, and use its exact tip as the bottom parent. When Topology already resolved the parent to a verified local bookmark, use that instead. Record the original bookmark and tip, preserving a recovery bookmark before any operation that could move them. Do not classify the feature commits between the bottom parent and original tip as unpushed commits on the local default or carry the whole feature tip into the bottom layer. Each upstack layer starts from its immediate parent.

For uncommitted whole-file groups on an existing feature bookmark, use JJ's snapshot of the original work as the source of each planned group's paths. Keep it recoverable until the constructed top is verified complete. Files named by `exclude:<paths>` belong to no layer; leave them exactly as found. If preserving them precludes a clean CLI checkout, report the blocker instead of clearing or moving them. You may construct JJ layers first and adopt their bookmarks bottom-to-top; for a named parent already in a stack, use `gh stack add` only from that verified parent as directed in Topology.

For each planned layer, start a new change at its exact parent, populate only the verified whole-file group from the original snapshot with `jj restore --from "<snapshot-id>" --into @` and exact filesets (include planned deletions), and verify its diff and parent. Use `commit-and-push.md`'s full history and Go guidance to compose each message. Describe the layer's changes and include the implementation-unit reference when applicable, following that same guidance. Commit with `jj commit -m "<message composed from the standards above>"` and exact owned filesets; set the layer bookmark to that verified commit. When the manager has already created the layer bookmark, verify it still points at the expected parent before advancing it. Never publish a recovery bookmark.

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
