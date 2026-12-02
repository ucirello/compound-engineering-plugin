# ce-debug — return-to-caller mode (non-interactive, caller owns the steps after the fix)

Loaded when `ce-debug` is invoked with `mode:return-to-caller` by an orchestrator such as `lfg` on its defect route. The caller asked for the bug fixed and owns everything after the fix: simplify, review, compound, commit of anything further, push, PR, and CI. This skill investigates, fixes, verifies, commits on a feature branch, and returns a structured result. It never pushes and never asks.

This is not `mode:pipeline`. Pipeline mode serves the babysitter on a PR branch it already owns: it is seeded with failing jobs, pushes its own commit, and skips review because the babysitter scopes review. Here nothing is pushed and the caller reviews.

## What stays the same

Phases 0 through 3 run as the body defines them, with the investigation rigor unchanged: the causal-chain gate, reproduction, the escalation table, the test-first fix sequence in `references/fix.md`, and the issue-of-record rule. Follow Phase 3's **Workspace and bookmark** rule and the linked workspace lifecycle. On the default bookmark, unbookmarked, or ambiguous, establish a separate feature workspace before the first edit. `/lfg fix this bug` invoked at the default bookmark must not advance it. Keep the pre-fix scope record and fix-owned file list because the caller ships only what the user offered.

## What changes

- **Phase 0:** if an issue fetch fails, continue with the input you have and record the gap in the return. Never ask the user to paste content.
- **Phase 2 gate:** there is no fix-choice question. The caller's invocation authorized the fix, so proceed to Phase 3 with a **convergent** fix only. A **divergent** fix, one that would reverse a deliberate contract, behavior, or product decision, including a "failing" test that asserts intended behavior, is deferred as `needs-human` with a `decision_context`, never applied. When Phase 1's tracker and PR-history search finds an open PR or other fix in flight for this same bug, on a branch other than the one you are fixing, apply nothing and return `diagnosed-no-fix` with its link in `summary`; a second fix would only duplicate it. Never route to `ce-brainstorm`; a design problem is a `needs-human` residual. When reproduction cannot run in this environment, continue on the best evidence in reach; if the causal chain still has a gap, return `needs-human` naming what reproduction requires and what was tried.
- **Phase 3:** apply the fix in the verified feature workspace, verify it as `references/fix.md` defines (red then green when feasible; otherwise record the allowed characterization), and use `jj commit -m "<message composed under the guidance below>" -- <fix-owned-paths>`. Verify the fix commit ID and place only the task-owned feature bookmark on it, without moving any reused source bookmark. Keep the workspace available and pass its location to the caller in `summary` if it changed. Do not push. A required file carrying the user's uncommitted edits blocks before any edit to it: return `blocked` naming the file. At another site of the same mistake, leave such a file untouched and include a residual. Caller-owned edits for this same task in fix-owned files may be committed with the fix and must appear in `pre_fix_scope.caller_edits`; caller edits in other files stay untouched in `dirty_files`. Check this before isolation so a fresh workspace cannot hide pre-existing edits.
- **Phase 4:** skip the Debug Summary block, the post-fix polish and review steps (`references/post-fix-handoff.md`), the commit/PR routing, and the learning-capture offer. Emit the structured return below as the last thing this skill writes. The return ends this skill, not the turn. The caller runs in this same session, and its next step follows the return.

### Compose the fix commit

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and inspect several recent full messages with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'` from the target workspace's absolute root. Anchor this sample to the verified task history and compare prefixes, casing, tense, subject/body separation, wrapping and issue-reference placement. Repository-local syntax established by project instructions and history always wins. Apply compatible Go guidance for clarity and structure; when there is no history, use explicit project/user instructions and Go guidance without inventing local precedent. Describe the verified bug fix and its issue where required.

Go source guidance (illustrative only):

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

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

## Structured return

The return is machine-readable; the caller parses it and branches on the exact `status` spellings, so never rename, abbreviate, or add to them.

```json
{
  "status": "fixed | diagnosed-no-fix | needs-human | blocked",
  "summary": "<one line: what happened>",
  "root_cause": "<the causal chain, trigger to symptom, with file:line references>",
  "changed_files": ["<fix-owned files, tests included>"],
  "head_sha": "<sha of the fix commit, when fixed>",
  "branch": "<feature bookmark name, when fixed>",
  "prevention_signal": "<the proposed log field, metric, or assertion, or null>",
  "pre_fix_scope": {
    "head": "<full pre-fix commit ID anchoring the fix diff>",
    "dirty_files": ["<files already modified or untracked before Phase 3 that are not fix-owned; left untouched>"],
    "caller_edits": ["<fix-owned files that already carried the calling session's own uncommitted edits, committed with the fix>"],
    "commits_beyond_base": ["<commits the branch carried beyond the default branch before the fix, oldest first; empty on a fresh branch>"],
    "started_on_default_branch": false
  },
  "behavior_change": true,
  "verification_evidence": {
    "regression_test": "<file and case, plus one line on what this seam catches and misses>",
    "existing_tests_inspected": ["..."],
    "tests_added_or_changed": ["..."],
    "red_before_fix": "<the failure observed before the fix, or the characterization when a red run was impossible>",
    "verification_run": "<commands and results>",
    "exception_reason": null
  },
  "residuals": [ { "type": "needs-human", "sources": [ ... ], "decision_context": { ... }, "thread_urls": [] } ],
  "issue_of_record": { "id": "<identifier>", "url": "<url>" },
  "blockers": [],
  "standalone_shipping_skipped": true
}
```

- `fixed`: a convergent fix is applied, its regression test went red then green, and the fix-owned files are committed on the feature branch. Nothing was pushed.
- `diagnosed-no-fix`: the root cause is established but no fix was applied this run, because no safe convergent fix exists or one already exists elsewhere; `residuals` carries the reason when a person must decide something, and otherwise `summary` does.
- `needs-human`: the fix would be divergent, or the causal chain could not be closed without a decision only a person can make; nothing applied; `residuals` carries the `decision_context` in the same typed residual contract `references/pipeline-mode.md` defines.
- `blocked`: a required read failed, a fix-owned file carried the user's edits, or the workspace could not be prepared; `blockers` names it and nothing was committed.

`pre_fix_scope` is present on every return and records what the branch and tree carried before the fix, as observed facts: the pre-fix `HEAD`, the files that were already dirty and are not fix-owned (the fix never touched them), the fix-owned files that carried the calling session's own edits, and the commits beyond the default branch, pushed or not. It carries no verdict about what the user offered; the caller decides that, and this record is what it decides from. `issue_of_record` is `null` when the input carried no ticket. `verification_evidence` is present on every `fixed` return; when `behavior_change` is `false` (a pure test or tooling fix), `exception_reason` says why no red-then-green was possible. `prevention_signal` is present on every return. It carries the always-on signal proposal that SKILL.md's Phase 2 findings block describes, because this mode skips the handoff that would otherwise show it, and it is `null` when that block's condition does not hold. It is a proposal, not a residual, and it is not added to the fix. `residuals` is an empty array when there are none. Do not invent a residual type; a non-blocking follow-up goes in `summary`.
