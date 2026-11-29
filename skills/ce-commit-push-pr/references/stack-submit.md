# Opt-in stack construction and submit recipes

Load this file only when the user or standing preference wants a stack. Before Step 3 run Probe, Topology, and Construction only; Step 5 alone runs Submit and applies descriptions. A **residual** is an unresolved item to report instead of guessing.

## Probe

From the target JJ workspace's absolute root, verify colocation with `jj git colocation status`. Every repository CLI call uses `GIT_DIR=$(jj git root)` per Context. The stack manager can change the checkout as well as refs: verify that its scoped backend and worktree refer to this exact intended workspace, not the primary checkout of a linked workspace or a detached/unrelated manager context. In particular, colocation alone does not prove this in a shared store. For mutating manager calls require the expected stack/bookmark context, a clean checkout when it switches trees, and no collision with ignored or unrelated paths. After each manager mutation let JJ synchronize the colocated state and verify both tools' refs/workspace; do not edit Git metadata or invoke Git directly to manufacture compatibility.

```bash
command -v gh
GIT_DIR=$(jj git root) gh stack view --json
```

If the CLI or repository does not support stacks, or the intended safe manager context cannot be verified, report a residual. Explicit stack intent or a standing preference that forces stacks hard-stops; soft intent falls back to one PR. A verified checkout merely not belonging to a stack is not an unsupported repository.

## Topology

When the user named a parent PR or bookmark, classify it and root the layers there. Prefer the PR number when one exists; a bare name resolves local stacks only. See `references/gh-stack-cli.md` for classification exits. Record the original bookmark, committed tip, and current working change **before** classification. Checkout moves the manager's working tree: classify only if safe under Probe, and keep the original snapshot and recovery references. Use the recorded original history for the layer plan, never the parent checkout. If construction needs the original clean tree after a successful parent checkout, safely return to the verified original revision with `jj new <original-tip-id>`, preserving the original bookmark; re-verify the manager context before the next stack mutation. If the manager cannot classify without putting dirty, excluded or ignored paths at risk, report that blocker.

- **Managed (exit 0):** keep the verified topology. To extend, run the scoped stack `add` from the verified named parent, never silently from the top instead. Exit 5 means that parent isn't the top; stop with a residual.
- **Standalone (exit 2):** resolve the parent PR's exact head ID, repo, bookmark and author with the scoped PR view. Fetch its exact bookmark from the verified head remote and check against `headRefOid`. Use `jj bookmark create <parent-bookmark> -r <verified-id>` only when absent; if a local same-name bookmark points elsewhere, stop rather than reset it. A verified named bookmark without a PR can serve as trunk only. Initialize with `--base <parent-bookmark>` to leave the parent untouched, or adopt the parent first only if the PR author is the current user.
- **Unproven:** report a residual, not a guess (including exit 6 or 9).

For an upstack layer use the authoritative parent tip after fetch: the confirmed remote bookmark when current, or the verified newer local parent when its work is not yet published. Never infer `origin`, detach the layer by using the default base, or interpolate unvalidated names. Pass names as literal arguments; reject names that fail `[A-Za-z0-9._/-]+` or could become options.

If the current bookmark belongs to a managed stack, preserve that topology. Otherwise use the construction below. For a standing preference alone, use a single PR when the work is one logical change or only artificial slices are possible; don't refuse an explicit stack request for that reason.

## Retrospective construction

Inspect the complete change set against the verified base: committed changes and the working diff, including new files. Exclude exactly the paths named by `exclude:<paths>` and never move, switch over, or publish them. Derive the smallest useful linear chain of independently reviewable layers, in prerequisite order. Use an existing commit boundary or whole-file groups (include both paths of renames). If multiple safe topologies materially differ, ask with a concise bottom-to-top proposal; in pipeline report it as a residual. A hunk-level partition or published rewrite requires specific approval; pipeline stops instead.

When starting on the default bookmark without a named parent, use `references/branch-creation.md` for the safe bottom parent. When starting from a feature bookmark, fetch and verify the exact base without treating feature commits as default-bookmark work. If Topology resolved a named parent, use that exact ID instead. Preserve recovery references for the original work before any rearrangement; preserve authorship and don't reuse a bookmark at a different tip without verifying ownership and intended movement.

For uncommitted whole-file groups based on the verified bottom parent, commit each layer in order using path-scoped `jj commit` (unmatched changes stay in the next `@`); put its layer bookmark at the recorded finalized ID. If existing unpublished commits need regrouping, preserve them first and move only the planned revisions or applicable whole-file changes with JJ; verify each layer and the final combined diff before proceeding. Where the existing commit boundaries already match, create or reuse bookmarks at the verified exact tips without changing their commits. The original feature bookmark may be reused when its unchanged tip is one of those tips.

For each new layer message, read and apply the full runtime message standards in `references/commit-and-push.md`, with that layer's verified history anchor; describe only that layer and include an already-known single plan Implementation Unit ID in the repository's style.

```bash
jj commit -m "<message composed from the standards above>" -- "file:<owned-layer-path>"
jj bookmark create "<layer-bookmark>" -r <verified-finalized-layer-id>
```

For a new stack, adopt prebuilt local bookmarks bottom-to-top after verifying they are visible to the scoped manager. If explicit export is needed, inspect all pending ref changes first and use `jj git export` only when it won't export unrelated ref changes. The trunk bookmark must resolve to the selected parent ID; don't move the default bookmark to manufacture that match.

```bash
GIT_DIR=$(jj git root) gh stack init --base "<trunk-bookmark>" "<bottom-bookmark>" "<next-bookmark>"
```

For an existing managed stack, verify the clean manager checkout is on the named top parent before invoking `GIT_DIR=$(jj git root) gh stack add "<layer-bookmark>"`. The manager creates the name; do not pre-create it. Point that bookmark forward to the verified JJ layer built on this exact parent, synchronize, and re-verify the manager before extending again. If checkout, add, or synchronization would move unrelated work or cannot establish the intended manager context, stop with a residual. Do not reset, stash, remove, or hide it to get through the gate.

After construction use `GIT_DIR=$(jj git root) gh stack view --json` and JJ ancestry to verify the intended parent and exact head of each layer and confirm the top diff covers the complete original owned change set. Preserve recovery state until verified. Do not submit yet.

## Submit (ready / non-draft)

Apply the **Project publishing gate** to the exact layer tips. Re-verify stack topology, push authority and target repo before submit. Resolve `pr_teaching_archive` / `archive:on|off` first: if on, stop with a residual before submit. The user can rerun with `archive:off`; do not silently disable requested archival or add a post-submit explainer commit.

Check the stack's open PRs using scoped stack and PR views. If any existing draft wasn't explicitly authorized to become ready, use `GIT_DIR=$(jj git root) gh stack submit --auto` alone. Otherwise:

```bash
GIT_DIR=$(jj git root) gh stack submit --auto --open
```

`--auto` alone creates drafts, and babysit skips them by default. Any remaining drafts are a hard residual before babysit when babysit is on; do not report a draft-only result as shipped.

After submit, map new PRs to their exact head branches and URLs. Compose each new PR in PR mode from its URL and apply via the scoped edit command in `references/apply-and-handoff.md`; never rely on the current bookmark to select the PR. Preserve existing PR titles and bodies by default. An explicit pipeline factual apply follows the narrow body-only path in that reference for the named PR; a broader rewrite requires separate authorization. Use the ordinary handoff eligibility and posture rules.

## Forbidden on managed members

Do not use ordinary PR merge. Landing uses the scoped stack merge only, run by `ce-babysit-pr` under `posture:stack-land` or by the user.
