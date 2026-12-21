# Opt-in stack construction and submit recipes

Load this file only when the user or a standing preference requested a PR stack. Before ordinary Step 3, run Probe, Topology, and any Retrospective construction. Step 5 alone owns publication and PR creation. A **residual** is an unresolved item reported to the user or pipeline instead of guessing.

## Probe and topology

Check stack availability in the verified base repo via [the GitHub stack API](gh-stack-cli.md). If unavailable, stop with a residual when stack intent is required (explicit multi-PR request or a standing requirement); when the preference is soft, report the residual and fall back to the ordinary single-PR path.

When a parent is named, resolve it by exact PR URL/number where available; a bare bookmark does not prove remote stack membership. Check its head repository, bookmark, exact commit, state, and author. Fetch the exact bookmark from the matching remote using JJ and verify its commit against the PR. If the head cannot be fetched or its identity cannot be verified, report a residual; never substitute a similarly named bookmark. Stop on an existing local bookmark at a different commit when adopting it could overwrite unpublished work.

- **Managed parent** — extend the verified stack only when the named parent is its current top. Report a residual otherwise; never silently choose another parent.
- **Standalone parent** — use its verified head as the base of the bottom new PR, or adopt its PR as the bottom member only if authored by the authenticated user and its own base and head are verified. A branch with no PR can serve as a trunk once its identity is verified.
- **Unknown or ambiguous** — stop with a residual. An error is not evidence of standalone status.

Preserve existing stack membership and immediate bases when submitting from the middle. Preserve unpublished topology too: if the caller supplied a plan or the backing repository already has a `gh-stack` catalog, read its chosen stack as data and verify the intended member bookmarks and commits with JJ. Resolve the catalog from the backing directory reported by `jj git root` and any `commondir` pointer, never by running another checkout. Stop on conflicting local and remote topology or ambiguous local membership; do not edit the catalog. A new upstack bookmark uses its authoritative parent's exact fetched tip or its verified unpublished local tip if that is the designated parent in this run. Never assume `origin` or default-branch ancestry when a parent was named. If intent is only a preference and the change is one logical unit or permits only artificial slices, stay single-PR. An explicit stack request cannot be refused on those grounds; propose a viable split or report why it cannot be made safely.

## Retrospective construction

Inspect the complete outgoing range and owned uncommitted paths against the resolved base. Use the smallest useful linear sequence of independently reviewable layers, foundation first; each layer must work against its own parent. Prefer existing commit boundaries or whole-file groups. Proceed if topology is clear. Ask when several plausible splits materially change review boundaries, or when a hunk split or published-history rewrite is necessary; pipeline mode reports that residual instead. Never rewrite published history without explicit confirmation.

Record the original tip and preserve a recovery bookmark before restructuring. If starting on the default bookmark and no parent was named, use [branch creation](branch-creation.md) for the stale-base and unpushed-commit decisions. For an existing feature, fetch and verify the requested base or use the verified parent already resolved above; do not treat feature commits as unpushed default-branch commits. Reuse existing layer tips and bookmark names only when their contents and ownership match the plan.

Build from the bottom parent up. `jj commit` with exact `file:<path>` filesets leaves the remaining work in the child `@`, so groups already on the correct parent do not require a checkout or stash between layers. If isolation is needed to replay owned groups on a different parent, follow the [workspace rules](context.md#when-isolation-is-needed) at the verified base; leave original tracked/ignored and `exclude:<paths>` work in place. Never move, stash or overwrite exclusions. Stop with a residual if a group shares a path with unrelated work or a replay would conflict. Reuse existing commits and human authorship where possible.

Compose each new layer description using [Compose each message](commit-and-push.md#compose-each-message), including the full Go guide, source excerpts and recent subjects/bodies from the verified task history. Include an applicable plan Implementation Unit ID only when already in hand and unambiguous. Commit only the layer's owned paths:

```bash
jj commit -m "<layer message composed from the standards above>" -- "file:<layer-path>"
jj bookmark create <layer-bookmark> -r <verified-layer-tip>
```

Run from the target's absolute workspace root. Before submit, verify each exact parent/commit/bookmark relationship, that each range is coherent and conflict-free, and that the final layer tree covers the entire intended change set without unrelated changes. Keep recovery references until construction and submission are verified.

## Submit (Step 5)

1. Apply the **Project publishing gate** to the exact state being sent. If `pr_teaching_archive` / `archive:on|off` resolves to on, stop before publishing; it has no stack-aware archival path. The user can rerun with `archive:off`.
2. Verify every outgoing bookmark, remote and head repository, exact expected old/new IDs, and push authority. Inspect current stack and open PRs for conflicting bases, ambiguous heads, and draft layers. Stop if ownership, remote authority or membership is unclear. Never silently retarget an existing PR or alter someone else's draft. If existing drafts should remain drafts, preserve them and create any new layers as drafts; if all layers are authorized ready, create ready PRs. Report remaining drafts as a hard residual before babysitting when babysit is on.
3. Push only the verified layer bookmarks via `jj git push --remote 'exact:<remote>'` with one `--bookmark 'exact:<bookmark>'` per layer. A single JJ push does not guarantee an atomic batch; if the project requires an atomic remote update, report the blocker before pushing. Check the resulting remote heads before creating PRs. On partial/uncertain success, probe the exact heads and report what landed; do not retry blindly or delete a published bookmark to roll back.
4. From bottom to top, find each exact PR or create it against its immediate base using the ordinary duplicate and exact-head checks in [Apply and handoff](apply-and-handoff.md). Use the explicit base and head for each layer and a workspace-local `--body-file`. Existing PRs retain title/body unless a rewrite is explicitly authorized. For newly created PRs, compose or validate the description using its explicit URL so PR mode uses the real immediate parent and head. Never use the current workspace bookmark to guess the PR.
5. Link the ordered PRs with the [GitHub stack API](gh-stack-cli.md); extend an existing stack with only the verified new suffix. Re-read membership, order, bases, heads, and readiness before claiming success. Report incomplete operations and their verified URLs as a residual; resume by reusing proven heads and PRs, without duplicates.

Hand off the bottom open non-draft PR with `posture:stack-ready` by default, or `posture:stack-land` only on explicit land intent. Pass the verified stack identity and ordered scope so the babysitter does not infer membership from a local checkout. Never run `gh pr merge` on a stack member. Final stack landing belongs only to `ce-babysit-pr` under the explicit land posture, or to the user.
