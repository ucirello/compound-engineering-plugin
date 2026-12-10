# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Merge conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Read the host-qualified PR endpoint for `.base.repo`, `.base.ref`, `.base.sha`, `.head.repo`, `.head.ref`, and `.head.sha`. Match each repository to a named remote using `jj git remote list` (a fork PR usually has two different remotes). Use the exact OIDs from that observation. If a remote is missing or the helper reports shallow history, use a full `jj git clone --colocate` of the verified base repository under the source workspace's ignored `.tmp/`, verify `jj git colocation status` inside it and use `jj git remote add` there for the verified head repository if distinct. Keep the scratch clone available for the assessment and record its absolute root with the OIDs. If the head repository/ref cannot be fetched, or a ref moves, refresh the PR observation and retry against the exact refs once; otherwise report the evidence gap and never substitute another branch or a stale local tip.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" \
  --remote "<base-remote>" --base "<base-ref>" --base-oid "<base-oid>" \
  --head-remote "<head-remote>" --head "<head-ref>" --head-oid "<head-oid>")
```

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the workspace's ignored `.tmp/`, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head workspace, push its changes under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local changes/bookmark will need reconciliation when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the verified head repository's exact bookmark, verify its OID independently against the actual remote branch and PR (the base repository's pull-ref mirror can lag), and create a private recovery bookmark at that OID. Refresh and verify the base too.
2. **Rebase in an isolated JJ workspace.** Apply `ce-worktree`'s isolation-first and harness ownership rules. Reuse suitable existing isolation under its verified name; create only when needed. Capture the local date once, select `YYYYMMDD-pr-<N>` (or a meaningful dated slug, without double-prefixing a caller's name), and keep it across retries and resumes. Use the same name as destination basename under the source workspace's ignored `.tmp/`; check registration and destination collisions, appending `-2`, `-3`, etc. For agent-owned creation, run `(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$recorded_head" "$absolute_destination")`. Use harness-native colocated creation when it owns isolation and verify both the name for new workspaces and `jj git colocation status` from the created root. If creation cannot meet those requirements, report the compatibility blocker. Do not rename or recreate existing isolation, or change existing PR/source bookmark names. JJ workspaces share repository state: build the candidate on a private draft copy (for a linear series, `jj duplicate` the exact PR-only revset and rebase the duplicate onto the verified base), leaving the original bookmarks and user work anchored. When the old series merges only the base into the PR, replay the PR-only non-merge changes in order, and explicitly compare any merge-resolution content before proceeding. Resolve conflicts by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Use `jj log` for both exact series (`<old-merge-base>..<old-head>` and `<new-base>..<candidate-head>`); pair changes in order using source provenance, descriptions and `jj diff -r <commit> --git`, then compare both exact endpoint diffs with `jj diff --from <base> --to <head>`. Confirm no intended change disappeared and nothing the base already landed came back. Dropped merges of the base into the PR are expected only when their relevant resolution content survives. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the isolated workspace as unverified; CI in the watch covers them after the push.
5. **Push the exact bookmark with JJ's lease.** Immediately before moving the PR bookmark, verify its local and tracked remote targets still equal the recorded head. Move only that bookmark to the vetted candidate, then run `jj git push --remote <head-remote> --bookmark <head-bookmark>` with exact selectors. Do not refresh the tracked expectation between the check and push. If the lease refuses, preserve both heads, refetch, record the new remote head and redo steps 2–5 once after proving the local bookmark still holds only this run's candidate. A second refusal reports that the branch is actively being pushed to and stops. Stop on unrelated changes or a different push failure. Re-read the PR and exact remote branch to verify the new head.
6. **Bring the workspace along.** Align with `jj new <verified-pushed-oid>` only when the original workspace still represents the recorded old head (including an empty `@` immediately above it) and the clean-work and ignored-content checks in `references/setup.md` pass. If it is already aligned, keep it. Any unrelated work or uncertainty stops alignment and is reported.

Retire a disposable run-owned workspace when the update ends, whether or not it pushed, subject to cleanup authorization and harness lifecycle authority. Stop workers and leave the target; move any active harness session to a surviving workspace. Verify the exact registered name, absolute path and ownership. Inspect tracked changes, conflicts, ignored and untracked files; a snapshot does not protect ignored or remaining untracked files. Verify integration for pushed work; preserve recovery bookmarks and copy and read back required evidence outside the target, including any retained candidate from a failed push. If safe, run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")`, then verify both deregistration and directory disappearance. Report incomplete cleanup and preserve remaining state without force-deleting it. Never remove unrelated, still-referenced or non-disposable state. Keep bookmark deletion separate; `jj workspace forget` is only for unregistering while preserving files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
