# Shipping (LFG steps 9–11)

The shipping steps are the last stretch of the run: commit, push, PR, CI, and close-out. LFG's SKILL.md defines the shipping precondition (`jj git remote list` and `mode:local-only`) and the two invocation strings. This file defines the handoffs and result gates.

## Step 9 — a project-defined process may replace the default handoff

The goal is the remaining work committed, pushed, and in an open PR whose URL you hold.

The project's active instructions may name a process for that handoff: a named skill or command, a stacking tool, or documented steps. Commit or PR-title conventions do not count, because the default already honors them, and a skill directory alone is not a directive. When such a process is named, run it non-interactively with the same plan path and context below instead of the default. It is done only when the work is pushed and you hold the URL of an open PR containing it, either one the process opened or a PR that already exists for the branch. If it cannot run headlessly, is unavailable, or ends short of that state, stop as **blocked** naming the process. Do not fall through to the default or to step 10.

## Step 9 — what LFG passes into the default

Pass the recorded plan path from step 1 into the `ce-commit-push-pr` invocation, along with any proceeded-and-flagged `settled_decision_conflicts` entries from step 2, so the PR body can include its settled-decisions provenance line and its note that work proceeded under a flagged conflict. On a one-pass statement there is no plan and no brief: pass the statement as PR-description context instead. On the defect route there is no plan and no brief: pass the debug return's `root_cause` and `issue_of_record` as PR-description context instead, per `references/debug-return.md`, so the PR body carries the diagnosis and links or closes the ticket. Also pass step 6's `## Unapplied review findings` section, when one exists, as PR-description context to be rendered as a dedicated section verbatim. That section is the record of unapplied findings; a run that opened a PR without it has lost them. When step 2 recorded `reported_decisions` entries, compose a `## Decisions made during implementation` section with one bullet per entry that states the choice, the alternative, and why it was rejected, and pass it as PR-description context to be rendered as a dedicated section verbatim. Check the plan's execution profile for whether it ships as one PR or several. When it ships as several, ask for a stack and name its layers: one per PR group, bottom to top in merge order, each with its units and, when its `Waits on:` line names a deployment that must be live first, that deploy dependency as PR-description context. `ce-commit-push-pr` picks the stack's babysit posture from land intent in this request, so the merge grant is decided here. When the user granted merging, include land intent so it hands off `posture:stack-land`. When any layer carries a deploy dependency, leave land intent out so it hands off `posture:stack-ready`, because no skill observes deployments; the close-out then lists each layer whose deployment the user must confirm before it merges. The stack handoff in step 10 then applies.

This commits any remaining owned changes, pushes the publishing bookmark, and opens a pull request in `mode:pipeline`. If it prints a `New concepts:` trailer after the PR URL, record the concept names for step 11. Resolve the verified publishing bookmark and remote explicitly; an empty `@` directly above a bookmarked `@-` can already identify the PR head. Look up that exact head in the verified GitHub repository from the absolute workspace root with `GIT_DIR=$(jj git root)` and explicit PR or head selector; do not rely on an inferred checked-out branch. Distinguish an absent PR from lookup or authentication errors.

If a PR already exists, reuse it and commit and push remaining owned changes. Pass the required pipeline sections above as a factual refresh of this run's results; preserve unrelated user-authored content and issue links. If shipping leaves the existing description alone, pass the sections and verified PR head to the authorized babysitter maintenance handoff. Verify the required record reached the PR body before reporting completion; if maintenance is unavailable, surface the missing sections and report the incomplete handoff. Do not invoke standalone description-only mode expecting an edit; it drafts unless the user explicitly asks to apply. An optional interactive rewrite requires approval, and declining it leaves any authorized monitoring on track.

**In local-only mode or with no configured remote, do not invoke `ce-commit-push-pr` or a project-defined shipping process.** Use `commit-scope.md` to commit the files this run changed (the work source, review fixes, and any captured learning), naming unrelated changes left out. Skip pushing, PR creation and monitoring entirely.

## Step 10 — stack handoff from step 9

If step 9's `ce-commit-push-pr` completed a stack-mode submit and handed off `ce-babysit-pr` on the **bottom open non-draft** PR with `posture:stack-ready` or `posture:stack-land`:

- Do **not** start a second bare `mode:pipeline` babysit on the current-branch URL. A second run can replace the stack-aware one with a run that watches only the current PR, or watch the wrong layer of the stack.
- Prefer the structured result already returned from that handoff when it reflects a completed pipeline stop.
- If step 9 only confirmed babysit **started** (or no structured result is available), resume or join the existing run using the returned receipt if supported. When no active run can be resumed, invoke `ce-babysit-pr mode:pipeline <bottom-pr-url> posture:<same>` and wait for its pipeline completion. Never treat "started" as DONE or start a competing watch.
- Record the bottom PR URL and posture for step 11's user-facing resume line.
- Collect `{ status, fixes_applied, residuals }` and proceed to step 11.

