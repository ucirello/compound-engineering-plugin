# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Verify the base and head JJ remote URLs against the repositories in the PR record. For a fork they may be different remotes. Pass the full PR head OID and the current live base branch OID (read the exact base ref through the host API; the PR's historical `baseRefOid` can lag). If a matching remote is missing, establish it from the verified repository URL or report missing evidence. The helper rejects any fetched tip that does not match its observation.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
cd "<verified absolute workspace root>" || exit 1
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$PWD" --remote "<base-remote>" --base "<baseRefName>" --base-oid "<live-base-oid>" --pr "<N>" --head-remote "<head-remote>" --head "<headRefName>" --head-oid "<headRefOid>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

For incomplete shallow history, repeat the exact-ref check from a full JJ clone under the target workspace's ignored `.tmp/rocketclaw/`, using the same verified base/head identities. If complete history or a unique merge base still cannot be verified, keep the result unknown; never substitute another branch.

## Assess

Assessment only reads, so it does not need push access or a clean checkout. Work from the base and head OIDs the overlap check fetched, not local branches.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the workspace's ignored `.tmp/rocketclaw/`, invoke `ce-work mode:return-to-caller <absolute plan path>` on the verified PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Verify and fetch the head repository's exact branch via `references/setup.md`; record its OID and keep it under a private recovery bookmark. The base repository's PR mirror can lag.
2. **Prepare the rebase in isolation.** Detect existing isolation first; reuse it under its verified name only when it can preserve the old series and any unrelated files. If a new workspace is needed, use `ce-worktree` under ignored `.tmp`. Choose one `YYYYMMDD-pr-<number>-update` workspace name and destination basename, capture the local date once, check registrations and paths, suffix collisions `-2`, `-3`, etc., and retain the chosen identity across retries. The native creation is `jj workspace add --colocate --name "$name" --revision "$recorded_head" "$destination"` from the absolute source workspace; verify `jj git colocation status` from the new absolute root. If the host cannot honor its lifecycle, required name or colocation, stop. Preserve existing workspace and PR/source bookmark names. Duplicate the verified PR-only series onto the newly fetched base with `jj duplicate --onto <exact-base> <explicit-PR-series>` or an equivalent JJ replay that omits base-only merges, keeps contributor authors and original descriptions, and does not move the original bookmark during preparation. Resolve each conflict by the PR's intent and the base's newer rules. A product or architecture disagreement stops the rebase and reopens the verdict; a rewrite grant does not carry over to a new verdict.
3. **Compare before pushing.** Match old and new PR commits in order (`jj log` with full descriptions), compare their patches with `jj interdiff` and read the final exact base-to-head diff with `jj diff --from <base-oid> --to <new-head-oid> --git`. Confirm no intended change disappeared and nothing the base already landed came back. Merges of the base into the PR are expected omissions. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the temporary workspace as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease.** Immediately before moving the exact verified local bookmark to the validated rewritten OID, verify both that bookmark and its fetched remote-tracking bookmark still equal the recorded head. Push only that bookmark to the verified head remote (`jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`); JJ checks the remote against the last fetched expected state. Do not fetch a newer expectation and push the old rewrite. For a proven concurrent remote update, preserve the prepared rewrite and reconcile the local bookmark only if its exact state is still owned and verified, then refetch and redo steps 2–5 once from the newly observed head. A second race, permission failure, or uncertain state stops with recovery evidence.
6. **Bring the checkout along.** Reapply the exact-head clean alignment gate from `references/setup.md` only if the user's original workspace is still clean and aligned to the recorded old head. Any other state may hold unrelated work; stop and report.

Retire an authorized, disposable run-owned temporary workspace through `ce-worktree` cleanup whether or not the update pushed. Stop workers, leave it and move any active session to a surviving workspace; verify registered name, absolute path and ownership, prove integration or preserve any unapplied result and recovery bookmarks, copy and read back evidence outside the workspace, and inspect tracked, conflicted, ignored and untracked content. From the survivor use `jj workspace remove "$name"` and verify both deregistration and directory disappearance. Report incomplete cleanup without force or a directory-deletion fallback. `jj workspace forget` is only for retaining files; bookmark cleanup is separate.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
