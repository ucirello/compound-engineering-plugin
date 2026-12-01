# Opt-in stack construction and submit recipes

Load only for stack intent. Before ordinary Step 3 run Probe, Topology and, when needed, Retrospective construction. Step 5 alone publishes or updates stack PRs. A **residual** is an unresolved item to return to the user or caller rather than guess.

Run JJ in the absolute target workspace root. All repository-scoped `gh` calls use `GIT_DIR=$(jj git root)` resolved there. See `gh-stack-cli.md` for GitHub stack operations and [JJ bookmarks](https://docs.jj-vcs.dev/latest/bookmarks/) for local layers.

## Probe

Check `command -v gh` and probe stack availability as in `gh-stack-cli.md`. An explicit stack request or a standing preference that forces stacks means required intent: a missing dependency, unavailable feature, or uncertain access is a hard stop. For soft intent, report the residual and use the ordinary single-PR flow.

## Topology

Resolve any named parent first. For a PR parent, use its number in the verified base repository, read its exact head repository, branch, commit ID and author, and query stack membership using `gh-stack-cli.md`. For a branch-only parent, verify the named local bookmark and authoritative remote where applicable, and make the open-PR check from `context.md` before deciding it is branch-only. Unknown or ambiguous parent state is a residual.

- **Managed parent:** preserve the existing stack and append above the named parent only if it is the verified top. Otherwise return the topology blocker. Preserve existing topology also when the current feature PR or verified bookmark is already part of a managed stack; shipping from the middle is normal.
- **Standalone parent PR:** use its exact `headRefOid`. Fetch its exact branch using `jj git fetch` from the matching head repository when needed, then verify the ID. If a same-named local bookmark already exists and points elsewhere, stop rather than moving it. Treat the parent as unchanged trunk, or adopt it as the bottom PR only if the caller is its author and already authorizes adoption; preserve the parent's title and body.
- **Branch-only parent:** treat it as trunk. For an explicit upstack branch, fetch and use the remote bookmark when it is the authoritative parent; use the exact local parent tip when its latest work is known to be unpublished. Require proof of which is current and never hard-code `origin`.

The named parent is the bottom base; do not follow the default-base flow for upstack work. Inspect all repo/owner/bookmark values and pass them as arguments, not shell source. Before a working-copy move, check file collisions, including ignored, untracked and excluded paths, using the guard in `branch-creation.md`. If they could be overwritten, stop and ask, or report a residual in pipeline. Do not stash or remove the paths.

When a standing preference alone triggered stack mode and the complete work is one logical change or only artificial slices are possible, use the single-PR path. An explicit request is not refused on those grounds; report any genuine unresolved partition.

## Retrospective construction

Inspect the complete change set, including checked-in commits and working-copy changes, against the verified bottom base. Prefer the smallest set of linear, independently reviewable layers in dependency order, foundation first. Use whole-file groups or existing commit boundaries. Proceed when one safe topology is clear. If several materially different topologies are reasonable, ask with a concise proposal; in `mode:pipeline` return that proposal as a residual. If hunk partitioning or a rewrite of published history is needed, ask before proceeding; pipeline returns the residual. Never rewrite published history without explicit authorization.

For default-bookmark work with no named parent, use `branch-creation.md` for the fresh-base and carry-forward decision. For existing feature work with no named parent, fetch and verify the base bookmark's exact tip and use that as the bottom parent, without assuming feature commits are unpushed default-branch commits. Record the original parent, tip, working change and a recovery reference before changing any history. Keep contributors' commits and authors intact.

If existing commit boundaries already fit the plan, create or safely reuse one bookmark per layer at the exact planned tip. Reuse the original feature bookmark for a layered tip only when its existing association and the plan agree. When unpublished commits require rearrangement, preserve the original tip with a recovery reference and use JJ's `duplicate`, `rebase`, or `split` as needed, keeping dependency order and author credit. Never move a bookmark backwards or sideways to repurpose a conflicting name.

For working-copy whole-file groups, use the usual path-scoped commit procedure in `commit-and-push.md` against the planned parent; `@` retains remaining files while each layer's committed tip becomes the parent of the next. Before every split or commit, verify each path belongs to the layer. Never save, move, stage or commit `exclude:<paths>` content; leave it in the working copy. If any working-copy move would overwrite such a path, stop with a residual. Compose each layer's full message by the quoted Go and runtime history instructions in `commit-and-push.md` at that layer's actual history anchor, including a known single plan unit only under that reference's rule.

```bash
jj commit -m "$layer_message" -- <owned-layer-files>
jj bookmark create -r <verified-layer-tip> -- <unused-layer-name>
```

At each step, verify the bookmark's exact head and parent relationship, keeping recovery state until the final tip contains the complete original intended change set. Inspect the full base-to-top range; confirm no unrelated or excluded changes were absorbed, each immediate parent is present, and working-copy files are intact.

## Submit

Apply the **Project publishing gate** against the exact intended layer tips. Resolve `pr_teaching_archive` / `archive:on|off` first. If archival is on, stop with a residual before publishing; the user may rerun with `archive:off` until archival can preserve stack relationships.

Read all existing stack PRs before writing. Preserve existing drafts unless the author explicitly authorized marking them ready in this run. If any such draft exists, create the new layers as drafts too, as in the existing draft-safe submit flow; report the remaining drafts as a hard residual before babysit when babysit is on. Otherwise open new layers ready unless the user or project requires drafts. Mark an existing draft ready only by exact PR URL and explicit authorization.

Re-verify base, head repo, remote, bookmark tips and PR presence by owner and branch, including all reused layers. Verify each outgoing update is an authorized fast-forward or new bookmark, and that the planned series is valid on GitHub (each upstack PR targets the prior layer's branch in its base repository). Push only the planned bookmarks together using `jj git push --remote "exact:$head_remote"` and a separate `--bookmark "exact:<layer-name>"` for each. JJ can report partial branch updates: verify every remote tip before the first PR write, and stop with a residual if any differs. Do not retry by pushing single bookmarks or forcing divergent heads. If the project explicitly requires an all-or-nothing branch update, stop before pushing and report that this JJ command does not guarantee it.

Create missing PRs bottom to top, targeting the verified immediate parent with explicit `--base` and `--head` as in `apply-and-handoff.md`. Re-run the open-PR check before each create. Use Step 4 against each exact layer range for titles and bodies; pass an existing PR's URL when refreshing it. Confirm the resulting PR's exact head, base, draft state and URL. Existing titles and bodies are kept unless a rewrite was explicitly requested; pipeline skips optional rewrites. Do not change an existing PR base unless the confirmed topology authorizes that exact change.

Register or extend membership as in `gh-stack-cli.md`. On partial failure re-read PRs and stack membership before any retry. Report already completed pushes/PRs and any missing operations; neither a partial stack nor a draft-only outcome qualifies as a ready stack handoff. After successful verification, hand off the bottom open non-draft PR, including the verified stack number and scope.

Only Step 5 performs these external actions. For landing, use `ce-babysit-pr` under `posture:stack-land` with explicit land intent; never use `gh pr merge` on a managed member.
