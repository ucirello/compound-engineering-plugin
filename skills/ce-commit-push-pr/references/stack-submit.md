# Opt-in stack construction and submit recipes

Load this file only when stack intent or preference applies. Before ordinary Step 3, probe availability and resolve topology, then construct layers locally. Only Step 5 submits. Run from the workspace root with JJ and scoped `gh` as in `references/context.md`.

## Probe and topology

Use the read-only availability and membership probes in `references/gh-stack-cli.md`. If `gh` or the stack endpoint is unavailable, report the concrete residual: required intent (an explicit stack request or a standing preference requiring stacks) stops; soft intent may fall back to the ordinary single-PR path before publication. A standing preference alone does not justify artificial slices of one logical change.

If a parent PR or branch was named, verify that exact parent first and use it in place of the default. Prefer its verified PR URL and resolve head repository, bookmark, and OID; fetch that exact branch from the matching remote and compare to the captured OID. For a branch with no PR, fetch the exact verified bookmark directly. A branch without a PR may serve as an untouched trunk only. An unverified parent is a residual. Do not move a same-named local bookmark pointing elsewhere to make it match a PR.

- **Existing stack:** Read its ordered PR membership and each PR's current base/head refs, draft state, and OID. Preserve topology when shipping from the middle. Add new layers only above the verified top; if the named parent is another layer, stop with the explicit reparenting decision rather than redirecting. If the whole stack has landed, require a verified new trunk before opening another stack.
- **Standalone parent PR:** Use its head as an untouched trunk, or adopt that PR as the bottom layer only when the author is the current user and the topology explicitly calls for it. If the parent has only local commits, the verified local tip can be the authoritative parent for local construction; publish an upstack PR only after its base branch exists at that tip in the PR's base repository.
- **No named parent:** On the default bookmark, follow `references/branch-creation.md` to resolve a safe base including the decision about unpushed local commits. On an existing feature bookmark, fetch and use the verified remote-tracking base; do not assume the feature commits belong to the local default. Inspect existing matching PRs and their membership before creating a new stack.

Pass branch names as data, never as shell source. Stop if a branch name cannot be represented safely or unambiguously in the selected command or exact JJ fileset/revset.

## Retrospective construction

Inspect the complete intended change set (committed changes plus pending files) against the verified base. Choose the smallest useful linear chain of independently reviewable layers, using whole-file groups or existing commit boundaries. Keep `exclude:<paths>` and other unrelated work out of every layer and its published ancestry. If meaningful topologies differ, ask with a bottom-to-top proposal (pipeline: return the proposal as a residual). Hunk-level partitioning or rewriting published history requires explicit confirmation (pipeline: stop and return a residual). Never rewrite published history merely to make a cleaner stack.

Record the original tip and working change. Retain a recovery bookmark at the original tip before any authorized rearrangement. If existing commits already match the plan, use their exact tips and preserve authorship and descriptions. For authorized retrospective construction from whole-file groups, resolve the exact source range; if its base differs from the selected bottom parent, use `jj duplicate --onto <verified-bottom-parent> '<exact-source-range>'` to replay the owned linear range on a separate line without moving the original. Verify every duplicate, the result and the lack of conflicts; never duplicate unrelated ancestry into the submitted stack. Use the resulting tree (or the verified original source tree when the bases agree) for the planned files, including deletions, symlinks and executable modes. If some changes cannot safely be separated by whole paths, stop for the partition decision.

Create each layer directly on its immediate verified parent; the original workspace's files need not change. Use `jj new --no-edit <verified-parent-id>`, capture its new change ID, then use `jj restore --from <verified-source-tree-id> --into <new-layer-id> -- <layer-filesets>` only for the named whole files. Inspect the layer diff, reusing suitable original commits where possible so human authorship survives. Read and apply **Change descriptions** in `references/commit-and-push.md` for every new layer, anchored to its actual parent or the verified relevant source history; record its known implementation unit in the observed syntax. Describe and bookmark the verified layer:

```bash
(cd "$workspace_root" && jj describe -r "$layer_id" -m "<message composed from the standards above>")
(cd "$workspace_root" && jj bookmark create "$layer_bookmark" -r "$layer_id")
```

Reuse an existing bookmark only when its identity and tip are verified; move one only with the Step 3 safeguards and the necessary rewrite authorization. Verify the ordered parent chain, per-layer diffs, and that the combined top diff contains exactly the intended change set without excluded paths. The original working change and recovery bookmark stay available; construction never submits.

## Submit (Step 5 only)

Apply the **Project publishing gate** for all exact tips. Resolve `pr_teaching_archive` / `archive:on|off` before any push. If on, return a residual before submission: never silently disable archival or add an explainer commit after submission without a stack-aware route. An invocation with `archive:off` can use the safe post-submit description path.

Recheck remote and bookmark identity, push authority, PR membership, expected bases, and drafts. Do not mark another author's drafts ready without explicit authorization. Push the intended layer bookmarks together with one `jj git push --remote <verified-head-remote> --bookmark <bottom> --bookmark <next> ...`; if an update fails or its outcome is uncertain, inspect exact remote tips before retrying. Verify every published head before opening PRs.

Create only missing PRs, bottom-to-top, with explicit head and immediate base via the duplicate-safe flow in `references/apply-and-handoff.md`. Never send a fork bookmark to the base repo as though it exists there. Preserve existing titles, bodies, and drafts unless the invocation authorizes an edit. New PRs are ready by default unless the user or project requests drafts. Treat pre-existing PRs with unexpected bases or membership as residuals; do not silently retarget them. Read back the exact PR URLs, heads, bases, and draft state, then create or append to the GitHub stack via `references/gh-stack-cli.md`. After partial results, list exactly what was published, created, and linked and reconcile those results before retrying. Do not report a completed stack until the ordered membership is verified.

For each newly created PR, compose its title and body in PR mode with the exact URL and apply it via scoped `gh pr edit` so the comparison uses that layer's immediate base and exact head. If existing-PR edits were explicitly requested, apply them only to those PRs. Report remaining drafts as a hard residual when monitoring is on; do not call a draft-only outcome shipped. Hand off the verified bottom open non-draft PR with the stack posture and stack identity; keep any remaining draft and scope information for the callee. `ce-babysit-pr` owns authorized stack landing. Do not merge a member individually.
