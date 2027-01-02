# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh exact refs. Resolve the PR's base repository, head repository (including the fork, if any), branch names, and full OIDs from the host. Use an independent exact base ref lookup. Pass both verified repository URLs and the PR's observed base/head OIDs. JJ fetches the named branches in a disposable local repository, and rejects a missing branch or a tip that differs from the PR observation. It does not substitute another branch if the exact source cannot be retrieved. If the API still shows a PR head but its named branch is gone, report that limitation.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" \
  --base-url "<verified-base-url>" --base "<baseRefName>" --base-oid "<observed-base-oid>" \
  --head-url "<verified-head-url>" --head "<headRefName>" --head-oid "<observed-head-oid>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads, so it does not need push access or a clean workspace. Work from the exact base and head OIDs the overlap check validated. For local history or diffs, fetch those exact bookmarks and verify the OIDs in an isolated JJ repository, or use the host's read-only exact commit/diff views; the helper's disposable repository is removed when it exits. If an OID moves or cannot be read, report the missing evidence instead of silently comparing a newer tip.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under `$workspace_root/.tmp/rocketclaw/ce-babysit-pr/`, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact verified head bookmark from the head repository and require that it matches the freshly observed host OID (the base repository's PR mirror can lag). Keep that commit under a private local recovery bookmark. Record and fetch the exact base bookmark/OID too.
2. **Rebase in a temporary colocated JJ workspace** under `$workspace_root/.tmp/rocketclaw/ce-babysit-pr/`. From the absolute source root use `jj workspace add --colocate --name "<unique-name>" --revision "<recorded-head>" "<absolute-owned-destination>"`; verify with `jj git colocation status` from the created absolute root. Duplicate the bounded PR-only change series before rebasing so the original and recovery bookmark are preserved. Use JJ revision sets to select only changes between the captured merge base and old head; do not rebase the base side or unrelated descendants. Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict: decide again under Verdict with the new evidence. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Use `jj log --no-graph` on the old and new bounded series to map commits, and compare their per-change `jj diff` plus each series' aggregate `jj diff --from <base> --to <head>`. Confirm no intended change disappeared and nothing the base already landed came back. Merges of the base into the old series need not survive the rewrite. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the temporary workspace as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease**: before moving the exact local tracking bookmark to the verified rewritten tip, confirm that the remote-tracking bookmark still equals the recorded head SHA. Then run `jj git push --remote <verified-head-remote> --bookmark 'exact:<head-bookmark>'`; JJ compares against its last fetched value. Do not refresh that value between verification and push. If the lease rejects concurrent movement, refetch, record the new head, and redo steps 2–5 once. A second lease rejection stops. Report other push failures directly.
6. **Bring the workspace along.** Reuse the exact-head alignment gate in `setup.md` only if the workspace still represents the recorded old head, including an empty `@` immediately above it, and is safe to switch. Preserve and report any newly observed unrelated work.

At the end of the update, stop its workers and move any active session to a surviving workspace. Verify the temporary workspace's exact registered name, absolute path and run ownership; preserve a recovery bookmark for any needed unpushed result and copy and read back required evidence outside it. Inspect tracked changes, conflicts, and ignored/untracked content (not all are snapshotted). Only when the workspace is safely disposable, use `jj workspace remove <verified-workspace-name>` from the surviving workspace's absolute root. Verify both deregistration and directory disappearance. On failure or uncertainty, preserve what remains and report; do not force-delete. Use `jj workspace forget` only for unregistering while preserving files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
