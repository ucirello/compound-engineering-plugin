# Opt-in stack construction and submit recipes

Load this file only when commit-push-pr stack mode is active (the user asked for a PR stack, or a standing preference wants one). Use the `gh stack` CLI when it is present; never require a separate gh-stack skill package.

This reference has two phases. Before ordinary Step 3 (commit and push), run Probe, Topology, and, when needed, Retrospective construction only; do not run Submit. Step 5 (apply and report) is the only phase that runs Submit and applies titles and bodies to PRs created in this run.

A **residual** below means an unresolved item you report back to the user or the calling pipeline instead of guessing.

## Probe

```bash
command -v gh
gh stack view --json
```

If `gh` or `gh stack` is missing, or the stack command reports that stacks are unavailable for this repo (rather than merely reporting that the current branch is not part of a stack), stop with a clear residual. Stack intent is **required** when the user explicitly demanded a multi-PR stack or a standing preference forces stacks → hard-stop. Otherwise intent is **soft** → report the residual and fall back to the ordinary single-PR create.

## Topology

**When the user named a parent PR or branch to stack on, classify it and root the layers there.** Classify by **PR number** wherever one exists — that is what pulls a stack down from GitHub; a bare branch name resolves local stacks only. `references/gh-stack-cli.md` lists the exit codes and what each command does.

Run all scoped probes from the verified workspace per Context. `gh stack checkout` changes the colocated checkout, so never classify in the work source. Record its bookmark, exact tip and full diff first. Use a verified isolated, clean colocated workspace for checkout or mutating stack commands. Reuse verified isolation or use `jj workspace add --colocate --name <name> --revision <verified-base-id> <absolute-destination>`; choose the local date once and a `YYYYMMDD-meaningful-kebab-slug` name matching the destination basename, check registration and path collisions with numeric suffixes, and retain the name on retries. Verify `jj git colocation status` and resolve `jj git root` again from the new absolute root. Stop if the CLI cannot work with that checkout safely or permissions are denied.

Check the scope of checkout-changing commands independently of colocation. The `GIT_DIR` returned by `jj git root` can name the shared backing repository rather than the isolated checkout. Before any such `gh stack` command, verify that its scoped invocation will affect only the intended checkout and the agreed stack refs. If it would target the primary checkout or isolation cannot be established, stop with a stack compatibility residual; do not try an unscoped command.

- **In a stack** (exit 0 — parent now checked out) — plan the layers from your restored work branch, then check the parent out again and run `gh stack add` from there, so the layer sits above the parent the user named. Exit **5** means that parent is not the top: residual. Never clear it with `gh stack top`, which succeeds only by parenting the new layer onto a different layer.
- **Standalone** (exit 2 — nothing checked out) — resolve `<parent-branch>` first: run `gh pr view "<n>" --json headRefName,headRefOid,author`, then make sure a local branch sits **at `headRefOid`**. Create it when absent. When that name already exists, verify it is at that commit and stop with a residual otherwise: the name may belong to an unrelated or stale branch, and resetting it can drop unpushed commits. From a branch with no PR, fetch and verify that ref directly; there is no PR author to check there, so the branch can only serve as a trunk. Then run `gh stack init --base "<parent-branch>" …` to keep the parent as an untouched trunk, or list the parent's branch first to adopt it as the bottom layer — the latter only when `author` is the current user.
- **Unproven** — a residual, not a guess: a wrong "standalone" is what creates the second stack, as are exit 6 and exit 9.

Use the `init` form chosen here in place of the generic one shown in construction, whose `--base` would leave an adopted parent unmanaged. In construction, `<base>` is the parent's bookmark at its verified tip. Do not use `references/branch-creation.md` when a parent was named. Pass names as literal arguments, reject option-shaped or unsupported names, and use explicit repository identity for any remote PR.

