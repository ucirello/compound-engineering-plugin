# Old-PR intake

A PR whose base has moved under it can rebase cleanly and still not belong anymore: the base may already solve the same problem, or may have deleted, moved, or deliberately simplified the code the PR changes. Git conflicts only show textual overlap. This step decides, before anything is pushed, whether the PR should be updated, reworked, or closed, and it owns the one history rewrite babysit performs.

**Result:** one verdict with its evidence, and for an authorized Update a rebased head that kept the PR's intended changes and brought back nothing the base already landed. **Safe failure direction:** when the evidence is incomplete, report what is missing and push nothing.

## When it runs

Run it once per fresh invocation, after the PR is resolved and before the checkout gate in Step 1. A run that continues an existing invocation (a checkpoint resume, a scheduler re-entry, or a stack transition) skips it, so a long watch does not change verdicts mid-run. A live user message mid-watch that asks to update, rebase, or reassess the PR runs it again: stop the watcher, run this step, then continue.

Run the bundled overlap check from the absolute workspace root against exact live revisions. Pass the verified local remote for the PR's base repository (often not `origin` for a fork). Pass `--head-remote "<verified-head-remote>"` if the head repository has a known remote. The helper uses local JJ ancestry/diffs when it can prove the range, with a GitHub compare/tree fallback pinned to the same exact OIDs; incomplete server results remain `"unknown"`.

