# Managed-stack operations with JJ

Use only for a positively confirmed managed stack. Manager membership and ordering come from the fresh repository-scoped remote snapshot as in `references/setup.md`; a `gh stack link` handoff needs no local catalog. Keep shell operations non-interactive and use the absolute workspace root. Apply the `GIT_DIR=$(jj git root)` preamble in `references/setup.md` to repository-scoped `gh` calls; use the PR's verified base repository when selecting the manager's remote target.

## Align or re-probe a layer

Use the exact-head alignment in `references/setup.md`, inspecting the parent of an empty `@`. Do not import a new local manager checkout to find the layer or create a stack from dependency topology. For missing or ambiguous manager data, report the residual.

## Stage and publish the open dependents

1. Use the recorded baseline from `references/stack.md` and verify it against current host state. Fetch only the exact affected bookmarks from their verified remotes. Require each dependent's pre-update local/remote bookmark and old parent OID, and positively prove its own contiguous range `old-parent..old-dependent-head` and authority to update it. Stop on a moved or ambiguous target, unrelated unpublished bookmark revisions or competing workspace work, or unknown authority.
2. Stage the range for each dependent in ascending order. Use the temporary colocated workspace and lifecycle in `references/intake.md`; base it on the first verified dependent head. Use `jj duplicate --onto <verified-new-parent> -r '<old-parent>..<old-dependent-head>'` to move only staged copies. For each subsequent layer, use its predecessor's staged tip as the new parent. Verify preservation of each layer's intended delta (including authors and existing descriptions), fresh clean ancestry, and no conflicts across the entire sequence before publishing. Leave original source and target bookmarks unchanged during staging. If staging conflicts, end the transaction without publishing and report the conflicting layer; preserve needed recovery bookmarks and evidence per the workspace lifecycle. Do not resolve a different layer's semantic conflict.
3. Immediately before publishing, revalidate membership, target head, authority, and the recorded lease for each exact dependent. Move only the affected local bookmarks to the validated tips (`jj bookmark set -r <staged-tip> <dependent-bookmark>`). Use `jj git push --remote 'exact:<verified-remote>'` with one `--bookmark 'exact:<dependent-bookmark>'` argument per owned bookmark to publish only those named refs. JJ leases check the stored remote-tracking OIDs; do not replace recorded leases by fetching after verifying them. Where a proven all-or-none push is unavailable, publish in order and reconcile any partial success. Compare each expected tip to fresh local and remote evidence after success, rejection, or uncertain transport. Record both old and staged recovery tips, any observed remote progress, and the first rejected or divergent layer; never retry speculatively or push the active target as part of propagation.

## Land one prefix (only under `posture:stack-land`)

Once the bottom-most open PR is settled and its factual description maintenance is complete, capture the pre-land baseline. Verify that the GitHub manager resolves the PR number in the exact base host/repository using the same workspace and `GH_REPO`; if it cannot prove that mapping, report the ambiguity. Merge only that PR's managed prefix:

```bash
(
  cd "$workspace_root" || exit 1
  GIT_DIR=$(jj git root) && [ -n "$GIT_DIR" ] || exit 1
  export GIT_DIR
  GH_REPO="<host>/<owner>/<repo>" gh stack merge <bottom-most-open-settled-PR> --yes --squash
)
```

An unavailable manager operation, ambiguous lock, or failed merge leaves a residual; do not substitute `gh pr merge`. A known temporary manager lock permits a bounded retry after revalidation. If the PR was queued, maintain the existing watch until it is actually `MERGED`; never sync ahead of landing.

After the merge, re-probe manager order and PR states. Fetch the exact new base and revalidate remaining open heads. If GitHub already updated the chain, verify its ancestry and PR bases and leave them alone. Otherwise use the dependent transaction above: for the first remaining layer, its old boundary is the **recorded pre-merge head** of the landed layer and its new parent is the verified new base. This matters for squash merges: do not replay the landed layer's commits. Use only the positively confirmed new manager base for any necessary PR base correction (`gh pr edit <PR> --repo <host>/<owner>/<repo> --base <verified-base>` with the same JJ/GH preamble). Verify manager membership, order, ancestry and PR bases after sync; do not advance while any are unproven. Under `target` or `stack-ready`, print the scoped manager merge command when reporting ready-as-next; do not execute it.
