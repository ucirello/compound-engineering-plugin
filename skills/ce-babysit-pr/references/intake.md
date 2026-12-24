# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Merge conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the exact-head gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against exact fetched bookmarks. Read the live PR from its base host/repository (including `headRepository`, `headRefName`, `headRefOid`, `baseRefName`); use the named JJ remotes whose URLs match the base and head repositories respectively. In a fork checkout the base often is not `origin`. JJ fetches named branch bookmarks, so fetch the PR’s exact source branch and require it to match the host’s PR head OID. If the remote is absent or the branch is gone, use the exact host-confirmed head OID only if its complete history is already available locally (omit both `--head-remote` and `--head`); otherwise treat overlap as unknown and report the missing evidence. Never substitute another branch or a stale head.

```bash
SKILL_DIR="<absolute path of this skill's directory>"
(cd "$workspace_root" && python3 "$SKILL_DIR/scripts/intake-overlap" \
  --repo-dir "$workspace_root" --remote "$base_remote" --base "$base_bookmark" \
  --head-remote "$head_remote" --head "$head_bookmark" --head-oid "$pr_head_oid")
```

If no unique real fork point is available, distinguish incomplete history from unrelated or ambiguous history. For incomplete history, use a full JJ-backed repository with the same verified remotes and rerun against the same refs; otherwise leave overlap unknown. No age-based or guessed-ref verdict.

Assess the PR when the output's `overlap` is `true` or `"unknown"`, or when the user asked to update or rebase it or asked whether it is still worth keeping. Otherwise skip to the exact-head gate; babysit behaves as it always has. Age, commits behind, and time since last activity never trigger the assessment and never count as evidence for a verdict.

## Assess

Assessment only reads, so it does not need push access or a clean workspace. Work from the base and head OIDs the overlap check fetched, not local branches.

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
| Update | Continue to the exact-head gate. When the user's words authorize a rewrite (see Rewrite authority), the verified update runs after the first snapshot; otherwise the snapshot-driven watch handles currency as usual. | Continue quietly into the normal watch. Never rewrite. |
| Rework | Describe the smallest credible rework and stop before any watcher starts. | Return the needs-human result below before any snapshot. |
| Close | Recommend closing with the cited evidence and stop before any watcher starts. | Return the needs-human result below before any snapshot. |

Intake itself never merges the base into the PR; on a CLEAN PR that would be the unrequested base merge the snapshot reports as a defect. If the user replies "keep it" or "watch it anyway" to a Rework or Close verdict, continue to the exact-head gate for this invocation. A later fresh invocation assesses again.

**Close.** Close only with the user's explicit permission. That permission covers closing with one comment that carries the evidence and thanks the contributor (`gh pr close "<N>" --repo "<[host/]owner/repo>" --comment "<text>"`, against the PR's base repository).

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under workspace-local `.tmp/`, invoke `ce-work mode:return-to-caller <that path>` on the verified PR-head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean workspace.

1. **Record the starting point.** Fetch exactly the verified PR head bookmark from its tracking remote with `jj git fetch`, compare to the live PR head SHA, and keep that commit under a private recovery bookmark. Do not use a mirrored PR ref as the expected value for a push lease. Record the freshly fetched base OID too.
2. **Rebase the PR-only series in a run-owned workspace.** Use `ce-worktree` with the verified head as the base for the new workspace. Detect and respect existing isolation and harness ownership; for a new workspace the name and local `.tmp/` destination basename are one dated meaningful identity. Creation uses `(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$old_head" "$absolute_destination")` and verification uses `(cd "$absolute_destination" && jj git colocation status)`. Use private copies of the PR-only changes so the source bookmark and caller workspace remain unchanged until validation. Rebase onto the exact fetched base, excluding its commits and omitting base-only merges. Resolve each conflict by the PR’s intent and the base’s newer rules. A product or architectural disagreement stops the rebase and reopens the verdict; the rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Read both commit series in order with `jj log --reversed --patch`, inspect originals and their corresponding rewrites with `jj interdiff`, and compare the final tree diff against the verified new base. Ensure no intended change disappeared and nothing the base already landed came back. Base-only merges may disappear; this is expected. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks not runnable in the temporary workspace as unverified; CI in the watch covers them after the push.
5. **Push with JJ’s lease.** Reverify the exact PR tracking remote bookmark still records the old SHA and that the remote branch is still at that SHA. Only then move the exact local PR bookmark to the validated new head and run `jj git push --remote "exact:$head_remote" --bookmark "exact:$head_bookmark"`. JJ checks the remote against its last fetched state. Do not refresh the tracked OID and push an older rewrite. On remote-head movement, refetch and redo the checks, rebase, and validation once against the new head. A second concurrent update stops. Denial, an uncertain push outcome, or an unrelated local move requires reconciliation and a report rather than a retry.
6. **Bring the workspace along.** Align the caller workspace using the exact-head gate only if it is still clean and still at the recorded old head (including an empty `@` above it). Preserve and report other work or a moved position.

Retire the temporary workspace on completion or abandonment only within its cleanup authorization. Stop workers, move out of the target and adopt a surviving workspace in the harness, verify exact registered name, absolute path and run ownership, and check tracked changes, conflicts and untracked/ignored files. Preserve recovery bookmarks and copy and read back required evidence outside the target; verify a reported push remotely. Keep non-disposable contents, and never remove a still-referenced or harness-owned workspace outside its lifecycle. From the surviving absolute root run `jj workspace remove <verified-workspace-name>` and confirm both deregistration and disappearance. On partial failure keep remaining state and report it; never force-delete. Use `jj workspace forget` only for unregistering while preserving files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
