# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Merge conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs on the target.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Verify the configured base and head remotes against their distinct GitHub repository identities and read the exact head ref name and full PR head OID. A fork's base remote is often not `origin`. If an exact fetch is unavailable or the head disagrees, treat the overlap as unknown; assess from verified PR/base evidence if available, otherwise report the gap:

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "<absolute workspace root>" \
  --remote "<base-remote>" --base "<baseRefName>" \
  --head-remote "<head-remote>" --head "<headRefName>" --head-oid "<headRefOid>" --pr "<N>"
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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under workspace-local `.tmp`, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Verify the head repository, tracking remote, bookmark and full head OID as in `references/setup.md`. Fetch the exact base bookmark and validate the base OID against a fresh host observation. Keep the recorded old head under a private local recovery bookmark and record the JJ operation and full old and new base OIDs. The base repository's `refs/pull/<N>/head` mirror can lag and is not the push precondition.
2. **Stage the replay in an owned colocated JJ workspace.** Follow `ce-worktree` and the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Reuse verified existing isolation under its current name if it is suitable; otherwise choose a stable `YYYYMMDD-<meaningful-slug>` name (capture the creation date once; append `-2`, `-3`, etc. on registration or path collisions). Use it as both workspace name and basename under workspace-local `.tmp`. Create from the absolute source root with `jj workspace add --colocate --name "$name" --revision "$old_head" "$absolute_destination"` and verify `jj git colocation status` from the destination's absolute root. Preserve the original changes and bookmarks: in the disposable workspace, replay the exact old PR series onto the captured base with `jj duplicate --onto "$new_base" <verified-series>`; do not rebase shared originals. For a base-only merge, exclude the redundant merge only after confirming it carries no unique intended edits; otherwise preserve and verify them or stop. Resolve mechanical conflicts only in the staged series. A conflict that reveals a product or architecture disagreement reopens the verdict; the rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Map each captured old commit to its staged counterpart by intent, full description, and `jj diff -r <oid>`/`jj interdiff --from <old-oid> --to <staged-oid>`. Review the complete exact old-base-to-old-head and new-base-to-new-head diffs with `jj diff --from <base-oid> --to <head-oid>`; an aggregate interdiff may supplement, but cannot replace, matching changes individually. Confirm no intended change disappeared and nothing the base already landed came back. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** in the staged workspace. Name checks that could not run as unverified; CI in the watch covers them after the push.
5. **Push with JJ's expected-remote check.** Verify again that the host head and base are unchanged and that the exact tracked head bookmark's last fetched OID is the recorded old head. Require that the local bookmark is still at the old OID and unconflicted before advancing it to the validated rewrite. Push only `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"` with that proven tracking state; pin the validated operation containing both bookmark values with `--at-operation <verified-operation-id>` if a concurrent local fetch could replace the expected remote OID. If the expected OID cannot be bound to the push, stop. On conclusive remote head movement, re-assess authorization and dependencies, refetch and redo the validation from the new head once; never merely refresh the tracking state and resend the same rewrite. For any ambiguous result reconcile the exact refs before retrying; a second refusal or an authority/protection failure stops.
6. **Bring the workspace along.** After fresh host/local evidence proves the push landed at the exact new head, align the user workspace only if still clean and aligned to the recorded old head, including an empty `@` directly above it. Preserve any other tip and report it. Resume eligible monitoring with the same invocation budget without asking again.

When the update ends, retire only the authorized run-owned disposable workspace. Stop its workers, move the active session and shell to a surviving root, and verify the registered name, path, and ownership. Prove integration when pushed or record why the unpushed attempt is disposable; keep old/new recovery bookmarks and copy/read back required evidence outside the disposable workspace. Inspect conflicts, pending changes, and ignored/untracked files because the removal snapshot does not protect ignored/untracked data. From the surviving absolute root run `jj workspace remove "$name"` and verify both deregistration and directory disappearance. On incomplete cleanup report the blocker and retain remaining state. Use `jj workspace forget` only for unregistering while retaining files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
