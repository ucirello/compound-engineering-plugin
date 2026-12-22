# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Pass the local remote whose URL is the PR's base repository (the repository in the PR's URL); in a fork checkout that is often not `origin`:

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
(cd "$workspace_root" && "$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" --remote "<base-remote>" --base "<baseRefName>" --pr "<N>" --repo "<host/owner/repo>")
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads, so it does not need push access or a clean workspace. Work from the base and head OIDs the overlap check verified against the PR, not local bookmarks. The helper's disposable repository keeps fetches out of the user's workspace. For local investigation fetch the same exact refs with JJ and verify the recorded OIDs before inspecting; if they moved, start with a new observation. If the source repository or exact object is unavailable, report missing coverage rather than substituting a stale or different tip.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file in the workspace's private `.tmp/rocketclaw/ce-babysit-pr/` run storage, invoke `ce-work mode:return-to-caller <that path>` on the verified PR-head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Use setup's verified head repository, remote, bookmark and full commit ID; read the exact head branch independently of the PR mirror, which can lag. Keep the old head under a private local recovery bookmark and record the base OID and exact old PR series.
2. **Rebase in an isolated JJ workspace.** Follow `ce-worktree`: detect existing isolation first; reuse suitable verified isolation under its existing name and ownership. For new run-owned isolation capture the local creation date once and choose `YYYYMMDD-pr-<N>-intake`, using the same name for the JJ registration and destination basename under the source workspace's local `.tmp/`. Check registrations and paths, suffix collisions `-2`, `-3`, etc., and keep the selected identity on retries and resumes. Use the harness's supported colocated JJ workspace capability when applicable, without bypassing its ownership. Otherwise run `(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$old_head" "$destination")` with an absolute destination. Verify with `jj git colocation status` from the isolated workspace's absolute root and verify the registered name. An unsupported capability is a blocker. Keep PR/source bookmark names unchanged; stage the candidate on independent changes until validation so a rebase does not move the live PR bookmark. Rebase the exact PR-only series onto the recorded fresh base in that workspace, preserving commit authors; resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Use `jj log` to pair the exact old and new commit series by change ID (or recorded correspondence for independent candidate changes), review `jj diff -r <revision>` for each matched change, and read the aggregate diffs with `jj diff --from <recorded-base-of-series> --to <series-head>` for each series. Confirm no intended change disappeared and nothing the base already landed came back. Base-into-PR merge commits can intentionally disappear; prove their intended resolutions survived. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the isolated workspace as unverified; CI in the watch covers them after the push.
5. **Push with the JJ lease** on the recorded head SHA. Require the exact tracking bookmark's last-fetched OID still equals the recorded SHA and independently recheck the remote head. Move only the verified local PR bookmark to the validated candidate and run `jj git push --remote 'exact:<head-remote>' --bookmark 'exact:<head-bookmark>'`. Never refresh the lease to a different OID without redoing validation. On a concurrent-head refusal, refetch, record the new head as the starting point, and redo steps 2–5 once; a second concurrent-head refusal reports active concurrent pushes and stops. Other denials follow the normal stop path.
6. **Bring the source workspace along.** Follow setup's verified clean alignment to the pushed head only if the source still sits at or directly above the recorded old head with no unrelated work. If it is already an empty child of the pushed head, leave it. Otherwise stop and report the local state.

At update end, retire disposable run-owned isolation only under the `ce-worktree` cleanup rules. Stop workers and leave the target workspace; move any active harness session to a surviving workspace. Verify the exact registration, absolute path, ownership, and lifecycle authorization. Preserve recovery bookmarks; copy and read back required evidence outside the target. Verify integration when applicable, inspect tracked changes, conflicts and ignored/untracked files, and retain anything unrelated, still referenced or not proved disposable. From the surviving absolute workspace root use `jj workspace remove <verified-name>`, then verify deregistration and directory disappearance. On incomplete removal preserve remaining state and report the blocker; no force deletion or alternate remover.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
