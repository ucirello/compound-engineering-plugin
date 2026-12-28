# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

With the workspace scope in `references/setup.md`, read the exact live base branch OID from the PR's base repository and the exact PR head OID from the PR endpoint. Confirm their host/repository/ref identities. Use `jj --ignore-working-copy --config git.abandon-unreachable-commits=false git fetch --remote <verified-remote> --branch <exact-bookmark>` for the exact base and, if necessary, head branches (which may be on different remotes). Confirm that the fetched objects match the recorded OIDs; a moved or missing source branch does not authorize substituting its tip for the PR commit. Use the original exact PR object if already present. Treat unavailable objects, incomplete ancestry, or inconsistent reads as unknown overlap and report the specific cause.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" --base-oid "$base_oid" --head-oid "$pr_head_oid"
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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file in workspace-local `.tmp/rocketclaw/ce-babysit-pr/`, invoke `ce-work mode:return-to-caller <that path>` on the PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact verified head bookmark from its tracking remote and independently read its head-repository branch OID. Require agreement with the PR head, and retain that commit under a private local recovery bookmark.
2. **Rebase in a run-owned colocated JJ workspace.** Detect existing isolation and respect harness ownership. From the absolute source root use `jj workspace add --colocate --name "$name" --revision "$old_head" "$destination"` under local `.tmp/rocketclaw/ce-babysit-pr/`, and verify `jj git colocation status` from the destination's absolute root. Use the same `YYYYMMDD-pr-<number>-update` name and basename, adding `-2`, `-3`, etc. for registration or path collisions and preserving the choice on retries. Create a separate candidate series so the published bookmark and another workspace's history are not rewritten during validation. Rebase only the exact recorded PR series onto the fresh base; resolve conflicts by PR intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict; a rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Use `jj log` and per-commit `jj diff` on both exact series, mapping each original commit to its candidate, and compare the aggregate diffs from each respective base. Confirm no intended change disappeared and nothing the base already landed came back. Dropping merges of the base into the PR is expected. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the temporary worktree as unverified; CI in the watch covers them after the push.
5. **Push with JJ's tracked-bookmark lease.** Require the exact remote-tracking bookmark and independent remote read to still equal the recorded SHA. Move only the verified local head bookmark from the old OID to the validated candidate and use `jj git push --remote <verified-head-remote> --bookmark <verified-head-bookmark>` with JJ's expected remote state check. Never refresh the tracking lease to bypass a rejection. If the ref moved, reconcile the local candidate/bookmark, record the new exact head, and redo steps 2–5 once; a second race stops. Permission denial, unknown outcomes, and unrelated divergence stop for reconciliation.
6. **Bring the workspace along.** Verify the actual remote and PR head and apply the clean alignment gate in `references/setup.md`, only if the previous local state is still the recorded old head or an empty `@` directly above it. Any unrelated work stops alignment.

Retire only the run-owned temporary workspace. Stop its workers, move any session back to the surviving absolute root, verify the exact registered name/path and ownership, preserve recovery refs and copy/read back required evidence outside the target. Verify published integration when applicable and inspect tracked changes, conflicts, ignored and untracked files. With cleanup authority and no unresolved work, run `jj workspace remove <verified-name>` from the surviving root; verify both deregistration and directory disappearance. On incomplete cleanup preserve what remains and report it. Use `jj workspace forget` only to unregister while retaining files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
