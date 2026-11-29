# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Mechanical conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Resolve the exact base and head repositories and refs from the PR, with the repository-scoped `gh` preamble in `references/setup.md`. Pass the remote matching the PR's base repo and the remote matching the PR's head repo (these can differ on forks), and the full `headRefOid`. If no verified head remote or ref is available, or the fresh fetch disagrees with the observed PR OID, the comparison is unknown: report what could not be verified and do not substitute a stale local branch.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
workspace_root="$(jj workspace root)" || exit 1
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" \
  --remote "<base-remote>" --base "<baseRefName>" --head-remote "<head-remote>" \
  --head "<headRefName>" --head-oid "<headRefOid>" --pr "<N>")
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads, so it does not need push access or a clean checkout. Work from the exact base and head OIDs the overlap check fetched, not local branches. Inspect them with `jj --at-op=<intake_operation>` from the absolute workspace root; the helper deliberately leaves its fetch operation unintegrated so it does not advance current tracking bookmarks or change the working copy. Do not integrate it. If either OID could not be fetched, assess from independently verified PR and base API evidence only; report missing history and do not apply a rewrite without complete exact evidence.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file in the workspace-local `.tmp/rocketclaw/` run directory, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR if monitoring is authorized. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact head bookmark from the verified head remote; require it to match the PR OID and keep the commit under a private recovery bookmark (not the base repo's `refs/pull/<N>/head` mirror, which can lag). Fetch the exact base bookmark from the verified base remote into the active JJ repo and confirm it matches the fresh snapshot evidence; do not integrate the read-only intake operation.
2. **Rebase in an owned colocated JJ workspace** at the recorded head onto the freshly fetched base. Use `ce-worktree` to reuse only suitable existing isolation or to create the dated `YYYYMMDD-pr-<N>-update` workspace, using one local creation date and a stable, collision-checked name and matching basename under the absolute source workspace's `.tmp/`. From that source root use `jj workspace add --colocate --name "<selected-name>" --revision "<recorded-head>" "<absolute-owned-destination>"` and verify `jj git colocation status` from the new root. Never rename existing isolation or source/PR bookmarks. In the isolated workspace, replay only the PR-owned series onto the exact base, without moving the shared PR bookmark or unrelated descendants while preparing the rewrite (use `jj duplicate --onto <verified-base> <exact-pr-owned-revset>` for a linear series; when dropping base merges, replay the non-merge PR changes in original topological order and compare the complete endpoint diff, including any prior merge resolutions). Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Enumerate both exact series with `jj log`; match changes by change ID or original commit provenance, and compare each patch (`jj diff -r <commit> --git`) plus each range's endpoint diff. Confirm no intended change disappeared and nothing the base already landed came back. Dropped base merges are expected, not lost work. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the isolated JJ workspace as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease.** Just before moving the verified local PR bookmark to the validated rewrite, require the tracked remote bookmark still points at the recorded old OID and the local bookmark has not independently moved. Push only that exact bookmark to the verified remote with `jj git push --remote 'exact:<head-remote>' --bookmark 'exact:<head-bookmark>'`; JJ checks the live remote against the recorded fetch. Do not use a later fetch to refresh the lease while keeping a rewrite based on old evidence. On a lease refusal, refetch, record the new head, and redo steps 2–5 once. A second refusal reports that the branch is actively being pushed to and stops.
6. **Bring the workspace along.** Use the clean-head alignment gate in `references/setup.md` only if the original workspace still represents the recorded old head, or is already aligned to the verified new pushed head. Any unrelated tip, dirty/conflicted state, or ignored-file collision is a stop and report, not a reset.

Retire only the run-owned workspace when the update ends and teardown is authorized and safe, whether or not it pushed. Keep recovery bookmarks and, if necessary, a separate bookmark for unpushed work. Stop workers, move the active session and command cwd to a surviving absolute workspace, verify registration name, absolute path and run ownership, prove integration when required, and copy and read back required evidence outside the target. Inspect tracked state, conflicts, untracked and ignored contents before removing anything. From the surviving root run `jj workspace remove <verified-workspace-name>` and verify both deregistration and directory disappearance. If removal is denied, incomplete or unsafe, retain remaining state and report; never use a directory-delete fallback. `jj workspace forget` is only for unregistering while preserving files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
