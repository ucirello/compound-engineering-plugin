# Remote stack verification and JJ transport

Use the complete ordered remote entries in `pr_chain` from a fresh snapshot. Match the stack node ID, stack number, repository and trunk, and each PR node ID, host-qualified URL, position, state, head repository/ref/OID and base ref/OID. For branches you will fetch or push, map each repository to its exact JJ remote (verify both fetch and push destinations), and corroborate the PR OID from the live exact remote branch. Do not infer the remote from its name or the ref from a PR number. Stack links created through explicit PR URLs need no local stack catalog or current branch. Use `references/setup.md` for JJ alignment and checked `GIT_DIR` for repo-scoped `gh`.

## Before a target push

From the absolute JJ workspace root, fetch only the verified bookmarks on their respective remotes:

```bash
(cd "$workspace_root" && jj git fetch --remote "exact:$remote" --branch "exact:$bookmark")
```

For the target and every open dependent, record the verified PR and remote identities, old local and remote bookmark OIDs, and old immediate parent OID. A layer's old head must descend from its exact old parent; prove its range contains only that PR's changes and that the local bookmark has no unrelated commits or workspace owners that would be affected. A verified remote-only bookmark can be tracked under `references/setup.md`. Park on conflicting ownership, queue protection, draft/scope restrictions, unknown push rights, or ambiguous ancestry. Keep recovery bookmarks and a private journal under workspace-local `.tmp/rocketclaw/` that survives retries. Ensure a clean, conflict-free workspace before the delegate can push; if the baseline cannot be established, stop before invoking it.

## Replay only the open dependents

Confirm the target's new pushed OID both on GitHub and on its exact tracked bookmark. Re-read the same remote stack and revalidate the recorded order, refs, permissions, and old dependent OIDs. Work bottom-up from the immediate open dependent. Never rebase the active target, trunk or another stack.

For a verified linear layer, `OLD_PARENT..OLD_HEAD` must be exactly the layer-exclusive series, with no merges, gaps, or unrelated changes. Use JJ's rebase-on-copy operation to stage it without rewriting any original revision, workspace or PR bookmark:

```bash
(cd "$workspace_root" && jj duplicate -r "$old_parent..$old_head" --onto "$new_parent")
```

The first `new_parent` is the verified pushed target; later ones are the previous planned dependent tips. Record the resulting commits under private recovery bookmarks. Verify the exact new parent, per-commit intent and the full old/new layer diffs (`jj diff --from OLD_PARENT --to OLD_HEAD` and the equivalent new pair), including retained descriptions and authors. Validate every copied change for conflicts and run the focused checks. Plan all affected layers before publishing. If a copy conflicts or a semantic choice is needed, abort the publication plan, preserve recovery evidence, and park a `needs-human`/stack-sync residual. Original PR bookmarks have not moved; do not resolve another layer's conflict as part of mechanical propagation.

## Publish exact dependent bookmarks with leases

Serialize publication against local operations. Re-read the remote membership and exact OIDs before each push, including the target and every previous published or not-yet-published layer. Require the local dependent bookmark and JJ-tracked remote bookmark still equal the recorded old OID. Keep the original lease; a freshly fetched different OID invalidates the plan rather than granting a new lease. Move only the exact dependent bookmark from that old OID to its validated new OID, then use:

```bash
(cd "$workspace_root" && jj bookmark move --from "$old_head" --to "$new_head" "exact:$bookmark" &&
  jj git push --remote "exact:$remote" --bookmark "exact:$bookmark")
```

JJ leases the verified tracked remote OID. Use a proven atomic exact-ref operation where available; otherwise publish bottom-up and stop on the first rejected, uncertain, or divergent result. After each result, fetch the exact refs again, reconcile against the journal, and re-read the PR/stack. Verify the target is unchanged and each published remote and local bookmark equals the planned tip, with the verified parent in its ancestry. On rejection or ambiguity, preserve requested and observed OIDs, recovery bookmarks and partial progress. Do not overwrite a concurrent update, roll back a published layer, or retry blindly. Report the first incomplete layer and resume only from re-proven state; leave any local bookmark still at a staged tip visible as such.

## Land a verified remote prefix (`posture:stack-land` only)

Re-probe the exact stack and prefix immediately before landing. The prefix ends at the bottom-most open settled PR, has no earlier open layer, and includes no draft to be landed, closed-unmerged gap, unknown status, or unverified head. Verify that the installed command or supported host API can land **that exact prefix in that base repository** without local tracking or fallback. Read `gh stack merge --help` and its documented identifier resolution. A bare number is interpreted as a stack number first in current `gh stack`; use a PR number only after a read-only lookup proves there is no stack with that number in the verified repository and the command resolves the intended PR. Use a stack number only when the entire set it would act on is exactly the authorized open prefix. Check the command's repository context against the verified base host/repo. If it offers an unambiguous remote selector, use it; never guess support for PR URLs or flags. If exact remote prefix selection, repository context, or capability cannot be proved, park a stack residual. Never fall back to an argument-free command or standalone `gh pr merge`.

Execute only the verified remote selector, non-interactively, using the permitted merge method. A successful enqueue is pending: watch (or return a queued pipeline residual) until the host confirms every PR in the intended prefix is actually `MERGED`. Do not retry an ambiguous or queued request. Reconcile the actual prefix states after all responses, including rejection and timeout.

## Synchronize after verified landing

Only after actual `MERGED`, fetch the exact trunk and surviving bookmarks with JJ from their verified remotes and re-read the remote stack, PR bases/OIDs and queue. Preserve all recovery and landed refs. This is fetch/reconciliation, not a blanket history update: no automatic trunk movement, pruning, re-linking or pushes. Report surviving layers that need attention. If the host changed the immediate base after the land, verify the new base and actual ancestry before any later work; never guess a replay range across a squash merge. A failed or partial sync becomes a residual; it does not undo the confirmed land. Advance only once the verified fetch and remote reconciliation finish, and only to the next in-scope open layer.
