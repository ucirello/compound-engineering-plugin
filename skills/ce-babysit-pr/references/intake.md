# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Textual conflicts only show overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the user-authorized target history rewrite.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh bookmarks. Read the base ref, head ref, head repository and exact head OID from the host-qualified PR. Match both repositories against the URLs from `jj git remote list`; in a fork workspace the head and base can use different remotes. If a remote is missing, use only a verified URL and an unambiguous name when configuring it with `jj git remote add`. Changes in the reported head or unavailable exact objects mean unknown overlap; never substitute the base repository's identically named branch or an old local head.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" \
  --remote "<base-remote>" --base "<baseRefName>" --head-remote "<head-remote>" \
  --head "<headRefName>" --head-oid "<headRefOid>" --pr "<N>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment does not touch the working copy or push, so it does not need push access or a clean workspace. Work from the exact base and head OIDs the overlap check verified. If the head bookmark cannot be fetched, the helper can still use an available object matching the full OID reported by the current PR; otherwise report incomplete evidence without assuming no overlap.

If a shallow workspace has no merge base for those OIDs, the helper tries once in a disposable full clone under the workspace's ignored `.tmp/`. It uses the actual configured base and head remotes, including different fork remotes, and verifies both bookmarked tips against the original pins before comparing. If either exact bookmark is unavailable or moved, the recovery source is itself shallow, or the histories still have no common base, report the exact residual and keep overlap unknown.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the workspace's ignored `.tmp/`, invoke `ce-work mode:return-to-caller <that path>` on the aligned PR head workspace, push its changes under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact tracked head bookmark from the verified head repository remote, record its full commit ID, and preserve it under a private local recovery bookmark. Verify it still matches the live PR head. A mirror in the base repository may lag.
2. **Prepare an isolated rewrite.** Follow `ce-worktree`'s detect-isolation-first and harness ownership rules. For a new run-owned workspace capture the local date once and choose `YYYYMMDD-pr-<N>` for both name and destination basename under the absolute source workspace's `.tmp/`; on collision append `-2`, `-3`, etc. and keep the selected name across retries and resumes. Preserve existing isolation names and PR/source bookmarks. In the absolute source root run `jj workspace add --colocate --name "$name" --revision "$old_head" "$absolute_destination"` and run `jj git colocation status` from the absolute destination. If native isolation is required but cannot provide verified colocation/naming, report the blocker. From the destination, duplicate the PR-only revision series onto the freshly fetched base with `jj duplicate --onto "$base"`, explicitly selecting the PR revisions and omitting integration merges from the base. Keep the original series intact. Resolve conflicts according to the PR's intent and the base's newer rules. A product or architecture disagreement reopens the verdict and ends the existing rewrite grant.
3. **Compare before pushing.** Read both ordered PR-only series with `jj log` and pair each original and rewritten change. Use `jj interdiff --from "$original" --to "$rewritten"` on each pair and `jj diff --from "$base" --to "$rewritten_head"` for the final patch. Confirm no intended change disappeared and nothing the base already landed came back. Omitted integrations of the base into the PR are expected; merges from other sources are not. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area in the isolated workspace. Name checks that could not run as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease on the last fetched OID.** Immediately before setting the verified PR bookmark to the rewritten head and pushing it with `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`, verify both its local and tracked remote tips still equal the recorded old head, and its remote has not moved. Do not fetch a different lease and push the old rewrite over it. A refusal due to remote movement means refetch, record the new starting point, and repeat the isolated rewrite and comparison once; a second refusal stops. For an uncertain push outcome, reconcile the remote before any retry. Preserve the recovery bookmarks and report a failure without discarding work.
6. **Bring the workspace along.** Only align a clean workspace still on the recorded old head (or with an empty `@` directly above it), using the verified pushed head from `references/setup.md`. Preserve any other tip, conflicts or ignored content and report the blocker.

Retire disposable run-owned isolation when the update ends and cleanup is authorized. Stop workers, leave it, and move any active harness session to the surviving workspace. Respect harness-owned lifecycle authority. Verify registration, exact absolute path and run ownership; verify integration if required, preserve recovery references, copy and read back evidence outside the target, and check for conflicts and tracked, ignored or untracked work that must survive. From the surviving absolute root run `jj workspace remove "$name"`; verify both deregistration and directory disappearance. On incomplete removal report the blocker and preserve remaining state. Keep bookmark cleanup separate. See [JJ workspace lifecycle](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