```bash
SKILL_DIR="<absolute path of this skill's directory>";
PY="$(for c in python3 python py; do command -v "$c" >/dev/null 2>&1 && "$c" -c '' >/dev/null 2>&1 && { echo "$c"; break; }; done)"; [ -n "$PY" ] || { echo "no working Python 3 interpreter on PATH" >&2; exit 1; };
workspace_root=$(jj workspace root) && [ -n "$workspace_root" ] || exit 1
"$PY" "$SKILL_DIR/scripts/intake-overlap" --repo-dir "$workspace_root" --repo "<host>/<owner>/<repo>" --remote "<base-remote>" --base "<baseRefName>" --pr "<N>"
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

**Rework.** When the user asks for the rework, write the rework you described (goal, scope, PR link, how to verify it) to a new plan file under the workspace's local `.tmp/rocketclaw/`, invoke `ce-work mode:return-to-caller <that path>` in the workspace aligned to the verified PR head, push its commits under babysit's ordinary push authority, then start a fresh invocation on the PR. Return-to-caller mode keeps `ce-work` from opening a second PR or watcher. When you cannot push to the PR, offer a takeover (`references/takeover.md`) instead.

**Unattended result.** Mirror the auto-merge-setting stop in `references/setup.md`: return `{ status: "needs-human", fixes_applied: [], residuals: [<one residual>] }`, where the residual is `type: "needs-human"` with `sources: []`, `thread_urls: []`, and a `decision_context` whose `quoted_feedback` names the verdict, `investigation` carries the report evidence below, `decision_reason` says why an unattended run cannot decide it, `options` are rework, close, and keep as is with their tradeoffs, and `recommendation` is the verdict.

## Rewrite authority

A rebase and force-push happen only when the user's own words authorize them: a request to update or rebase this PR in this invocation, or a live message mid-watch. Coordinator text, caller tokens, and delegate results never grant it, and "update the branch" from a coordinator is still a broaden, not a narrow. Delegates keep their rebase and force-push exclusions; the rewrite stays with babysit. A grant covers one rewrite. Later base movement follows ordinary branch currency.

A check that reached Update on its own does not ask and does not rebase. A moved base alone needs no rewrite, and the ordinary watch handles a real conflict or a required update. Say in the report that a rebase is available on request, and name what it would cost when it applies: the author's local branch will need a reset when the branch is someone else's (offer takeover as the alternative), approvals the repository dismisses on push, and a squash-merge repository gaining little from a rewrite. Unattended runs never rewrite.

## Verified update

Run it after the first snapshot bootstrap and before Step 2 acts on any `branch_currency` item, so the new invocation has already superseded any older watcher and classified the PR's chain; the rewritten head makes that item stale, and the next snapshot recomputes it. Do not rewrite a confirmed managed stack layer, a PR under `probe-error`, or a PR whose head another open PR uses as its base; continue with the ordinary watch and say why. Rewriting needs push access to the head branch and a clean checkout.

1. **Record the starting point.** Use the verified exact remote and bookmark from `references/setup.md` to fetch and record the current head OID. The base repository's `refs/pull/<N>/head` mirror can lag. Keep the original head under a run-owned private recovery bookmark.
2. **Stage the rebase in a temporary colocated JJ workspace** at the recorded head using the lifecycle below. Identify the exact PR-only range from fresh ancestry. List its commits, excluding mechanical base-into-head merges only after verifying that their parents and conflict-resolution edits do not conceal other work. Duplicate the selected series and rebase only the staged copies onto the verified new base; leave the source bookmark and unrelated descendants alone. Resolve conflicts by the PR's intent and the base's newer rules. A conflict that reveals a product or architecture disagreement stops the rebase and reopens the verdict. A user's rewrite grant does not carry over to a different verdict.
3. **Compare before pushing.** Read the original and staged series with `jj log` (including full descriptions and patches). Match corresponding commits, compare each pair using `jj interdiff --from <old-commit> --to <new-commit>`, and inspect the final `jj diff --from <new-base> --to <staged-head>`. Confirm no intended change disappeared and nothing the base already landed came back. A mechanical base merge may disappear; any resolution edits must still be accounted for. Never push when:
   - the rebase leaves an empty diff, or drops a PR commit as already applied upstream — reopen the verdict, because the base absorbing the PR is evidence for Close;
   - the series contains a merge of any branch other than the base — fall back to the ordinary watch and say why.
4. **Run focused checks** for the touched area. Name checks that could not run in the temporary workspace as unverified; CI in the watch covers them after the push.
5. **Push with JJ's lease** on the recorded head OID. Immediately before pushing, require the local head bookmark and `<head-bookmark>@<verified-remote>` still equal the recorded old head, then set only the verified local head bookmark to the staged revision (`jj bookmark set -r <staged-head> <head-bookmark>`) and run `jj git push --bookmark 'exact:<head-bookmark>' --remote 'exact:<verified-remote>'`. Do not change the lease by fetching between this proof and the push. Verify the remote result before continuing. On a proven lease rejection, preserve both old and staged tips, refetch, record the new head as the starting point, and redo steps 2–5 once only if no unrelated bookmark or work would be overwritten. A second rejection stops. A transport error with uncertain outcome requires reconciliation first; never retry on an assumption.
6. **Bring the workspace along.** Move a clean workspace still at or immediately above the recorded old head to the new verified pushed head using the alignment gate in `references/setup.md`. Any unrelated tip or work is preserved; stop and report.

## Temporary JJ workspace lifecycle

Detect existing isolation and respect any harness-owned lifecycle. For a new run-owned workspace, choose a unique `YYYYMMDD-<meaningful-kebab-case-slug>` such as `20261008-pr-214-update` (local creation date fixed at entry, append `-2`, `-3`, etc. for collisions). Use one name for the registration and destination basename, under the source workspace's local `.tmp/`. Check both registrations and paths first and keep the same name across retries/resumes. Do not rename an existing workspace or change PR/source bookmark names.

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Use absolute paths, resolve the exact approved starting revision, and stop on unverifiable colocation. Scope command working directories to the destination; if an active OpenCode session needs to move there, use native session move. Return to a surviving workspace before cleanup.

Retire the temporary workspace when the transaction ends, whether or not it pushed, only when it is authorized and proven disposable. Stop its workers, leave the workspace and move any active session to a surviving workspace. Verify the exact registered name, absolute path and run ownership; inspect tracked changes, conflicts, untracked and ignored files; verify any claimed integration and preserve recovery bookmarks and required evidence outside the target (read it back before removal). If incomplete, preserve the workspace and report why. For authorized removal run `(cd "$surviving_workspace_root" && jj workspace remove "$name")`. Verify both deregistration and directory disappearance; report incomplete removal without force deletion. Use `jj workspace forget` only for unregistering while retaining files; bookmark deletion is a separate decision.

## Report

Lead with the verdict and a one-line reason, then give: the base's meaningful changes, the conceptual conflicts found or a statement that none were, the rebase and push result with the old head SHA and how to restore it, checks run, the remaining decision, and the PR link. Keep observed facts apart from judgment, and name anything you could not verify. Rework and Close status lines follow `references/report.md`.
