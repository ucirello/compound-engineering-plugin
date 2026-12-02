# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Tree conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs from the absolute workspace root. Verify the remote URLs and pass the named base repository remote (often not `origin` for a fork PR) and the named head repository remote when different. The helper uses the exact PR head OID reported by GitHub; a fetched source tip is usable only at that OID. If a fork remote is missing, resolve and verify its URL from the PR before configuring it with `jj git remote add`; never fetch a same-named branch from another repository.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
WORKSPACE_ROOT="<absolute JJ workspace root>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$WORKSPACE_ROOT" --repo "<host>/<owner>/<repo>" --remote "<base-remote>" --base "<baseRefName>" --pr "<N>"
```

Add `--head-remote "<verified-source-remote>"` for a distinct head repository. If the exact source object cannot be fetched or local history is shallow, the helper falls back to GitHub's comparison of those same pinned OIDs, rejecting incomplete path evidence. If neither path supplies complete evidence, obtain it in a full local JJ clone before a verdict; never substitute a different ref or call the assessment complete with missing ancestors.

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file in the workspace's local ignored `.tmp/` state directory, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head workspace, publish its changes under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact tracking bookmark on the verified head repository and record its full OID (the base repository's `refs/pull/<N>/head` mirror can lag). Keep the old head under a private local recovery bookmark. Verify the fresh base tip and record the old series (`<base-oid>..<old-head-oid>`) before replay.
2. **Replay in a temporary colocated JJ workspace** from the recorded head. Use `jj workspace add --colocate --name "<dated-name>" --revision "<recorded-head-oid>" "<absolute-local-.tmp-destination>"` from the source root. Use one `YYYYMMDD-meaningful-kebab-slug` for the workspace name and destination basename, checking both registrations and paths for conflicts (`-2`, `-3`, …); record the identity once and keep it for retries. From the new root verify `jj git colocation status` before using it. Use `jj duplicate` on just the isolated PR series, then `jj rebase --revisions <verified-duplicate-series> --onto <fresh-base-oid>` with those exact duplicates; never rebase the shared original changes or their unrelated descendants. For base-only merges, replay the PR changes and account for any intentional merge-resolution differences; preserve author credit. Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rewrite and reopens the verdict: decide again with the new evidence. A user's grant does not carry over to a different verdict.
3. **Compare before pushing.** Compare old and new series, pairing each retained change by provenance and inspecting its description and parent-relative patch with `jj show <oid>` and `jj interdiff --from <old-oid> --to <new-oid>`. Read the final diff over the exact `<fresh-base-oid>` to `<new-head-oid>` range. Confirm no intended change disappeared and nothing the base already landed came back. Expect only already-accounted-for base merges to drop. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area from the temporary workspace's absolute root after aligning it to the candidate. Name checks that could not run as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease** on the recorded head SHA. Require the last fetched `<head-ref>@<verified-remote>` and a fresh server read to still equal that exact OID. Move only the verified local head bookmark to the validated candidate, then `jj git push --remote "exact:<remote>" --bookmark "exact:<head-ref>"`; JJ uses its last fetched remote target for the lease. On a conclusive changed-head refusal, reconcile the local bookmark, refetch and redo steps 2–5 once from the new pinned head. A second refusal stops, and an ambiguous outcome is reconciled without retrying. Never advance the lease and publish the old candidate.
6. **Bring the checkout along.** Revalidate the source workspace is clean and still on the recorded old head (including an empty child), verify the pushed OID, then use the exact-head alignment in `references/setup.md`. Preserve and report any unrelated work or movement.

Retire the temporary workspace when the update ends, whether or not it pushed. Stop its workers/watchers, move any sessions to a surviving workspace, and verify ownership, intended integration or retained recovery evidence, and the fate of tracked, conflicted, ignored and untracked files. From the surviving root run `jj workspace remove "<verified-owned-name>"` only when its files can safely be deleted; verify independently that the registration is gone and the directory is absent. Report retained evidence or incomplete cleanup. See [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