When `gh stack view --json` confirms the current branch belongs to a managed stack, preserve that topology. If no topology exists, use retrospective construction below. When the user did not ask for a stack in this request — a standing preference alone is not asking — and the complete work is one logical change or only artificial slices are possible, refuse the stack and use the single-PR path. An explicit request is not refusable on those grounds. (Probe's soft/required split governs what to do when the CLI is missing, not whether a stack may be refused.)

Any explicit new upstack branch must start at the verified authoritative parent tip: fetch with `jj git fetch --remote <parent-remote> --branch <parent-bookmark>` when published, or use the verified local parent bookmark for work that exists only locally. Create the layer bookmark with `jj bookmark create <layer> -r <parent-tip-id>` only after ruling out collisions, and advance it to the completed layer tip. Check existing identities and ignored files before any checkout movement.

## Retrospective construction

Before ordinary Step 3, inspect the complete JJ change set against the resolved base: existing commits plus the snapshotted `@` diff. Derive the smallest useful set of linear, independently reviewable layers, foundation first. Each layer must be coherent against its parent. Use whole-file groups or existing commit boundaries.

When one safe topology is clear, proceed without asking: explicit stack intent authorizes the necessary local branches and commits. When multiple reasonable topologies would materially change review boundaries, ask the user with a concise bottom-to-top proposal. In `mode:pipeline`, stop with that proposal as a residual instead of guessing. If the split requires hunk-level partitioning or rewriting published history, ask the user before proceeding in interactive mode. In `mode:pipeline`, do not split or rewrite; stop with a residual that describes the required partition or rewrite and the explicit confirmation needed to proceed. Never rewrite published history without explicit confirmation.

Choose the bottom-layer path from the branch checked out when retrospective construction began. If construction starts on the resolved default branch and no parent was named, follow `references/branch-creation.md` to fetch and resolve its safe base, including the unpushed-local-commit decision. If construction starts on an existing feature branch, do not follow `references/branch-creation.md`: fetch the resolved base `<base>` from Topology — the repo default branch unless a parent was named — from its base remote, verify the fetched remote-tracking tip, and use that exact tip as the bottom parent. When Topology already resolved the parent to a verified local branch, use that instead: a fork head materialized from `refs/pull/<n>/head` has no remote-tracking branch to fetch or verify. Record the original branch and tip, preserve the original tip with a recovery ref or branch before any operation that could move it, and do not treat the feature commits between the bottom parent and original tip as unpushed commits on the local default or carry the whole feature tip into the bottom layer. Every upstack layer starts from its immediate parent through `gh stack add`.

For whole-file groups, preserve the source working-copy change in its workspace. Use the exact-fileset split and full-message instructions from `references/commit-and-push.md` for successive layers. When moving selected files onto a separate layer parent is necessary, use a verified isolated workspace and build on a copy of the intended changes; verify the diff after each partition or move. Excluded files belong to no layer; stop before a switch or reconstruction that risks them. Read `references/message-composition.md` for each layer, anchoring history to the verified parent. Append a known plan unit ID only where relevant and consistent with local conventions.

Create or reuse one JJ bookmark at each planned commit tip, then verify they are visible to the stack CLI. For new stacks adopt those bookmarks bottom-to-top with `gh stack init --base "<base>" "<bottom-branch>" "<next-branch>" ...` in the verified stack workspace. For an existing managed parent use its documented add path; stop if the stack CLI cannot add the intended layer without moving another bookmark or changing the planned parent. Reuse the source bookmark only if its unchanged tip is a planned tip. Keep a recovery bookmark before any permitted unpublished rewrite. After an operation that changes colocated refs, refresh JJ state with `jj status` and verify every bookmark and exact OID. Verify the stack's parent edges and that the top includes the entire intended diff before submit.

## Submit (ready / non-draft)

Apply the **Project publishing gate** before submitting the stack.

Before submit, resolve the ordinary `pr_teaching_archive` / `archive:on|off` gate. If archival is on, stop with a residual before `gh stack submit`; do not create an explainer commit after submission or silently disable requested archival. The user can rerun with `archive:off` to use the safe post-submit description path until stack archival has a manager-aware route.

Before submit, re-verify the exact local tips, remote tips and open PR identities. Inspect all open layers (`gh stack view --json` / `gh pr view`) for drafts. If draft-only delivery was requested or any existing draft was not explicitly authorized to become ready, use `gh stack submit --auto` without `--open`. Preserve existing draft status and report a draft-only outcome without monitoring.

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
