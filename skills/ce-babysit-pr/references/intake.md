# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Merge conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Pass the local remote whose URL is the PR's base repository (the repository in the PR's URL); in a fork checkout that is often not `origin`:

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "<absolute target workspace root>" --remote "<base-remote>" --base "<baseRefName>" --pr "<N>" --repo "<host/owner/repo>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads, so it does not need push access or a clean checkout. The helper uses a disposable full-history JJ repository so it cannot move the user's bookmarks or checkout. It fetches the exact base branch and the head repository's source branch, which must equal the PR's advertised head OID. Missing/moved source, incomplete history, and ambiguous ancestry are `unknown`; preserve the diagnostic. For deeper inspection, use GitHub's PR evidence or fetch the exact verified bookmarks into JJ with `git.abandon-unreachable-commits=false`, then check the resulting OIDs against the recorded base/head before comparing. A different tip does not substitute for either OID.

1. **Intent.** Read the title, body, linked issues, commits, review threads, and the full diff. State the smallest goal the PR was trying to reach before judging how it reached it.
2. **What changed around it.** Read the base's changes since the merge-base against that goal, starting from the overlap reasons. Look for: the same problem already solved; the touched code moved, deleted, or deliberately simplified; changed APIs, types, or ownership boundaries; landing that would restore removed behavior or create a second way to do one thing; and a benefit that no longer pays for its maintenance.
3. **Replacements.** Search merged and open PRs for a replacement or competing implementation when titles, paths, or behavior suggest one.

A clean merge or rebase is never evidence that the PR is current. Sunk effort is never a reason to keep it.

## Verdict

Reach exactly one verdict before anything is pushed:

- **Update** — the goal is still useful and the implementation is the right shape.
- **Rework** — the goal is useful, but a mechanical update would keep the wrong implementation.
- **Close** — the PR is superseded, obsolete, directionally wrong, or not worth its cost.

| Verdict | Interactive run | Unattended run (`mode:pipeline`) |
|---|---|---|
| Update | Continue to the checkout gate. When the user's words authorize a rewrite (see Rewrite authority), the verified update runs after the first snapshot; otherwise the snapshot-driven watch handles currency as usual. | Continue quietly into the normal watch. Never rewrite. |
| Rework | Describe the smallest credible rework and stop before any watcher starts. | Return the needs-human result below before any snapshot. |
| Close | Recommend closing with the cited evidence and stop before any watcher starts. | Return the needs-human result below before any snapshot. |

Intake itself never merges the base into the PR; on a CLEAN PR that would be the unrequested base merge the snapshot reports as a defect. If the user replies "keep it" or "watch it anyway" to a Rework or Close verdict, continue to the checkout gate for this invocation. A later fresh invocation assesses again.

**Close.** Close only with the user's explicit permission. That permission covers closing with one comment that carries the evidence and thanks the contributor (`gh pr close "<N>" --repo "<[host/]owner/repo>" --comment "<text>"`, against the PR's base repository).

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the target workspace's `.tmp/rocketclaw/`, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Read the head SHA from the verified remote bookmark of the PR's head repository (the base repository's `refs/pull/<N>/head` mirror can lag), and retain that commit under a private local recovery bookmark.
2. **Rebase in an isolated JJ workspace.** Detect existing isolation first; preserve its name and honor harness lifecycle. When creating new isolation, use `ce-worktree` under the target workspace's local `.tmp/` layout. Capture the local creation date once; choose one `YYYYMMDD-<meaningful-kebab-case-slug>` identity (e.g. `20261008-pr-214`) for both its registration and destination basename. Check both for collisions, suffix `-2`, `-3`, etc., and keep the selected identity across retries and resumes. From the absolute source root use `jj workspace add --colocate --name "<name>" --revision "<recorded-head>" "<absolute-owned-destination>"`; use the harness's supported named colocated creation when it owns the workspace. From the destination's absolute root verify `jj git colocation status` and the registered name. If a required capability is unavailable, report the blocker; do not recreate existing isolation or use another workspace mechanism.

   In that workspace, record the ordered old series with `jj log` over the exact PR-only revset (`<base-oid>..<old-head>`). Using `jj duplicate --onto "<base-oid>" "<verified-PR-only-series>"` for a linear series avoids rewriting the original shared changes. For prior merges of the base, duplicate the PR-only non-merge changes in order onto the fresh base and check the old merge resolutions explicitly; if their effect cannot be preserved mechanically, reopen the verdict. Resolve conflicts by the PR's intent and the base's newer rules. A product or architecture disagreement stops the rebase and reopens the verdict; a rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Pair old and new changes by recorded order, authorship and description, and inspect each pair's patch differences with `jj interdiff --from <old-change> --to <new-change>`. Compare both exact series and final diffs (`jj diff --from <old-merge-base> --to <old-head>` and `jj diff --from <fresh-base> --to <new-head>`). Confirm no intended change disappeared and nothing the base already landed came back. Dropping a merge of the base itself is expected only when its intended resolutions are accounted for. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area in the isolated workspace. Name any that could not run; CI in the watch covers them after the push.
5. **Push with JJ's lease** on the recorded head SHA. Verify the last-fetched remote bookmark, actual host head, and local head bookmark still equal the recorded SHA; move only that verified local bookmark to the rewritten tip, then run `jj git push --remote "exact:<head-remote>" --bookmark "exact:<head-bookmark>"`. The recorded last-fetched SHA is the lease; do not update it and retry an obsolete series. On a lease failure, reconcile the local bookmark against the recovery record without overwriting other movement, refetch, record the new head, and redo steps 2–5 once. A second lease failure stops; denied or unknown authority stops immediately.
6. **Bring the checkout along.** Apply the same exact clean-head alignment gate in `references/setup.md` against the verified new head only when the source workspace is still at the recorded old head (including an empty `@` directly above it). Any other tip or new local work is preserved and reported.

Retire disposable run-owned isolation when the update ends, whether or not it pushed, subject to its lifecycle authority. Stop workers, record recovery bookmarks, move required evidence outside the target and read it back; if the rewrite was pushed, verify the exact integrated remote head. Inspect tracked changes, conflicts and ignored/untracked files; snapshots do not protect ignored or untracked content. Verify registration name, absolute path and sole run ownership. Leave the target and move any live OpenCode session to a surviving workspace before running `jj workspace remove <verified-name>` from that surviving workspace's absolute root, or use the authorized harness lifecycle for its own workspaces. Verify both deregistration and directory disappearance. Preserve and report residual state on failure; never force-delete it. Use `jj workspace forget` only to unregister while keeping files. Keep recovery bookmark cleanup separate.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
