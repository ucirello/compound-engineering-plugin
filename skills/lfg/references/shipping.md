# Shipping (LFG steps 9–11)

The shipping steps are the last stretch of the run: commit, push, PR, CI, and close-out. LFG's SKILL.md defines the shipping precondition (the `jj git remote list` check and `mode:local-only`) and the two invocation strings. This file defines everything else: which handoff runs, what LFG passes into it, what it does with the result, and how the run closes out.

## Step 9 — a project-defined process may replace the default handoff

The goal is the remaining work committed, pushed, and in an open PR whose URL you hold.

The project's active instructions may name a process for that handoff: a named skill or command, a stacking tool, or documented steps. Commit or PR-title conventions do not count, because the default already honors them, and a skill directory alone is not a directive. When such a process is named, run it non-interactively with the same plan path and context below instead of the default. It is done only when the work is pushed and you hold the URL of an open PR containing it, either one the process opened or a PR that already exists for the branch. If it cannot run headlessly, is unavailable, or ends short of that state, stop as **blocked** naming the process. Do not fall through to the default or to step 10.

## Step 9 — what LFG passes into the default

Pass the recorded plan path from step 1 into the `ce-commit-push-pr` invocation, along with any proceeded-and-flagged `settled_decision_conflicts` entries from step 2, so the PR body can include its settled-decisions provenance line and its note that work proceeded under a flagged conflict. On a one-pass statement there is no plan and no brief: pass the statement as PR-description context instead. On the defect route there is no plan and no brief: pass the debug return's `root_cause` and `issue_of_record` as PR-description context instead, per `references/debug-return.md`, so the PR body carries the diagnosis and links or closes the ticket. Also pass step 6's `## Unapplied review findings` section, when one exists, as PR-description context to be rendered as a dedicated section verbatim. That section is the record of unapplied findings; a run that opened a PR without it has lost them. When step 2 recorded `reported_decisions` entries, compose a `## Decisions made during implementation` section with one bullet per entry that states the choice, the alternative, and why it was rejected, and pass it as PR-description context to be rendered as a dedicated section verbatim. Check the plan's execution profile for whether it ships as one PR or several. When it ships as several, ask for a stack and name its layers: one per PR group, bottom to top in merge order, each with its units and, when its `Waits on:` line names a deployment that must be live first, that deploy dependency as PR-description context. `ce-commit-push-pr` picks the stack's babysit posture from land intent in this request, so the merge grant is decided here. When the user granted merging, include land intent so it hands off `posture:stack-land`. When any layer carries a deploy dependency, leave land intent out so it hands off `posture:stack-ready`, because no skill observes deployments; the close-out then lists each layer whose deployment the user must confirm before it merges. The stack handoff in step 10 then applies.

This commits any remaining changes, pushes the bookmark, and opens a pull request non-interactively. If it prints a `New concepts:` trailer after the PR URL, record the concept name(s) for step 11. For an existing PR, verify the head repository, bookmark, remote, and commit; use an explicit verified PR identifier or head bookmark when looking it up with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr_ref" --json number,url,state,headRefName,headRefOid,headRepository)`. Skip PR creation but still commit and push the run-owned changes. Pass the same description context to authorized PR maintenance in step 10 so the factual refresh preserves unrelated user-authored text and issue links, without a second approval or a standalone description-update invocation. If monitoring was opted out and there is no explicit authorization to apply the refresh, retain the current body and carry unapplied findings in the durable close-out. A standalone description-only request stays draft-only; an optional rewrite needs approval and declining it does not block otherwise authorized monitoring.

