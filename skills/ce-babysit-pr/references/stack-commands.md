# Remote GitHub stacks and JJ operations

Run with the repository context from `setup.md`. GitHub owns stack membership, merge jobs, and the queue. JJ owns local changes, bookmarks, and ref pushes. No checkout-local stack catalog is required.

## Verify the stack from the explicit PR

Use the [Stacks REST API](https://docs.github.com/en/rest/pulls/stacks) on the verified host and base repo:

```bash
gh api --hostname "$host" -H 'X-GitHub-Api-Version: 2026-03-10' \
  "repos/$owner/$repo/stacks?pull_request=$pr_number&per_page=2"
gh api --hostname "$host" -H 'X-GitHub-Api-Version: 2026-03-10' \
  "repos/$owner/$repo/stacks/$stack_number"
```

Require one matching stack, the same stack number and ordered member numbers in both responses, and a target entry that matches the explicit PR's repo, number, base ref, head ref/OID, state and draft status. For each mutation, cross-check the relevant members with `GET repos/<owner>/<repo>/pulls/<number>` and exact branch reads. Require independently verified head repository, writable remote, bookmark, full OID, immediate base repository/ref/OID, and open state. The explicit PR and optional handoff stack number must match the remote stack; a handoff number is evidence to cross-check, not a selector to override the explicit PR. For remote discovery fallback and absence semantics use `setup.md`.

## Align a layer or propagate an owned change

Use `setup.md` for clean alignment to the exact pushed layer. Use the pre-push baseline and replay bounds in `stack.md` for dependent work. Prepare the entire intended suffix before publishing it: in the owned colocated JJ workspace, for each bounded, verified layer series, use `jj duplicate --onto <verified-new-parent-oid> -r '<verified-layer-only-revset>'`. Verify and retain the original OIDs, compare the old and new series and their aggregate diffs, and require a unique conflict-free tip. Never drag a lower layer's changes into the replay or rebase onto a moving bookmark. Stop on conflicts or unexpected differences; keep recovery bookmarks, leave the active target untouched, and report. Use the evidence-preserving JJ workspace cleanup in `intake.md`.

Move only the exact verified tracking bookmark for the next eligible dependent to its validated tip. Before moving it, ensure its local state is absent or compatible and the last-fetched remote-tracking OID still equals that dependent's baseline. Immediately before pushing, revalidate the active target, ordered membership, remote branch lease, and expected parent; do not advance the expected lease to accommodate unrelated movement. From the absolute JJ root, publish only that bookmark with `jj git push --remote <verified-head-remote> --bookmark 'exact:<dependent-bookmark>'`. Use the last-fetched OID as the lease and re-read host and remote after each attempt. Do not force or bypass JJ's lease. If separate pushes are required, verify each result before proceeding; on partial failure reconcile using the exact preflight and intended OIDs and report the first rejected or divergent layer. Do not replay or push again merely because a response was lost.

## Land a verified prefix (only under `posture:stack-land`)

Use GitHub's [asynchronous merge endpoint](https://docs.github.com/en/rest/pulls/pulls?apiVersion=2026-03-10#merge-a-pull-request-asynchronously). Select the bottom-most open settled PR after a fresh remote stack and readiness check. Revalidate the stack number/order, the full affected open prefix, draft/state/readiness gates, and exact OID. Record the pre-land recovery baseline in `stack.md`.

```bash
gh api --hostname "$host" -H 'X-GitHub-Api-Version: 2026-03-10' \
  --method PUT "repos/$owner/$repo/pulls/$pr_number/merge-async" \
  -f sha="$verified_head_oid" -f merge_action=default -f merge_method=squash
```

Use the host's default queue policy. The example requests squash for a direct merge; omit `merge_method` when a queue is required and let GitHub use the queue's method. Do not bypass rules or use synchronous `gh pr merge`. A 202 is acceptance; persist the request UUID with the stack/PR/head identity in the invocation's workspace-local journal and poll the exact `/merge-async/<uuid>` resource. A 409 may describe an existing request; reconcile that request against the recorded PR, expected head and options without duplicate submission. On an ambiguous response, reconcile host and saved invocation state before any further action. `enqueued` or a still-OPEN PR means keep watching (or return the bounded queued residual); only a fresh host read proving actual `MERGED` permits the post-land transition. On wakes or resume while the request is outstanding, check its state before dispatching any head-changing work, blindly resubmitting, or switching layers. A failed job returns the exact host blocker; do not sync or replay after a failed submission.

Under `target` and `stack-ready`, give the user the host PR URL and explain this is the next ready layer; do not run the merge endpoint. For a CLI handoff, only print a command whose support for the explicit remote target and repository is verified; otherwise give the exact PR link and GitHub stack merge action.
