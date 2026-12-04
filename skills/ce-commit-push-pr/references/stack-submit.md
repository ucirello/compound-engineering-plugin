# Opt-in stack construction and submit recipes

Load only in stack mode. Use JJ for revision selection, file grouping, commits, bookmarks and workspace lifecycle, and the `gh stack` CLI for GitHub stack management. No separate skill package is needed. Before Step 3, run Probe, Topology and Retrospective construction when needed; only Step 5 submits or edits PRs. A **residual** is a concrete unresolved item returned to the user or pipeline.

## Probe and manager workspace

Check `gh stack --help` and `gh stack view --json` (repository-scoped per Context). Missing CLI or repository support is a hard residual if the user explicitly requested a stack or a standing preference forces it. For soft intent, report it and fall back to the ordinary single-PR flow. An empty or detached working-copy tip alone does not establish that there is no stack; resolve the feature bookmark and parent PR first.

The stack manager can change its checkout. Use a clean, run-owned colocated JJ workspace for commands that do so, separate from the original draft and its ignored/untracked files. Use `ce-worktree`'s detect-isolation-first, harness ownership and session-adoption rules. Reuse verified isolation when safe without renaming or recreating it. For a new workspace, use one name and directory basename `YYYYMMDD-<meaningful-kebab-case-slug>` under the source workspace's local `.tmp/` workspace layout. Capture the local date once, normalize caller-provided names without double-prefixing, and preserve the selected name across retries/resumes. Check registered names and absolute destinations, suffixing `-2`, `-3`, etc. for collisions. Keep existing PR/source bookmarks unchanged. When using native creation, use:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$verified_base" "$absolute_destination")
(cd "$absolute_destination" && jj git colocation status)
```

When harness-owned isolation applies, use its supported colocated JJ lifecycle and verify the resulting workspace and, for new creation, the requested name. If unsupported or denied, stop with a residual; do not bypass the harness. Run commands with the correct absolute workspace as the working directory. Resolve `GIT_DIR` with `jj git root` there for the `gh` calls. Before any stack command that may change checkout state, verify that the scoped Git directory belongs to the intended workspace (compare it to that workspace's `.git` directory or the administrative path in its `.git` pointer). In a linked workspace `jj git root` can point to the shared backend rather than the workspace's checkout state. In that case, use a verified clean, run-owned primary colocated workspace with the appropriate stack catalog if one is available; otherwise report the manager compatibility blocker. Never let the manager operate on an unrelated checkout or override its directory to bypass that check. Do not use the manager's commit/staging shortcuts.

## Topology

When the user named a parent PR or branch, classify it and root the layers there. Classify by **PR number** (or exact URL) if there is one; a bare branch name does not reliably locate a remote stack. Record the source bookmark, original committed tip and working-copy snapshot ID beforehand. The manager checkout must stay in its clean workspace. Use `gh-stack-cli.md` for command contracts and exit codes.

- **In a stack (0)** — preserve the verified topology. Start new upstack layers from the authoritative parent tip: an exact fetched `<parent>@<parent-remote>` if current for the confirmed layer, or the verified local bookmark if its latest work is intentionally still local. Add layers above the named parent; manager exit 5 means it is not the top and is a residual. Never run `gh stack top` to silently change the parent.
- **Standalone (2)** — resolve the named parent with `gh pr view <ref>` and verify head repository, head branch and `headRefOid`. Fetch its exact branch from the mapped head remote if needed, and confirm the full ID. If the manager materializes a previously unavailable PR head, use `jj git import` and verify the imported object equals `headRefOid`. If a local bookmark with that name exists at another ID, report the collision instead of moving it. A named branch without a PR can serve as a trunk once its exact ref is verified. Keep a standalone parent as the untouched trunk by default. Adopt it as the bottom layer only when the current user authored its PR and adoption is intended.
- **Unproven** — report a residual on ambiguous classification, unavailable stack support, an unverified head, or a branch name that cannot be passed safely. Use argv calls with opaque values; before giving a PR-provided name to the manager, require `[A-Za-z0-9._/-]+` and reject leading `-`.

If no parent was specified, preserve confirmed existing stack membership; otherwise plan retrospective construction. Honor an explicit stack request even for one layer. Without an explicit request, do not force a one-change or artificial stack just because of a preference.

## Retrospective construction

Inspect the complete change set, including the exact existing commit range and the working-copy snapshot. Check for unsnapshotted work; do not assume a snapshot captures ignored files. Derive the smallest useful linear set of independently reviewable layers in dependency order. Prefer existing commit boundaries, otherwise use whole-file groups. When one safe topology is clear, explicit stack intent authorizes the local layers. If alternatives materially change review boundaries, ask with a bottom-to-top proposal; in pipeline mode, return the proposal as a residual. Hunk-level splits or rewrites of published history require explicit interactive approval; pipeline mode stops with the residual.

For a named parent use the verified parent from Topology. From the default use `branch-creation.md` for its fresh-base and carry-forward decision. From an existing feature without a named parent fetch and verify the exact default base on the base remote; the existing feature commits are not unpushed commits on the local default. Preserve the original source tip and working-copy revision at recoverable IDs before construction, and use a recovery bookmark for the original tip if moving a source bookmark is authorized and necessary.

Construct layers in the isolated JJ workspace. Reuse correct existing commit boundaries. If the unpublished draft needs repartitioning or rebasing, use a disposable copy of the verified linear range (`jj duplicate -r '<selected-original-range>' --onto <verified-base-id>`), then verify its result and resolve conflicts before proceeding. Exclude requested paths from all layers and leave them intact in the original workspace; stop if existing ancestry or the required split would bring them in. Build each layer on the preceding exact tip. When using whole-file groups, restore only each group's files from the verified, rebased candidate tree into the draft on its layer's parent. Verify the actual group diff including removals. Commit using exact paths and create one verified bookmark per layer:

```bash
(cd "$stack_workspace" && jj commit -m "<message composed from the standards above>" -- <owned-layer-paths>)
(cd "$stack_workspace" && jj bookmark create <layer-bookmark> -r <exact-layer-tip>)
```

For every new layer, follow **Compose each description at runtime** in `commit-and-push.md`: read the full Go guide and inline source excerpts and compare several recent JJ subjects and bodies anchored on the verified history for that layer, normally its immediate parent. Describe the layer's own contribution and include the Implementation Unit ID only when a single applicable unit is already known, using local syntax. Carry human authorship forward. No layer may contain higher-layer work. Compare the top tree to the complete intended candidate tree (minus exclusions), not merely to the last layer's diff. Keep saved state until verification succeeds.

Export verified bookmarks with `jj git export` from the manager workspace when necessary; do not substitute backend branch commands. Initialize a new stack using `gh stack init --base <verified-trunk> <bottom-bookmark> <next-bookmark> ...` to adopt already verified bookmarks in order. For an existing stack, use its verified parent checkout and `gh stack add <next-branch>` in manager order. If the manager must create a new layer name, do so in the clean manager workspace, import it with `jj git import`, and move that verified name forward from its exact parent to the JJ-built layer using `jj bookmark move` only as a verified fast-forward. Re-enter the exact manager layer with `gh stack checkout` before another command that depends on its checkout. Use `gh stack view --json` to verify the topology and all layer IDs before submission. If checkout ownership, conflicting refs or manager behavior prevent preserving the planned topology, retain the source and return a residual.

## Submit (Step 5 only)

Re-verify the stack sequence, all exact local tips and remote identities, and open PRs, including draft state. Apply the **Project publishing gate** to the exact layer commits to be sent. Do not publish non-fast-forward changes without the explicit authorization and verified remote state required above.

If `pr_teaching_archive` / `archive:on|off` resolves on, stop with a residual before submission; the user can rerun with `archive:off`. Do not create an explainer commit after stack submit.

Use scoped `gh stack submit --auto --open` only when no existing draft would be marked ready without authorization. Otherwise use scoped `gh stack submit --auto` and treat remaining drafts as a residual before babysit when it is on. Drafts are not successful ready-for-review publication. Verify each result against its exact pushed head, the immediate parent and the expected PR URL. If submission partially succeeds, reconcile receipts with remote state before retrying.

For each new PR, run normal PR-description composition with its explicit URL so its immediate parent and exact range are used, then apply with scoped `gh pr edit "<pr-url>"`. Existing PRs retain their descriptions unless an edit was explicitly requested or independently approved; pipeline mode defaults to no optional rewrite. Report the bottom open non-draft PR and handoff posture to Step 5. Landing uses `gh stack merge` only, run by `ce-babysit-pr` under authorized `posture:stack-land` or by the user.

## Retiring the manager workspace

Only retire it when authorized and disposable, after all workers are stopped and any active harness session has moved to a surviving workspace. Verify the exact registered name, absolute path, ownership, integration when required, and preservation of all recovery refs and receipts read back outside the target. Inspect tracked edits, conflicts, and ignored/untracked content; a removal snapshot does not protect ignored or remaining untracked files. Preserve any unrelated or ambiguously owned workspace or needed evidence. From the surviving absolute root use `jj workspace remove <verified-name>` and verify both deregistration and directory disappearance. On a failure or partial removal, retain the remaining state and report the blocker. Keep bookmark deletion separate; `jj workspace forget` is for unregistering while preserving files.