**Per the shipping precondition, in a local-only run do not invoke `ce-commit-push-pr` or a project-defined shipping process.** Commit the remaining run-owned files by name (the work source's files, the review fixes, and any captured learning), using the procedure below. A file that was already dirty before the run, or one the defect route's `pre_fix_scope` lists, stays uncommitted and is named in the report.

### Owned-path commits for implementation recovery, review fixes, and local shipping

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and verify the history head relevant to this work. From the absolute workspace root run `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`; compare several subjects and bodies for prefixes, casing, tense, separation, wrapping, and issue-reference placement. Follow project syntax and use compatible Go guidance for clarity and structure. With no history use explicit project/user instructions and the guide without inventing precedent. Describe the actual owned changes and their reason.

Go source guidance (illustrative, subordinate to the repository's observed pattern):

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Review `(cd "$workspace_root" && jj status)` and the exact owned diff. If there is no owned change, skip the commit. Pass only verified workspace-relative file paths to `(cd "$workspace_root" && jj commit -m "$message" -- "${owned_paths[@]}")`. Preserve unrelated edits in `@` and verify the committed revision and remaining working-copy scope before any push. If owned changes share a path with pre-existing edits, stop unless their scopes can be separated without discarding or publishing any unrelated work.

## Step 10 — stack handoff from step 9

If step 9's `ce-commit-push-pr` completed a stack-mode submit and handed off `ce-babysit-pr` on the **bottom open non-draft** PR with `posture:stack-ready` or `posture:stack-land`:

- Do **not** start a second bare `mode:pipeline` babysit on the current-branch URL. A second run can replace the stack-aware one with a run that watches only the current PR, or watch the wrong layer of the stack.
- Prefer the structured result already returned from that handoff when it reflects a completed pipeline stop.
- If step 9 only confirmed babysit **started** (or no structured result is available), verify the pushed head and active watch, then resume or re-arm the same authorized `ce-babysit-pr mode:pipeline <bottom-pr-url> posture:<same>` and wait for pipeline completion. Apply the same opt-out and clean-alignment rules as the default handoff. Never treat "started" as DONE.
- Record the bottom PR URL and posture for step 11's user-facing resume line.
- Collect `{ status, fixes_applied, residuals }` and proceed to step 11.

## Step 10 — the default babysit

Otherwise invoke `ce-babysit-pr mode:pipeline <pr-url>` on the current open PR. It runs the bounded pipeline loop: it watches CI, repairs real (convergent) failures via `ce-debug mode:pipeline` without ever weakening, skipping, or mocking an assertion, resolves any review comments that arrived via `ce-resolve-pr-feedback mode:pipeline`, and stops when CI is decided or its budget (default 3 fix rounds) is hit. This replaces LFG's former hand-rolled CI loop; do not reimplement CI-watching here.

Invoke it whenever monitoring is authorized for an open PR and step 9 did not already hand off stack babysit. Respect standing opt-outs for the relevant watch mode; `auto_babysit: false` opts out of an automatic open-ended watch, while an otherwise authorized bounded pipeline result is separate. If monitoring was opted out, report that CI was not watched. For an authorized watch, verify the exact pushed head's repository, bookmark, remote, and commit before aligning a clean JJ workspace or starting/re-arming monitoring; neither needs extra approval. An empty `@` directly above that head is already aligned. Preserve unrelated tracked and ignored work; stop on dirty or conflicted state, uncertain targets, denied permissions, or unknown push authority. A likely-clean run is not a reason to substitute a check poll: advisory checks and unhandled review comments still matter.

Collect its structured result (`{ status, fixes_applied, residuals }`).

Merging is the user's unless they granted it for this run. When they did, pass the grant in the form `ce-babysit-pr` accepts: `posture:stack-land` on a managed stack, decided in step 9. A single-PR grant has no pipeline carrier today, so on that path do not merge yourself; say in the close-out that the grant could not be carried and the merge is still theirs.

## Step 10 — common result gate

This check applies to whichever handoff produced the result. Keep the `needs-human` residuals it returned unchanged, with every field they carry. On the defect route, add the `residuals` that `ce-debug`'s `fixed` return carried, also unchanged. Before DONE, render the complete set under `## Needs your decision`, including each residual's quoted feedback, investigation, decision reason, options and tradeoffs, recommendation if any, and every open-thread link. A non-empty set means the run hands decisions to the user; it is never successful completion. A generic count or a PR link does not count as passing the set on. Unfixable CI still belongs in the babysitter's run-report comment, never a PR-body section.

## Step 11 — close out

Everything below happens before LFG outputs `<promise>DONE</promise>`. Write the close-out, the `## Needs your decision` framing, and any progress you narrate to the user through the `ce-noslop` skill; the residual entries themselves are rendered verbatim.

### Rendering the user-runnable invocations

For the two handoffs below, use OpenCode's `/ce-explain <name>` and `/ce-babysit-pr <pr-url>`. Render only the invocation as inline code.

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
