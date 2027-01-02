# Opt-in stack construction and submit recipes

Load only in stack mode. Before Step 3, probe, resolve topology, and construct the local layers. Step 5 alone publishes the stack. A **residual** is an unresolved item reported to the user or calling pipeline instead of guessed.

## Probe

Read `references/gh-stack-cli.md` for repository-scoped GitHub stack operations. Verify that the exact base repository supports the Stacks API and distinguish no stack from an unavailable or denied API. Required stack intent (explicit request or a standing requirement) stops on an unavailable stack route. Soft intent reports the residual and falls back to the ordinary single-PR path. A standing preference alone does not justify artificial layers in one logical change; do not refuse an explicit stack request on that basis.

## Topology

Resolve a named parent by explicit PR URL or number where possible; a branch-only parent requires verifying the exact remote and any matching PR. Probe GitHub stack membership without checking out the parent. Preserve an existing stack's order and trunk. A named stack parent must be the top layer to append; do not substitute the current top for a different named parent.

- **Managed parent:** use the exact verified head of the current top of the identified stack. For a new upstack layer, prefer the current fetched tracking tip when it contains all intended work. If the latest parent work is legitimately local and unpublished, preserve its verified local tip and include that intended parent update in the publication plan.
- **Standalone PR:** record the head repository, branch, full head ID, and author. Fetch the exact head bookmark from its verified remote if needed. Keep the parent as an untouched trunk, or adopt it as the bottom PR only when the author is the current user and its existing base and head match the topology. If an existing local bookmark of that name points elsewhere, stop rather than repointing it. When a fork head lacks a matching remote and its exact ID is not in JJ, report the missing head; never substitute a same-named branch.
- **Branch without a PR:** fetch and verify its exact ref and use it only as the trunk. Unproven status or an ambiguous parent is a residual.

When no parent was named and the work is already part of a managed stack, use the verified current topology, including when shipping from the middle. Otherwise use the verified default as trunk. Every layer has its immediate predecessor as parent; an upstack layer never uses `branch-creation.md`'s default-base recipe.

## Retrospective construction

Inspect the full range against the resolved base, including existing commits and the working change. Plan the smallest useful set of linear, independently reviewable layers, foundation first. Use whole-file groups or existing commit boundaries. Proceed without asking for a clear authorized topology. If several plausible splits materially alter review boundaries, ask with a bottom-to-top proposal. If the split needs hunk-level partitioning or rewrites published history, require explicit confirmation. In `mode:pipeline`, return any such decision as a residual.

Record the original feature bookmark and full tip, plus the current working change. Preserve a recovery bookmark at the original committed tip before any rewrite. When starting from the default, use `branch-creation.md`'s base and unpushed-default decision. For an existing feature, fetch and verify the exact trunk or use a previously verified local parent from Topology. Feature commits are not unpushed default-branch commits. Leave unrelated and excluded paths in the original working change and check the outgoing range for any excluded changes already committed.

For committed work whose boundaries already match, create or reuse a bookmark at each verified layer tip. Reuse the original feature bookmark only if its tip is unchanged and is one of the planned tips. When new groups or a different base are required, build separate JJ changes before touching any original bookmark:

1. If the source and selected parent have diverged, replay a duplicate of the complete intended linear source range onto that parent with `jj duplicate -o "<verified-parent-id>" -r "<verified-source-range>"`. Keep the original changes and workspace intact. Stop on conflicts or unclear ancestry. Verify the duplicate before using its resulting tree as the source for whole-file groups. Do not copy file contents directly over fresher unrelated base changes.
2. Create each layer with `jj new --no-edit "<verified-layer-parent-id>"`, recording its ID. Apply only the planned files using `jj restore --from "<verified-source-tree-id>" --into "<layer-id>" -- <exact-file-filesets>`. Name exact files, including deletions and both endpoints of renames. A layer must not carry later groups. Preserve human authorship and credit from the source history. For new layers, read the full Go guide and apply the runtime message-composition instructions in `commit-and-push.md` at the actual layer parent lineage. Include the applicable known Implementation Unit ID using repository conventions, without hunting for a plan or assigning a unit to multi-unit work.
3. Finalize and bookmark the layer; identify it by its stable change ID when editing it and use the verified new commit ID when creating the bookmark. Run each command from the absolute workspace root:

   ```bash
   (cd "$workspace_root" && jj describe "<layer-id>" -m "<message composed from the standards above>")
   (cd "$workspace_root" && jj bookmark create "<unique-layer-bookmark>" -r "<verified-described-layer-id>")
   ```

4. Verify each bookmark points at its planned non-conflicted commit, each layer's parent and owned-file diff are correct, and the top contains the full intended change set minus exclusions. Compare the exact range with the verified (rebased, if applicable) source tree. Leave original working and ignored files in place and keep recovery until verified.

## Submit (ready / non-draft)

Step 5 owns submission. If `pr_teaching_archive` / `archive:on|off` resolves on, stop with a residual before any push or PR change, as archival needs a stack-aware route. The user can rerun with `archive:off`; never silently disable it.

Re-read the exact stack, remote branch tips, PR heads/bases and draft state. Apply the **Project publishing gate** to all outgoing commits. Verify push authority, fast-forward updates, and each planned bookmark target independently. Push the exact set of intended bookmarks with one `jj git push --remote "<verified-head-remote>"` call with a `--bookmark "exact:<name>"` per intended bookmark for that remote. Avoid mixed-remote updates unless the complete plan and partial-failure recovery are explicit. Verify all remote tips before creating or editing PRs.

Process bottom to top. Re-check PR presence by exact head repository and bookmark on the base repo before each create. Use explicit `--head` and `--base` targeting the next lower layer's branch (or the trunk for the bottom). For new PRs, compose against the verified immediate parent and head, create with the title and body file per `apply-and-handoff.md`, and record the explicit URL. When composing before creation, provide those resolved layer IDs instead of using the repository default. For any post-create correction, use its URL so PR mode resolves the layer instead of the original workspace state. Existing PRs keep their titles and descriptions unless the user explicitly asked to apply a rewrite; authorized babysitting may subsequently refresh verified facts. Do not change an existing base except as required by the already authorized and verified topology.

Create ready PRs unless the user/project asked for drafts, or an existing draft must remain draft and the submit should preserve the stack's draft workflow. Never mark an existing draft ready without explicit authorization. A remaining draft that prevents the authorized handoff is a hard residual; do not treat it as shipped.

Create or extend the GitHub stack with verified PR numbers per `gh-stack-cli.md`. Verify the returned ordered membership, expected parent and published heads. If a push, PR write, or stack write is only partially successful, re-read the actual branches, PRs and stack, report the exact residual, and resume only the missing verified operations rather than duplicating PRs or creating a second stack. Hand off the explicit bottom open non-draft URL and stack number to `ce-babysit-pr`, with `posture:stack-ready` by default or `posture:stack-land` only on explicit land intent. Never use `gh pr merge` on a stack member.

Use `apply-and-handoff.md` to carry a separate verified description-refresh record per PR and full pushed head. On partial publication or resume, reconcile records against the current remote stack, PR identities, and pushed OIDs before handing them off; keep facts with their own layer and report any required record that cannot be verified or applied.
