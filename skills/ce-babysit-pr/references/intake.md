# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Textual conflicts only show overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Pass the verified named remotes for the PR base and head repositories (they may differ for a fork), the exact ref names, and the advertised `headRefOid`. If the head remote is not configured, identify it by the explicit head repository metadata and use a new unused name with the host-verified URL when permitted; never pass another remote because it has the same branch name. If the head cannot be fetched, report the limitation and assess from the remote PR's exact commits/diff where available. Incomplete evidence prevents a rewrite.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" --remote "<base-remote>" --base "<baseRefName>" --pr "<N>" --head-remote "<head-remote>" --head-branch "<headRefName>" --head-oid "<headRefOid>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

If shallow history prevents finding a unique common ancestor, rerun the read-only assessment from an owned, full JJ clone of the verified base remote under the source workspace's local `.tmp/`; fetch the same head identity there. If the exact objects still cannot be proved, report missing history rather than comparing from an arbitrary ancestor.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the workspace's `.tmp/`. Verify and align the PR head as in `references/setup.md`, load `ce-work` with OpenCode's skill tool and run `mode:return-to-caller <that path>`, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: another author's local bookmark or unpublished changes may need reconciliation (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact head bookmark from the verified head remote, check it equals the live PR head OID, and keep that commit under a private local recovery bookmark. Do not use the base repository's PR mirror as a push lease.
2. **Rebase a private copy in an isolated JJ workspace** at the recorded head onto the freshly fetched base. Use the applicable `ce-worktree` isolation rules and the workspace procedure below. Run JJ from the isolated workspace's absolute root. Since the repository is shared, duplicate the exact owned PR series for the candidate (use `jj duplicate`, optionally `--onto`), and rebase only the private candidate changes, excluding ordinary base merges. Leave the original head, its descendants, and existing bookmarks untouched during preparation. Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement reopens the verdict. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Pair the old and new commit series in order with `jj log`, inspect paired patches with `jj interdiff --from <old-commit> --to <new-commit>`, and compare the old and new exact base-to-head diffs using `jj diff --from <base> --to <head>`. Confirm no intended change disappeared and nothing the base already landed came back. Ordinary merges of the base into the PR may be dropped; verify that any intended conflict resolution survived. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the isolated workspace as unverified; CI in the watch covers them after the push.
5. **Push with the recorded head as the lease.** Re-read the latest remote bookmark and live GitHub head; both must still equal the recorded OID. With the original local bookmark still at that OID and tracking the verified remote, advance only that bookmark to the validated candidate and use `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`. JJ's lease checks the remote state against the recorded remote bookmark. If the push is refused for concurrent movement, preserve the original and candidate revisions, refetch, record the new head, and redo steps 2–5 once; never retry by merely refreshing the lease. On a second race or another failure, report the actual failure and preserve recoverable state. Do not overwrite a concurrent local bookmark change.
6. **Bring the checkout along.** After verifying the new live remote head, align only a clean original workspace still at or directly above the recorded old head, using the safeguards in `references/setup.md`. Any other tip or dirty state stops alignment and is reported.

**Isolation and retirement.** Reuse suitable pre-existing isolation only under its verified existing name and lifecycle; do not delete it. For a new workspace, choose one stable `YYYYMMDD-<slug>` identity from the local creation date and PR (for example `20261008-pr-214`). Use the same name and basename under the source workspace's local `.tmp/` workspace parent; check registrations and destination collisions, add `-2`, `-3`, etc. as needed, and retain the selected identity on retries/resumes. From the source absolute root: `(cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$old_head" "$absolute_destination")`. Verify name, path, and colocation with `jj git colocation status` from the new absolute root. If the harness owns isolation, use and verify its supported colocated workspace capability or report a blocker without bypassing it.

Retire only an owned, authorized temporary workspace. Stop workers, leave it and move any active OpenCode session to a surviving workspace before removal, verify its exact registered name/path and ownership, prove any claimed integration, and keep recovery references and copies of required evidence outside it (read them back). Inspect tracked changes, conflicts, untracked and ignored content. Unpublished candidate work or outside references must be preserved or left in place. From the surviving absolute root use `jj workspace remove "$workspace_name"`; verify both deregistration and directory disappearance. On partial cleanup report what remains; never force-delete or use `jj workspace forget` to delete files (`forget` is unregister-only). Keep recovery bookmark deletion separate. See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
