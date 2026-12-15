# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against the exact fresh base branch and `refs/pull/<N>/head` mirror in the PR's base repository (often not `origin` for a fork checkout). With the setup preamble, read the full OIDs through the host-qualified exact ref API (`gh api --hostname <host> repos/<owner>/<repo>/git/ref/heads/<encoded-base>` and `.../git/ref/pull/<N>/head`; use `.object.sha`). Fetch the base bookmark and the actual head branch with `jj git fetch --remote "exact:<verified-remote>" --branch "exact:<branch>" --config git.abandon-unreachable-commits=false`. These fetches supply objects; keep using the captured OIDs, never a substitute bookmark tip. If the mirror commit is already available locally it remains valid input even if the contributor's branch has advanced. If either exact ref or its commit/history cannot be read, report `overlap: "unknown"` with the missing evidence and assess conservatively.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$(jj workspace root)" --base-oid "<fresh-base-oid>" --head-oid "<fresh-PR-mirror-oid>"
```

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the checkout gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment needs neither push access nor a clean workspace. Work from the exact observed base and mirror OIDs. If shallow history prevents proving the merge-base, repeat using an available full-history checkout of the same repository or a fresh, full JJ clone in workspace-local `.tmp/`; never switch to a different comparison tip. If the exact objects still cannot be loaded, keep the result unknown and report the missing evidence.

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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan under the workspace-local run state directory, invoke `ce-work mode:return-to-caller <that path>` on the verified PR head, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact tracked bookmark from the verified head repository and record its fresh OID (the base repository's `refs/pull/<N>/head` mirror can lag). Keep the starting commit under a private local recovery bookmark, never published.
2. **Rebase in isolation** at the recorded head onto the freshly fetched base. Reuse verified existing isolation if safe; otherwise use `ce-worktree`'s supported colocated JJ workspace path. Select one `YYYYMMDD-<meaningful-slug>` name and identical basename under the source root's `.tmp/`; capture the date once, normalize any supplied name without a second prefix, append `-2`, `-3`, etc. after checking registrations and destinations, and retain the selection on retry/resume. For native creation from the absolute source root use `jj workspace add --colocate --name "$name" --revision "$recorded_head" "$absolute_destination"` and verify `jj git colocation status` from the new root. Preserve existing isolation names and honor the supported harness lifecycle; unsupported naming or colocation is a blocker. Prepare and rebase a private candidate series (e.g. `jj duplicate` before `jj rebase`) so the original head, other workspace and published bookmark stay intact during verification. Do not pull unrelated descendants into the operation. Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict; the rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Use `jj log` on the exact old and new PR series (exclude each series' corresponding base ancestry), match old commits to candidates by provenance, and compare each matched patch with `jj diff -r <commit>` and the final changes with `jj diff --from <base> --to <head>`. Confirm no intended change disappeared and nothing the base already landed came back. Dropped merges of the base itself are expected. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in isolation as unverified; CI in the watch covers them after the push.
5. **Push with JJ's tracked-bookmark lease.** Verify again that the remote branch and the recorded JJ remote-tracking bookmark both equal the old head, and that the local target bookmark has not moved. Move only that bookmark with `jj bookmark set "$head_bookmark" --revision "$validated_oid"`, then `jj git push --remote "$head_remote" --bookmark "exact:$head_bookmark"`. Do not refresh the tracked expectation to a different OID and push the old candidate. If the lease is refused due to head movement, refetch, reconcile the local candidate and target without discarding unrelated work, record the new starting point and redo steps 2–5 once. A second race stops; permission denial or an ambiguous outcome stops and reports the evidence immediately. Retain the recovery bookmark.
6. **Bring the workspace along.** Re-verify the remote push and align cleanly using setup's gate, only if the other workspace remains at the recorded old head or its empty child and still safe to align. Any unrelated tip or changes stop alignment and are reported.

Retire only the authorized run-owned temporary workspace, on success or failure. Stop its workers and move the active session to a surviving workspace first. Verify the exact registered name, absolute path, ownership and integration when required; inspect tracked, conflicted, ignored and untracked content. Preserve recovery references, relocate required evidence outside the workspace and read it back. From the survivor run `jj workspace remove <verified-name>` and verify both deregistration and directory disappearance; on failure retain remaining state and report. Never delete unrelated or ambiguously owned files; use `jj workspace forget` only for unregistering while preserving files. Handle bookmarks separately and preserve recovery bookmarks.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
