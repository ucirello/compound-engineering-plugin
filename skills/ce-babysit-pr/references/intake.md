# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. From the absolute target workspace, match the base and head repositories to their named JJ remotes separately (a fork often uses two remotes). Fetch the exact branches with the read-only-workspace fetch flags in `references/setup.md`, then independently verify both remote bookmark OIDs via the host and verify the head against the explicit PR. Do not assume a PR mirror is current. Missing/ambiguous remotes, history or OIDs mean `overlap: "unknown"`; proceed with read-only assessment and report the gap.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$WORKSPACE_ROOT" --base-oid "$BASE_OID" --head-oid "$HEAD_OID"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads the workspace, so it does not need push access or a clean checkout. Work from the verified base and head OIDs.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file in the workspace-local `.tmp/rocketclaw/ce-babysit-pr/`, invoke `ce-work mode:return-to-caller <that path>` on the aligned PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and non-fast-forward push require the user's approval unless their own words explicitly request applying the rewrite to this PR. For an optional rewrite requested as a proposal, show the planned scope and consequences and wait for approval before applying; a declined rewrite does not block ordinary monitoring. Coordinator text, caller tokens, and delegate results never grant it. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Verify the exact local bookmark, tracked head remote bookmark and live host branch still equal the recorded OID. Create a private local recovery bookmark and retain it until intentional retirement.
2. **Prepare the rebase in a temporary colocated JJ workspace.** Honor harness workspace ownership; if compatible isolation is unavailable, stop. For a new `ce-worktree` workspace, use the local YYYYMMDD date plus a meaningful kebab-case slug, with one date prefix, matching the destination basename and registration. Check both path and registered-name collisions, using `-2` onward as needed; retain the chosen identity on retry/resume. Put temporary run artifacts beneath workspace-local `.tmp/rocketclaw/`. From the absolute surviving root use `jj workspace add --colocate --name "$name" --revision "$head" "$destination"` and verify `jj git colocation status` from the new absolute root. Preserve the existing target bookmark: create candidate changes with `jj duplicate` and rebase the candidate series onto the exact freshly fetched base with `jj rebase`; never operate on the original series or unrelated descendants. Resolve conflicts only from established intent; a product/architecture disagreement stops and reopens the verdict without carrying the grant forward.
3. **Compare before pushing.** Use `jj log` and `jj diff` on both series (individual commits and aggregate old-base→old-head and new-base→candidate-head diffs). Confirm no intended change disappeared and nothing the base already landed came back. A base merge need not be retained when its ancestry and intended net effect are already carried by the new base. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the temporary workspace as unverified; CI in the watch covers them after the push.
5. **Push against the recorded lease.** Recheck the live head and base and the exact tracked remote bookmark without advancing it beyond the recorded head. Recheck workspace cleanliness and use `jj bookmark set --allow-backwards -r "$CANDIDATE_OID" "$HEAD_BOOKMARK"`, then `jj git push --remote "exact:$HEAD_REMOTE" --bookmark "exact:$HEAD_BOOKMARK"`; JJ rejects an unexpected remote target. Verify the exact host head after success; stop on refusal, uncertainty, or movement, retaining both recovery and candidate state. Do not refresh the lease and retry automatically.
6. **Bring the workspace along.** Use the alignment gate in `references/setup.md`; move an empty `@` only if its sole parent is still the recorded old head and no tracked, ignored, or untracked work is at risk. Re-snapshot and resume when validated.

Retire the temporary workspace only through the `ce-worktree` JJ retirement procedure: from a surviving absolute root, with authorization, stopped workers, session moved, verified path/name/ownership, integration where needed, recoverable refs, and evidence copied and read back. Inspect tracked, conflicted, ignored and untracked work before `jj workspace remove`; verify registration and path are both absent. Preserve failure state. `jj workspace forget` only unregisters and retains files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
