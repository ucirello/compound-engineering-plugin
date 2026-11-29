# Managed-stack operations

Apply these recipes only to positively confirmed manager membership. Use GitHub's stack API for membership and prefix merges and JJ for local bookmarks, graph changes and transport. All JJ operations and scoped `gh` calls use the absolute workspace root and `GIT_DIR` setup in `references/setup.md`. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) and the [GitHub stack merge API](https://github.github.com/gh-stack/reference/merge-api/).

## Discover and align

Use fresh snapshot `pr_chain.entries` or the host's scoped `GET repos/<base-repo>/stacks?pull_request=<N>` and `GET repos/<base-repo>/stacks/<stack-number>`. Check exact PR identities, head OIDs, and bottom-to-top order. Use the ordinary JJ alignment in `references/setup.md` for each active layer; no local manager import or special checkout is required.

## Prepare a native cascade

From the fresh ordered entries, verify each intended dependent's exact old parent/head OIDs, head repository, tracking remote, push authority and unambiguous local bookmark at the still-current remote OID. Prepare all candidates bottom to top without changing the live bookmarks: retain recovery references and duplicate each layer's exact linear series onto its new parent using `jj duplicate --onto <new-parent> <old-parent>..<old-head>`. Use the preceding candidate head as the next new parent; do not rebase the target layer in a post-push cascade. A shared range, merge, conflict, occupied or dirty workspace, or ambiguity about old or new ancestry produces a residual before publishing any candidate. Compare original and candidate patches with `jj interdiff` and verify the complete graph, unchanged active target, and no loss of unrelated work.

Re-read stack order and all old remote and local bookmark OIDs immediately before publishing. For each authorized dependent use only its exact bookmark and verified remote with `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`, relying on JJ's remote-bookmark lease. Stop on divergence or rejection and report verifiable partial progress; never bypass a lease or retry by just accepting a different lease. Final verification re-reads every affected remote bookmark, PR relationship, and ancestry. Do not infer readiness on the new heads before their review and CI are re-proven.

## Land one prefix (only under `posture:stack-land`)

Use the **bottom-most open settled** PR, with its verified head OID. Recheck order, readiness, and head immediately before submission. GitHub's async operation merges the entire stack prefix through the selected PR atomically. Example after applying `references/setup.md`'s scoped `gh` context:

```sh
gh api --hostname "$host" --method PUT "repos/$base_repo/pulls/$pr_number/merge-async" \
  -f merge_method=squash -f merge_action=default -f sha="$settled_head_oid"
```

For pending, keep `details.uuid` in the local invocation state and poll `GET repos/<base-repo>/pulls/<N>/merge-async/<uuid>` within the budget. Reconcile an existing request (HTTP 409) against its UUID, head and options; do not submit again. A queued response is not a completed merge. Re-probe PR state, keep watching an OPEN queued prefix (or return a queued pipeline residual), and proceed only after actual `MERGED`. An unknown response, unavailable async API, or failed request is a residual; never fall back to an individual PR merge endpoint.

After an observed merge, refresh the manager order, exact trunk bookmark and remaining open heads. If GitHub already retargeted the next PR, verify its base repository and ref. Otherwise repair only the expected next-layer base link, and only when the manager and landed prefix prove that link must move from the just-landed head to trunk; use `gh pr edit` with explicit repo and base after revalidating that state. Reconcile remaining layers onto the fresh trunk with the native cascade above, using pre-merge layer boundaries to avoid replaying the landed prefix. Verify that managed order and remaining base links agree with the open layers. Do not rewrite if no repair is necessary; preserve local trunk or archived branches with unrelated work. A failed or uncertain sync leaves a recoverable residual and prevents advancement.

Under `target` or `stack-ready`, report the exact ready-as-next PR and its stack merge page so the user can land it. Do not submit an async merge.
