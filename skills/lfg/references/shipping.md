# Shipping (LFG steps 9–11)

The shipping steps are the last stretch of the run: commit, push, PR, CI, and close-out. LFG's SKILL.md defines the shipping precondition (the `jj git remote list` check and `mode:local-only`) and the two invocation strings. This file defines everything else: which handoff runs, what LFG passes into it, what it does with the result, and how the run closes out.

## Step 9 — a project-defined process may replace the default handoff

The goal is the remaining work committed, pushed, and in an open PR whose URL you hold.

The project's active instructions may name a process for that handoff: a named skill or command, a stacking tool, or documented steps. Commit or PR-title conventions do not count, because the default already honors them, and a skill directory alone is not a directive. When such a process is named, run it non-interactively with the same plan path and context below instead of the default. It is done only when the work is pushed and you hold the URL of an open PR containing it, either one the process opened or a PR that already exists for the branch. If it cannot run headlessly, is unavailable, or ends short of that state, stop as **blocked** naming the process. Do not fall through to the default or to step 10.

## Step 9 — what LFG passes into the default

Pass the recorded plan path from step 1 into the `ce-commit-push-pr` invocation, along with any proceeded-and-flagged `settled_decision_conflicts` entries from step 2, so the PR body can include its settled-decisions provenance line and its note that work proceeded under a flagged conflict. On a one-pass statement there is no plan and no brief: pass the statement as PR-description context instead. On the defect route there is no plan and no brief: pass the debug return's `root_cause` and `issue_of_record` as PR-description context instead, per `references/debug-return.md`, so the PR body carries the diagnosis and links or closes the ticket. Also pass step 6's `## Unapplied review findings` section, when one exists, as PR-description context to be rendered as a dedicated section verbatim. That section is the record of unapplied findings; a run that opened a PR without it has lost them. When step 2 recorded `reported_decisions` entries, compose a `## Decisions made during implementation` section with one bullet per entry that states the choice, the alternative, and why it was rejected, and pass it as PR-description context to be rendered as a dedicated section verbatim. Check the plan's execution profile for whether it ships as one PR or several. When it ships as several, ask for a stack and name its layers: one per PR group, bottom to top in merge order, each with its units and, when its `Waits on:` line names a deployment that must be live first, that deploy dependency as PR-description context. `ce-commit-push-pr` picks the stack's babysit posture from land intent in this request, so the merge grant is decided here. When the user granted merging, include land intent so it hands off `posture:stack-land`. When any layer carries a deploy dependency, leave land intent out so it hands off `posture:stack-ready`, because no skill observes deployments; the close-out then lists each layer whose deployment the user must confirm before it merges. The stack handoff in step 10 then applies.

This commits the remaining run-owned changes, pushes the verified feature bookmark, and opens a pull request in `mode:pipeline`. If it prints a `New concepts:` trailer after the PR URL, record the concept name(s) for step 11. If a PR already exists, skip creation but still commit and push the run-owned changes. Resolve it against the verified remote repository and head bookmark, not a presumed current branch: `@` may be empty and the bookmark may be on `@-`. For a repository-scoped lookup, run from the absolute target workspace root, for example `(cd "$workspace_root" && git_dir=$(jj git root) && GIT_DIR="$git_dir" gh pr view "$verified_pr" --json number,url,state,headRefName,headRefOid,headRepository)`.

For every published PR with facts to carry forward, prepare verified description-refresh context for the authorized `ce-babysit-pr` handoff. Key each entry by the base host/repository and PR number, head repository, bookmark, JJ remote, and full pushed commit OID. For a stack, include the verified remote stack number and a separate entry for each relevant layer, containing only the required step 6 record and other verified publication, implementation, or verification facts that apply to that layer. Preserve each entry's original pushed OID across resumes; if a head has advanced, let babysit's freshness checkpoint revalidate the facts against the new head. Never relabel stale context with a new OID or reuse a layer's record on a different PR.

Babysit applies any needed factual refresh at its freshness checkpoint, even if it makes no further push. Let it preserve unrelated user-authored content and existing issue links without a preview, another approval, or a standalone description-update invocation. If an opt-out or blocker prevents the handoff, carry the required record through a targeted update only when the user or active workflow authorizes applying it; otherwise report the unapplied record and the blocker. An optional rewrite outside this maintenance still requires separate approval: never bundle it with clean-head alignment, monitoring, or the factual refresh. Declining it keeps the current description and does not block otherwise authorized monitoring. A description-only request stays draft-only.

