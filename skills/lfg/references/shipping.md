# Shipping (LFG steps 9–11)

The shipping steps are the last stretch of the run: commit, push, PR, CI, and close-out. LFG's SKILL.md defines the shipping precondition (`jj git remote list` and `mode:local-only`). This file defines which handoff runs, what LFG passes into it, what it does with the result, and how the run closes out.

## Step 9 — a project-defined process may replace the default handoff

The goal is the remaining work committed, pushed, and in an open PR whose URL you hold.

The project's active instructions may name a process for that handoff: a named skill or command, a stacking tool, or documented steps. Commit or PR-title conventions do not count, because the default already honors them, and a skill directory alone is not a directive. Run the named process non-interactively with the same plan path and context below if it can operate through JJ and the active host's supported capabilities. It is done only when the verified work is pushed and you hold the URL of an open PR containing it, either one the process opened or a PR that already exists for the bookmark. If it requires a direct Git command or another agent harness, cannot run headlessly, is unavailable, or ends short of that state, stop as **blocked** naming the process. Do not fall through to the default or to step 10.

## Step 9 — what LFG passes into the default

Pass the recorded plan path from step 1 into the `ce-commit-push-pr` invocation, along with any proceeded-and-flagged `settled_decision_conflicts` entries from step 2, so the PR body can include its settled-decisions provenance line and its note that work proceeded under a flagged conflict. On a one-pass statement there is no plan and no brief: pass the statement as PR-description context instead. On the defect route there is no plan and no brief: pass the debug return's `root_cause` and `issue_of_record` as PR-description context instead, per `references/debug-return.md`, so the PR body carries the diagnosis and links or closes the ticket. Also pass step 6's `## Unapplied review findings` section, when one exists, as PR-description context to be rendered as a dedicated section verbatim. That section is the record of unapplied findings; a run that opened a PR without it has lost them. Check the plan's execution profile for whether it ships as one PR or several. When it ships as several, ask for a stack and name its layers: one per PR group, bottom to top in merge order, each with its units and, when its `Waits on:` line names a deployment that must be live first, that deploy dependency as PR-description context. `ce-commit-push-pr` picks the stack's babysit posture from land intent in this request, so the merge grant is decided here. When the user granted merging, include land intent so it hands off `posture:stack-land`. When any layer carries a deploy dependency, leave land intent out so it hands off `posture:stack-ready`, because no skill observes deployments; the close-out then lists each layer whose deployment the user must confirm before it merges. The stack handoff in step 10 then applies.

Let `ce-commit-push-pr` resolve PR presence from the verified bookmark, head repository, remote and commit using its `references/context.md`. An empty `@` may sit directly on the relevant `@-`; inspect that parent and its bookmarks before concluding there is no open PR. Repository-scoped CLI calls use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. Preserve errors as unknown; capture diagnostics under local `.tmp/` when needed. Commit and push remaining owned work to the verified target. If it prints a `New concepts:` trailer after the PR URL, record the concept names for step 11.

An existing PR keeps its body by default. Step 6's required residual record is a targeted update authorized by this pipeline: pass the verified existing PR and explicitly request applying just that dedicated section, preserving unrelated content and existing issue links; verify the section reached the PR before DONE. Factual stale-description maintenance during an authorized watch belongs to `ce-babysit-pr` and needs no additional question or standalone update flow. An optional rewrite is independent: in a pipeline skip it unless explicitly requested for application; in an interactive flow it requires its own approval. Declining or skipping an optional rewrite leaves authorized monitoring in place. A description-only draft does not authorize an edit or watch.

