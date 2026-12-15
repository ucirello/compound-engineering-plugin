# Managed-stack REST and JJ recipes

Use these from the absolute target workspace root with the scoped `GIT_DIR` preamble in `references/setup.md`. `github_host` and `github_repo` identify the stack's verified host and base `owner/repo`. A Stack number is repository-scoped; a merge request is scoped to a PR number, not a Stack number.

## Discover order and align a layer

```bash
gh api --hostname "$github_host" --paginate --slurp \
  "repos/$github_repo/stacks?pull_request=$pr_number&per_page=100"
gh api --hostname "$github_host" "repos/$github_repo/stacks/$stack_number"
```

Use the listed `pull_requests` order (bottom to top). Verify the exact stack number, members, head refs and SHAs, plus target repository and URL. Compare handoff order on initial entry and freshly confirmed order at each transition. Use a host-qualified PR read for actual base ref, head repository and permissions on each layer. Apply the setup gate to fetch/track only the exact head bookmark and align the clean workspace with `jj new <verified-head-oid>` when needed. A clean empty `@` already above that OID needs no change. Never recreate local stack metadata or modify the remote chain to repair discovery.

## Propagate an authorized target push

1. Use the recorded pre-push receipt from `references/stack.md`. Freshly verify the stack ID/order, exact base/head repositories and refs, old dependent tips, and new target OID. Prove direct push authority on each dependent to be changed. The only changed input may be the authorized target head; if non-stack commits, ambiguous edges, dirty/conflicted work, missing authority, or unrelated remote movement prevent isolating the exact dependent series, park a stack residual. Never move trunk, the active target, unrelated bookmarks, or closed layers. This mechanical propagation does not change draft status or authorize entering a draft for review or CI work.
2. For each contiguous open dependent, bottom to top, identify its exact old series `old_parent_oid..old_dependent_oid` after confirming that the old parent is its actual ancestor and PR base. Duplicate only that series onto the new target tip or the preceding layer's validated candidate with `jj duplicate -r "$old_parent_oid..$old_dependent_oid" --onto "$new_parent_oid"`. Record candidate tips in the receipt. Validate ancestry, patch equivalence, exact scope and absence of conflicts before publishing any candidate. Conflicts or missing/drop evidence park the operation; preserve candidate/recovery references and do not decide another layer's conflict semantics. Duplicating leaves the original series and bookmarks recoverable.
3. Before each push, revalidate that this invocation still owns the work, re-probe membership, dependencies and the target/parent head, and confirm both the live dependent ref and its local and remote-tracking bookmarks still equal the recorded old tip. Move only the verified dependent's local bookmark with `jj bookmark set "$head_bookmark" --revision "$validated_oid"` and run `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`. JJ's tracked expectation supplies the lease; never refresh that expectation to a different OID and publish a stale candidate. An exact remote match and verified ancestry after push complete that layer's receipt. Repeat only for the next recorded dependent. Multiple pushes are not atomic.
4. Record outcomes per layer. After interruption, refusal or uncertain transport, re-read live refs and compare old and candidate OIDs. A verified candidate on the remote is already applied; an unchanged old tip may be continued only after fresh verification and resolved cause. Unknown push outcome, changed permissions, a mismatched head or changed order stops with a precise residual and recovery refs. Never overwrite unexpected remote work or rerun the entire chain.

## Land one verified prefix (`posture:stack-land` only)

The [Stacks merge API](https://raw.githubusercontent.com/github/gh-stack/main/internal/github/merge_async.go) merges or queues the prefix through the specified PR. Select the **bottom-most open settled** layer, only after the full applicable readiness gate and description refresh. Immediately re-read exact stack order and prefix PRs (host, repository, state, draft, head OID, base ref); confirm the prefix is in scope and ensure squash is allowed. There is no documented `expected_head_sha` submit field; do not claim an API compare-and-swap. If head/order/authority cannot be verified or the available API cannot safely submit the intended prefix, park a residual.

```bash
gh api --hostname "$github_host" --method PUT "repos/$github_repo/pulls/$pr_number/merge-async" \
  -f merge_method=squash -f merge_action=default
gh api --hostname "$github_host" "repos/$github_repo/pulls/$pr_number/merge-async/$merge_uuid"
```

Write an intent receipt durably under `STATE_DIR` **before** the PUT: invocation, stack number, ordered prefix PRs and verified heads, endpoint PR, authorization/posture, and candidate action. Submit once. Save the raw acknowledgement, status and `details.uuid` when present; for a `pending` response with a valid UUID, poll that same GET at the normal cadence for at most five minutes or the remaining invocation budget, whichever is shorter. On every resume or new invocation against that prefix, inspect any unresolved receipt before handling a terminal observation or making a submission decision. Never send another PUT for a pending request, ambiguous timeout, crash before recording the response, or HTTP 409. Reconcile via the saved UUID and live PR/queue/stack evidence (`mergeQueueEntry` or the exact PR's state). Missing UUID for `pending`, 404, denial, unknown status, or an exhausted poll with unproved outcome is a recoverable residual. `failed` records its message and parks; `enqueued` remains open and is not success. In an interactive run, keep monitoring that PR at bounded cadence without repeatedly responding to an unchanged readiness wake; a pipeline returns a queued or pending residual rather than spinning.

Only count landing after fresh PR reads verify actual `MERGED` for the intended prefix. Fetch the verified remaining refs with JJ and re-read stack order, PR bases and ancestry; accept server retargeting only when verified. If a remaining layer still requires an unsupported retarget/sync operation, report the exact mismatch as a stack-sync residual. Do not invent a REST sync/rebase endpoint, change PR bases opportunistically, or substitute individual PR merges. After reconciliation, use the existing invocation budget and posture to continue on the next eligible layer.

Under `target` or `stack-ready`, report the ready prefix with its exact PR URLs and leave the final merge decision to the user.