## Step 10 — the default babysit

Otherwise invoke `ce-babysit-pr mode:pipeline <pr-url>` on the current open PR. It runs the bounded pipeline loop: it watches CI, repairs real (convergent) failures via `ce-debug mode:pipeline` without ever weakening, skipping, or mocking an assertion, resolves any review comments that arrived via `ce-resolve-pr-feedback mode:pipeline`, and stops when CI is decided or its budget (default 3 fix rounds) is hit. This replaces LFG's former hand-rolled CI loop; do not reimplement CI-watching here.

Use the bounded handoff whenever an eligible open PR exists and step 9 has not already handed off that scope. Respect explicit or standing opt-outs that cover this watch and do not monitor draft-only work; report when CI was not decided. `auto_babysit: false` alone opts out of the automatic open-ended watch, not the bounded CI verification authorized by LFG. Aligning a clean workspace to the exact verified pushed head and starting or re-arming this authorized watch need no second approval. Verify the head repository, bookmark, remote and commit; an empty `@` directly above that head is already aligned. Preserve unrelated tracked and ignored work and use the safe stop path for dirty/conflicted state, unclear targets, denied permissions, or unknown push authority. A green snapshot never substitutes for the bounded handoff while advisory checks or feedback remain outstanding.

Collect its structured result (`{ status, fixes_applied, residuals }`). A missing result, incomplete coverage, or an exhausted budget with unresolved CI is a stop, not a CI-decided success.

Merging is the user's unless they granted it for this run. When they did, pass the grant in the form `ce-babysit-pr` accepts: `posture:stack-land` on a managed stack, decided in step 9. A single-PR grant has no pipeline carrier today, so on that path do not merge yourself; say in the close-out that the grant could not be carried and the merge is still theirs.

## Step 10 — common result gate

This check applies to whichever handoff produced the result. Keep the `needs-human` residuals it returned unchanged, with every field they carry. On the defect route, add the `residuals` that `ce-debug`'s `fixed` return carried, also unchanged. Before DONE, render the complete set under `## Needs your decision`, including each residual's quoted feedback, investigation, decision reason, options and tradeoffs, recommendation if any, and every open-thread link. A non-empty set means the run hands decisions to the user; it is never successful completion. A generic count or a PR link does not count as passing the set on. Unfixable CI still belongs in the babysitter's run-report comment, never a PR-body section.

## Step 11 — close out

Everything below happens before LFG outputs `<promise>DONE</promise>`. Write the close-out, the `## Needs your decision` framing, and any progress you narrate to the user through the `ce-noslop` skill; the residual entries themselves are rendered verbatim.

### Rendering the user-runnable invocations

Use the OpenCode invocations `/ce-explain <name>` and `/ce-babysit-pr <pr-url>`. Render the invocation as inline code.

### New concepts

If step 9 recorded a `New concepts:` trailer, first echo one line per concept: `New concept introduced: <name> — run <rendered ce-explain invocation> to go deeper.`

### The open PR

If an open PR exists, add one line pointing the user to the interactive watch-to-merge (pipeline mode stopped at "CI decided," not "merged"): `PR is moving — run <rendered ce-babysit-pr invocation> to watch it through review to merge.`

When step 9/10 used a stack handoff, render that invocation for the **bottom open non-draft** PR URL with the same `posture:stack-ready` or `posture:stack-land` token — never a bare current-branch URL that would supersede stack scope.

### Reported decisions without a PR

When the run ends with no PR, list in the close-out each `reported_decisions` entry step 2 recorded, with its choice, the alternative, and the reason it was rejected.

### The optional next-work offer

On the defect route there is no plan: make no next-work offer. A one-pass statement has no plan either: make no next-work offer. Otherwise inspect the plan recorded in step 1 for the semantic role `work-relationships`. Load `references/next-work-handoff.md` when that role exists, or when an older unmarked Product Contract appears to name the area this plan owns plus future separately planned areas and their relationships. That reference defines the cautious legacy semantic fallback, how to choose the candidate, and how the opt-in offer is worded. Do not match an exact visible heading, treat ordinary non-goals as future work, or invoke `ce-handoff` before the user explicitly accepts the offer. If neither semantic signal exists, do not load the reference and make no next-work offer.

Then output the DONE promise.
