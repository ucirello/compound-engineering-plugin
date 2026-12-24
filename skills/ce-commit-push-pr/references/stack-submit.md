# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

## Probe

For every repository-scoped `gh` call (including `gh stack`), use the absolute workspace cwd and `GIT_DIR` preamble in `references/context.md`. Keep the stack CLI for manager operations; use JJ for revision inspection and construction. Before a manager operation that can check out or change refs, require a clean, conflict-free workspace, verify colocation with `jj git colocation status` from that root, and check that changes to the tree cannot overwrite ignored or untracked contents. If the manager cannot safely operate with this workspace, report a residual.

```bash
command -v gh
gh stack view --json
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Classification with `gh stack checkout` can move the backing checkout, so record the work bookmark and full tip before classifying. After any manager checkout, reconcile JJ and verify the exact observed revision and bookmark with `jj status` and `jj log` from the workspace root before using it. Return to the recorded JJ work revision with `jj new <verified-work-tip>` only when clean and safe, and verify its identity before construction. A mismatch is a residual; never use checkout to discard work.

- **In a stack** (exit 0) — plan layers from the preserved work tip and add only above the parent the user named. Verify manager position before `gh stack add`; exit **5** means the parent is not the top, a residual. Never clear it by switching to a different layer.
- **Standalone** (exit 2) — read `gh pr view "<n>" --json headRepository,headRepositoryOwner,headRefName,headRefOid,author`. Match the exact remote and bookmark; fetch the named head branch from that remote if needed. Create the local bookmark at the exact `headRefOid` when absent. If an existing name points elsewhere or the exact commit is unavailable, stop with a residual. For a branch without a PR, fetch and verify the named branch directly and use it only as a trunk. Use `gh stack init --base "<parent-branch>" …` to keep the parent untouched, or adopt its bookmark as the bottom layer only when the PR author is the current user.
- **Unproven** — report a residual, including exits 6 and 9; do not create a second stack.

Pass user or PR-supplied names as literal argv arguments and validate that branch names fit `[A-Za-z0-9._/-]+`; never interpolate them as shell syntax. The selected parent tip replaces the default base for a named parent.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

An explicit new upstack bookmark bases from the **authoritative parent tip**: fetch the parent bookmark on its verified tracking remote and use it only if current; an unpublished local parent can be authoritative before the first submit if independently verified. Use exact commit IDs and the immediate parent, never an assumed `origin` or the repository default. Preserve local changes and ignored files; a collision or uncertain target is a residual.

## Retrospective construction

Before ordinary Step 3 (commit and push), inspect the **complete change set** against the resolved base: existing commits plus intended working-copy changes, including newly added paths. Derive the **smallest useful set of linear, independently reviewable layers** in dependency order, foundation first. Each layer must be coherent against its parent and must not depend on an upstack layer. Use whole-file groups or existing commit boundaries; never force a hunk split.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom parent from the original work lineage. On the default line with no named parent, follow `references/branch-creation.md`, including the unpushed-local decision. On a feature line, fetch and verify the exact resolved base tip; if Topology already verified a specific local parent, use that instead. Record a recovery bookmark at the original work tip before rewriting unpublished changes. Do not carry the whole feature history into the bottom layer just because it is reachable locally.

Use existing commit boundaries when they already match the plan. For whole-file groups in one working change, follow `references/commit-and-push.md`: commit only the bottom layer's paths from `@`, repeat for each next layer, and leave exclusions in the remainder. Use the full Go-source and repository-history composition instructions there for each `<composed_message>`, with the relevant verified history anchor and any already-known implementation unit. If unpublished changes need moving to the selected base or parent, first verify that the rebase affects only the intended changes, preserves ignored and excluded files, and has no unresolved collisions; otherwise stop. Never rewrite published or unrelated commits without explicit authorization. After each layer verify its parent and scoped diff. For each planned tip, reuse only an exact matching bookmark or create an unused name at its verified full ID:

```bash
(cd "$workspace_root" && jj commit -m "$composed_message" -- <layer-files>)
(cd "$workspace_root" && jj bookmark create "$layer_bookmark" -r "$layer_tip_id")
```

After verifying local bookmark collision and export safety, expose the layer bookmarks with `(cd "$workspace_root" && jj git export)`. Check export warnings before proceeding. Adopt them in bottom-to-top order with `gh stack init --base "<base>" "<bottom-bookmark>" "<next-bookmark>" …` when creating a new stack. For an existing stack, use the manager's checkout of the exact intended parent to establish its current top and use `gh stack add` as documented by the manager. If `add` must create the name itself, create it at the parent before composing the layer, then advance only that verified bookmark to the resulting layer commit and recheck both the manager topology and JJ target. If the manager cannot add the intended layer without duplicating an existing branch, moving someone else's bookmark, or checking out over local work, return a residual. Preserve the original feature bookmark unless its unchanged tip is a planned layer tip. Before Submit, verify the manager's topology and that the top contains the complete intended diff excluding `exclude:<paths>`; leave excluded work on disk and out of every published layer.

## Commit message composition

Use this for every new layer description, anchored at the exact parent of that layer.

Read https://go.dev/wiki/CommitMessage in full and inspect several recent **full subjects and bodies**, anchored at the verified history relevant to these paths (the feature tip's existing committed history or the resolved base for new feature work):

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head_id" -n 10 -T 'description ++ "\n"')
```

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

The project's instructions and actual history control case, tense, separator, wrapping and issue syntax. If no history exists, use explicit project/user instructions and compatible Go guidance without inventing precedent. Go's package style and its `Fixes`/`For` conventions are source guidance, not a mandatory repository template. From the Go wiki:

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Explain what changed and why. Retain an already-known implementation unit ID when the commit belongs to that unit, using the repo's style; omit it when spanning units, uncertain, or no plan is already in hand. Preserve human contributor credit for imported work that will otherwise lose its authorship; copy exact identities from the source commits, human trailers, or patch, using the repo's credit convention. If an email is missing, credit by name, never guess. Preserve authorship and trailers of existing commits by leaving those commits intact.

## Submit (ready / non-draft)

Apply the **Project publishing gate** before submitting the stack.

Before submit, resolve the ordinary `pr_teaching_archive` / `archive:on|off` gate. If archival is on, stop with a residual before `gh stack submit`; do not create an explainer commit after submission or silently disable requested archival. The user can rerun with `archive:off` to use the safe post-submit description path until stack archival has a manager-aware route.

Re-verify each intended layer's exact bookmark, remote, commit and push authority and confirm no working or ignored content is at risk. Before submit, inspect the stack's open PRs (`gh stack view --json` / `gh pr view`) for any **existing draft** layers. If any draft already exists that the author did not explicitly ask to open this run, do **not** pass `--open` (GitHub documents `--open` as also marking existing PRs ready for review). In that case, submit with `gh stack submit --auto` only, then treat the remaining drafts as a hard residual before babysit when babysit is on. Never mark someone's work-in-progress drafts ready.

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