**When the shipping precondition selects local-only, or the defect-route publication check holds the push, skip the shipping handoff.** Commit only the files this run changed (the work source's files, review fixes, and any captured learning) using the scoped JJ commit rules in `references/review-followup.md`. Leave unrelated or excluded edits pending and name them in the report.

## Step 10 — stack handoff from step 9

If step 9's `ce-commit-push-pr` completed a stack-mode submit and handed off `ce-babysit-pr` on the **bottom open non-draft** PR with `posture:stack-ready` or `posture:stack-land`:

- Do **not** start a second bare `mode:pipeline` babysit on the current-branch URL. A second run can replace the stack-aware one with a run that watches only the current PR, or watch the wrong layer of the stack.
- Prefer the structured result already returned from that handoff when it reflects a completed pipeline stop.
- If step 9 only confirmed babysit **started**, resume or await that verified handoff. Start `ce-babysit-pr mode:pipeline <bottom-pr-url> posture:<same>` only after verifying no active watch owns that scope and monitoring is authorized. Carry the verified remote stack identity and ordered PR scope from step 9. Never treat "started" as DONE.
- Record the bottom PR URL and posture for step 11's user-facing resume line.
- Collect `{ status, fixes_applied, residuals }` and proceed to step 11.

## Step 10 — the default babysit

Use the same result/reuse rule for an existing single-PR handoff. When there is no existing owner and monitoring is authorized, invoke `ce-babysit-pr mode:pipeline <pr-url>`. It runs the bounded pipeline loop: it watches CI, repairs real (convergent) failures via `ce-debug mode:pipeline` without ever weakening, skipping, or mocking an assertion, resolves any review comments that arrived via `ce-resolve-pr-feedback mode:pipeline`, and stops when CI is decided or its budget (default 3 fix rounds) is hit. Do not reimplement CI-watching here.

Honor `babysit:off`, standing `auto_babysit: false` unless this request explicitly overrides it under the handoff rules, and the eligibility and tool-permission gates. State when monitoring was skipped or blocked; never claim CI was decided then. For an authorized watch, verify the exact head repository, bookmark, remote and commit. A clean `@` equal to the pushed head or an empty `@` directly above it is aligned. Safe clean-head alignment and starting or re-arming the authorized watch need no duplicate approval. Preserve unrelated tracked and ignored work; stop safely on dirty or conflicted state, uncertain target, denied permissions or unknown push authority. A passing check at one instant never substitutes for the authorized bounded watch.

Collect its structured result (`{ status, fixes_applied, residuals }`).

Merging is the user's unless they granted it for this run. When they did, pass the grant in the form `ce-babysit-pr` accepts: `posture:stack-land` on a managed stack, decided in step 9. A single-PR grant has no pipeline carrier today, so on that path do not merge yourself; say in the close-out that the grant could not be carried and the merge is still theirs.

## Step 10 — common result gate

Apply this check at close-out even when monitoring was skipped or the run stayed local. Keep any `needs-human` residuals returned by the babysitter unchanged, with every field they carry. On the defect route, add the `residuals` that `ce-debug`'s `fixed` return carried, also unchanged. Render the complete set under `## Needs your decision`, including each residual's quoted feedback, investigation, decision reason, options and tradeoffs, recommendation if any, and every open-thread link. A non-empty set means the run hands decisions to the user and stops without DONE. A generic count or a PR link does not count as passing the set on. Unfixable CI still belongs in the babysitter's run-report comment, never a PR-body section.

## Step 11 — close out

Everything below happens before LFG outputs `<promise>DONE</promise>`. Write the close-out, the `## Needs your decision` framing, and any progress you narrate to the user through the `ce-noslop` skill; the residual entries themselves are rendered verbatim.

### Rendering the user-runnable invocations

For the two handoffs below, default to `/ce-explain <name>` / `/ce-babysit-pr <pr-url>`. Use `$ce-explain <name>` / `$ce-babysit-pr <pr-url>` only when the active host is Codex or explicitly documents dollar-prefixed skill invocation. Render only the invocation as inline code and output one form only.

### New concepts

If step 9 recorded a `New concepts:` trailer, first echo one line per concept: `New concept introduced: <name> — run <rendered ce-explain invocation> to go deeper.`

### The open PR

If the pipeline watched an open PR to CI-decided, add one line pointing the user to the interactive watch-to-merge: `PR is moving — run <rendered ce-babysit-pr invocation> to watch it through review to merge.` When monitoring was skipped or blocked, state that outcome with the PR URL instead.

When step 9/10 used a stack handoff, render that invocation for the **bottom open non-draft** PR URL with the same `posture:stack-ready` or `posture:stack-land` token — never a bare current-branch URL that would supersede stack scope.

### The optional next-work offer

On the defect route there is no plan: make no next-work offer. A one-pass statement has no plan either: make no next-work offer. Otherwise inspect the plan recorded in step 1 for the semantic role `work-relationships`. Load `references/next-work-handoff.md` when that role exists, or when an older unmarked Product Contract appears to name the area this plan owns plus future separately planned areas and their relationships. That reference defines the cautious legacy semantic fallback, how to choose the candidate, and how the opt-in offer is worded. Do not match an exact visible heading, treat ordinary non-goals as future work, or invoke `ce-handoff` before the user explicitly accepts the offer. If neither semantic signal exists, do not load the reference and make no next-work offer.

Then output the DONE promise.