**When the shipping precondition makes the run local-only, do NOT invoke `ce-commit-push-pr` or a project-defined shipping process.** Use [Local commits](review-followup.md#local-commits) for remaining changes owned by this run (the work source's changes, review fixes, and captured learning). Preserve pre-existing edits and paths excluded by the defect route's `pre_fix_scope`; name those in the report. Skip push and PR creation entirely.

## Step 10 — stack handoff from step 9

If step 9's `ce-commit-push-pr` completed a stack-mode submit and handed off `ce-babysit-pr` on the **bottom open non-draft** PR with `posture:stack-ready` or `posture:stack-land`:

- Carry the verified per-layer entries through the publisher's initial stack handoff and retain them with the returned PR identities and posture for any LFG resume.
- Do **not** start a second bare `mode:pipeline` babysit on the current-branch URL. A second run can replace the stack-aware one with a run that watches only the current PR, or watch the wrong layer of the stack.
- Prefer the structured result already returned from that handoff when it reflects a completed pipeline stop.
- If step 9 only confirmed babysit **started** (or no structured result is available), re-invoke `ce-babysit-pr mode:pipeline <bottom-pr-url> posture:<same>` when still authorized, passing the same verified, per-layer description-refresh context. Wait for pipeline completion; never treat "started" as DONE.
- Record the bottom PR URL and posture for step 11's user-facing resume line.
- Collect `{ status, fixes_applied, residuals }` and proceed to step 11.

## Step 10 — the default babysit

Otherwise invoke `ce-babysit-pr mode:pipeline <pr-url>` on the current open PR with its verified description-refresh entry. It runs the bounded pipeline loop: it watches CI, repairs real (convergent) failures via `ce-debug mode:pipeline` without ever weakening, skipping, or mocking an assertion, resolves any review comments that arrived via `ce-resolve-pr-feedback mode:pipeline`, and stops when CI is decided or its budget (default 3 fix rounds) is hit. This replaces LFG's former hand-rolled CI loop; do not reimplement CI-watching here.

Invoke it whenever an open PR exists and step 9 did not already hand off stack babysit, subject to watch-mode boundaries and any standing opt-out that covers the bounded loop. The setting `auto_babysit: false` opts out of the open-ended watch handed off after a PR is opened; it does not by itself opt out of LFG's bounded loop. A run whose CI looks likely-clean is not a reason to skip babysit and poll `gh pr checks` yourself. Green CI at one instant is not this step's goal: babysit also resolves review comments across the PR's life, so a passing check while advisory checks (e.g. Bugbot) are still pending or comments are unhandled is not "done" and never substitutes for the invocation.

For either handoff, verifying and aligning a clean workspace to the exact pushed PR head, and starting or re-arming authorized monitoring, require no extra approval. Verify the head repository, bookmark, remote, and commit; an empty `@` directly above that head is already aligned. Preserve unrelated tracked and ignored work. Dirty or conflicted state, an uncertain target, unknown push authority, or denied permission takes the safe stop/decision path; do not reset, discard, or guess. Report any monitoring opt-out or blocked handoff without claiming CI was decided.

Collect its structured result (`{ status, fixes_applied, residuals }`).

Merging is the user's unless they granted it for this run. When they did, pass the grant in the form `ce-babysit-pr` accepts: `posture:stack-land` on a managed stack, decided in step 9. A single-PR grant has no pipeline carrier today, so on that path do not merge yourself; say in the close-out that the grant could not be carried and the merge is still theirs.

## Step 10 — common result gate

This check applies to whichever handoff produced the result. Keep the `needs-human` residuals it returned unchanged, with every field they carry. On the defect route, add the `residuals` that `ce-debug`'s `fixed` return carried, also unchanged. Before DONE, render the complete set under `## Needs your decision`, including each residual's quoted feedback, investigation, decision reason, options and tradeoffs, recommendation if any, and every open-thread link. A non-empty set means the run hands decisions to the user; it is never successful completion. A generic count or a PR link does not count as passing the set on. Unfixable CI still belongs in the babysitter's run-report comment, never a PR-body section.

## Step 11 — close out

Everything below happens before LFG outputs `<promise>DONE</promise>`. Write the close-out, the `## Needs your decision` framing, and any progress you narrate to the user through the `ce-noslop` skill; the residual entries themselves are rendered verbatim.

### Rendering the user-runnable invocations

For the two handoffs below, default to `/ce-explain <name>` / `/ce-babysit-pr <pr-url>`. Use `$ce-explain <name>` / `$ce-babysit-pr <pr-url>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

### New concepts

If step 9 recorded a `New concepts:` trailer, first echo one line per concept: `New concept introduced: <name> — run <rendered ce-explain invocation> to go deeper.`

### The open PR

If an open PR exists and the user has not opted out of that handoff, add one line pointing them to interactive watch-to-merge (pipeline mode does not ordinarily merge): `PR is moving — run <rendered ce-babysit-pr invocation> to watch it through review to merge.`

When step 9/10 used a stack handoff, render that invocation for the **bottom open non-draft** PR URL with the same `posture:stack-ready` or `posture:stack-land` token — never a bare current-branch URL that would supersede stack scope.

### Reported decisions without a PR

When the run ends with no PR, list in the close-out each `reported_decisions` entry step 2 recorded, with its choice, the alternative, and the reason it was rejected.

### The optional next-work offer

On the defect route there is no plan: make no next-work offer. A one-pass statement has no plan either: make no next-work offer. Otherwise inspect the plan recorded in step 1 for the semantic role `work-relationships`. Load `references/next-work-handoff.md` when that role exists, or when an older unmarked Product Contract appears to name the area this plan owns plus future separately planned areas and their relationships. That reference defines the cautious legacy semantic fallback, how to choose the candidate, and how the opt-in offer is worded. Do not match an exact visible heading, treat ordinary non-goals as future work, or invoke `ce-handoff` before the user explicitly accepts the offer. If neither semantic signal exists, do not load the reference and make no next-work offer.

Then output the DONE promise.
