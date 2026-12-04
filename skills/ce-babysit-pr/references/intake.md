# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Merge conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check against fresh refs. Resolve the base repository from the PR URL and the head repository, bookmark and expected head OID from the explicit PR read. Use JJ remotes verified against those repositories, including for a fork. If a verified fork has no matching remote and local repository permissions allow it, add a uniquely named remote to its verified clone URL with `jj git remote add <new-name> <verified-url>` from the target workspace root. Preserve existing remotes and do not infer push access from fetch access. JJ fetches branch bookmarks; it does not import `refs/pull/<N>/head` as a bookmark. Require the fetched head branch's OID to equal the explicit PR's head SHA. Refresh the PR read if its head moved during fetch. If an exact head is unavailable, report the missing evidence and use the `"unknown"` assessment path; a similarly named branch is not a substitute.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" \
  --remote "<base-remote>" --base "<baseRefName>" --head-remote "<head-remote>" \
  --head "<headRefName>" --expected-head "<headRefOid>" --pr "<N>"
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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the target workspace's ignored `.tmp/rocketclaw/ce-babysit-pr/`, invoke `ce-work mode:return-to-caller <that path>` on the PR head workspace, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Fetch the exact bookmark from the verified head repository, compare its SHA to the current PR head, and keep the recorded commit under a private local recovery bookmark. Do not use the base repository's potentially lagging `refs/pull/<N>/head` mirror as a push lease.
2. **Replay in a temporary JJ workspace.** Use the `ce-worktree` lifecycle to establish a clean isolated workspace. Detect existing isolation first and respect its ownership and lifecycle; reuse it under its registered name if compatible, without renaming or recreating it. If creating a workspace, capture the local date once and choose `YYYYMMDD-<meaningful-kebab-case-slug>` (e.g. `20261008-pr-214`), normalizing any supplied name without double-prefixing. Match the workspace name and the absolute destination basename under the source workspace's ignored `.tmp/`; check registrations and directories for collisions and use `-2`, `-3`, etc. if needed. Reuse the selected name across retries and resumes. From the source root, run `(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$recorded_head" "$destination")`; verify `jj git colocation status` from the destination's absolute root. Adopt it through the host's supported session lifecycle if needed; stop on incompatible naming or colocation, denial, or uncertain ownership. See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).
   - From the isolated workspace's root, identify the exact old PR series and its ancestry relative to the fresh base. Replay its non-merge commits in order, starting at the verified fresh base, using `jj duplicate -r <old-oid> --onto <previous-new-oid>` to retain descriptions and authors and leave original revisions untouched. Drop only base-into-PR merges, checking that any changes unique to them are preserved. Resolve each conflict by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the replay and reopens the verdict; the old rewrite grant does not cover a different verdict.
3. **Compare before pushing.** Pair every old and replayed revision; inspect each with `jj interdiff --from <old-oid> --to <new-oid>` and read the final `jj diff --from <fresh-base-oid> --to <rewritten-head-oid>`. Confirm no intended change disappeared and nothing the base already landed came back. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area from an empty child of the replayed head in the temporary workspace. Name checks that could not run as unverified; CI in the watch covers them after the push.
5. **Push with JJ's remote bookmark safety check.** Re-read the exact remote head and PR; require that the JJ remote bookmark and remote evidence still equal the recorded SHA, the PR is open, and the local bookmark is still the intended bookmark tracking that remote. Move only that bookmark from its recorded target to the validated replay head using `jj bookmark move --from <recorded-head-oid> --to <validated-head-oid> 'exact:"<head-bookmark>"'`, then `jj git push --remote 'exact:"<head-remote>"' --bookmark 'exact:"<head-bookmark>"'`. Verify the remote update. If the remote moved, refetch, safely reconcile the exact local bookmark and recovery refs, record the new head as the starting point, and redo steps 2–5 once. Stop on a second race, uncertain or conflicting state, or another rejection; keep recovery bookmarks and report the exact observed state. Never disable the safety check.
6. **Bring the workspace along.** Follow the verified clean-head alignment in `references/setup.md`, switching only if the workspace is still clean and aligned to the recorded old head. If another tip or unrelated local work is present, preserve it and report the blocker.

Retire the run-owned temporary workspace after success or failure only when cleanup is authorized and safe. Stop workers and leave the target workspace; move any active harness session to a surviving workspace. Verify registered name, absolute path and run ownership; verify the pushed head when applicable and preserve recovery bookmarks plus any needed evidence outside the workspace, reading it back. Inspect tracked changes, conflicts, ignored and untracked files; ignored and untracked files are not protected by a JJ snapshot. Keep ambiguous, referenced, or non-disposable state and follow the host lifecycle for host-owned isolation. From a surviving absolute workspace root run `jj workspace remove <verified-workspace-name>`, then verify both deregistration and directory disappearance. On failure retain the remaining state and report it; do not force-delete. `jj workspace forget` is only for unregistering while preserving files.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
