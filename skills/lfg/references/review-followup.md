# Pre-ship quality steps (LFG steps 3–8)

These are the quality steps that run after implementation and before shipping. On the defect route the implementation was `ce-debug`'s fix; `references/debug-return.md` names what each step below receives in place of the plan path. `ce-code-review` is review-only. LFG applies eligible fixes itself, then commits.

## The shipping precondition, in these steps

When the repo has no remote, the run finishes locally. That is a final state, not an error: never retry a push or hunt for a remote. Step 5 still makes every commit it calls for; only the pushes and the records that would live on the PR are dropped. With no PR to hold the unapplied findings, step 6 files them as tracker tickets and the DONE report states the rest. Never write them to a committed file nobody will read.

## Small changes

A change is small when its work source is a one-pass statement and its diff only moves dependency versions in manifests and lockfiles, or is roughly under ten lines of code, and no risk surface (authentication, payments, migrations, stored data, external contracts) is touched. Every step still decides; a small change only sizes what it runs:

- **Implementation:** `ce-work` in this context, with the tests the change can affect, once. A caller that runs the whole suite on the exact result, as its input says, makes a second full run here unnecessary.
- **Step 3:** skipped, by the rules below.
- **Step 4:** runs, and its own depth gate chooses how deep. For a version move the review reads what changed between the versions and where this project uses it.
- **Step 8:** runs when the change reaches a page: a template, style, route, script, or a dependency that ships to the browser or reads or writes content people stored. A server, build, test or lint dependency does not reach one; say so in the DONE report.

Start no subagent for a small change beyond what step 4's gate asks for. When reading shows it is not small, it takes the full chain from that step.

## Step 3 — simplify before review

Simplification runs before review so the code-review in step 4 covers the simplified code. It reviews code only. Code is source in a programming language that a compiler, interpreter, or shell runs, and the tests written in one. Prose is not code in any format, including markdown that agents read, such as skills, prompts, and agent instructions. Neither are documentation, plans, data, or configuration. A change with none of that code is docs-only for step 3's skip, however large it is.

When `ce-work`'s return carries `simplified_through: <sha>`, its own pass already covered everything up to that commit, so verify the revision and pass only the changes after it as the scope (`jj diff --from <sha> --to @` at the target root, including working-copy changes). Otherwise let `ce-simplify-code` resolve the branch-diff scope itself. Either way it preserves behavior and runs the test suite, and the sub-10-line skip applies to that scope. Pass the `size-cutoff:` token step 3 names unchanged; `ce-simplify-code` measures the scope and picks single-pass or the full team. Pass the plan path from step 1 as context about structure the simplification must keep, not as the simplification scope; on the defect route pass the debug return's `root_cause` and `changed_files` instead, so the fix is not simplified away. On either route, pass each test `verification_evidence` names as proving the work (the regression or red-before-fix test, characterization coverage, or an existing test used unchanged) as its own `proof-test:<path>`, so the simplification leaves those tests untouched. Add a one-line constraint: KTDs labeled `session-settled:` describe structure the simplification must preserve, so deliberate duplication stays duplicated.

Do not commit in this step. `ce-simplify-code` leaves its changes in the working tree; step 4's review scopes the working tree (uncommitted changes included), and step 9's `ce-commit-push-pr` commits whatever remains. Committing here would sweep any still-uncommitted `ce-work` edits into a misleading `refactor` commit and could stall on a tree that never goes clean.

## Step 4 — invoke `ce-code-review`

Load `ce-code-review` from the host catalog's listed path. A host skill named `review` is not this step; do not invent `skills/review/SKILL.md` under this plugin.

The review skill supplies permission for the native OpenCode reviewer delegation it requests, subject to higher-priority instructions and actual tool permissions. Check delegation, model selection, and available depth independently; use the inherited model where the review allows it. If a fixed independent model route cannot run, disclose the missing coverage and honor the child skill's completion gate. Do not replay the same inherited model as a second model or bypass a denial.

```
ce-code-review mode:agent plan:<plan-path-from-step-1>
```

Read the **Actionable Findings** summary and artifact path. Do not pass `mode:autofix`.

Pass the plan file path from step 1 so `ce-code-review` can verify requirements completeness. On a one-pass statement there is no plan: omit `plan:` and pass the statement as review context. On the defect route there is no plan: omit `plan:` and pass the `root_cause` summary as review context; the requirements check is additive by `ce-code-review`'s own contract and review still covers the diff. Also read any findings stamped `settled_conflict` (each names the conflicting KTD). Stamped findings that are matters of preference do not stop the pipeline (they are report-only), but they must reach step 6's record of unapplied findings.

`mode:agent` is report-only **by design**: it reports findings but never edits the tree, and LFG applies the eligible ones in step 5. When narrating progress to the user, frame this as "review found X -> applied X in step 5," not as "code review did not auto-fix." A report-only review followed by an LFG-applied fix is the intended contract, not a gap.

Capture parsed JSON (`status`, `actionable_findings`, `findings`, `artifact_path`, `run_id`) or the markdown Actionable Findings section. If `status` is `failed`, stop and report `reason`.

## Step 5 — apply and persist review fixes

### What to apply

Apply a finding in the working tree only when **all** of the following hold:

1. **`suggested_fix` is present** — concrete change shape from the reviewer.
2. **`confidence` is `100`, or `75` with cross-persona agreement noted in the report** — do not apply anchor-50 findings.
3. **The fix is mechanical** — one coherent change; no change to a contract, permission, or security stance; no new public API shape; no behavior change that needs product sign-off.
4. **Evidence still matches the code** at the cited `file:line` before editing.

Do not treat `autofix_class` as permission to auto-apply.

### What not to apply

- `autofix_class: manual` without a clear mechanical `suggested_fix`
- `autofix_class: advisory` — report-only
- `gated_auto` findings that change behavior, contracts, auth, or permissions
- Anything that needs a design conversation

### Execution

1. Filter `actionable_findings` (or markdown Actionable Findings) with the bar above.
2. Record the verified working-copy commit ID and diff before applying the eligible fixes, so review edits can be distinguished from existing changes. Apply them in the working tree in severity order (`#` stable from the review).
3. Run targeted tests when `requires_verification: true` on any applied finding.
4. Inspect `jj status` and the diff against the pre-fix working copy at the absolute target root. If eligible fixes changed the tree, read `references/commit-composition.md` and commit only the review-driven edits with `jj commit -m "$message" <verified-filesets>`. Use exact paths and isolate review hunks when a file also contains other edits; if you cannot isolate them safely, stop and report the blocker. Verify the resulting commit and preserve remaining working-copy edits. If no eligible fixes were applied, say so and skip the commit.
5. After a review-fix commit, push before step 6 only when publication is enabled and the outgoing range contains authorized work (including the defect-route scope check). Resolve the exact review-fix revision, publication bookmark and writable remote; reuse the verified tracking remote when present. For a new destination prefer `origin`, otherwise a verified writable configured remote. Inspect local/remote bookmark state and the outgoing range before moving an existing publication bookmark to the verified fix commit or creating a new publication bookmark. Use `jj git push --remote "$remote" --bookmark "$bookmark"`; permit a new remote bookmark only when that creation is authorized. An empty working copy is not the publication revision. Stop on ambiguous destination, divergence, or unknown authority; do not publish unrelated edits or move source bookmarks.

## Step 6 — residual handoff

Residuals are the findings left over: actionable findings **not** applied in step 5. They are not leftovers from an autofix inside `ce-code-review`. Use the Actionable Findings summary / artifact from step 4.

Two further triggers also require step 6, both outside the apply path: step 4 emitted any `settled_conflict`-stamped findings, or step 2's return carried proceeded-and-flagged `settled_decision_conflicts` entries. These are the findings where the work diverged from a settled decision, and this step is where they get written down somewhere that lasts.

A residual at this point is undecided, not accepted debt. Step 5 declined it because it needs judgment, and the pipeline does not merge unless the user granted it, so the human reviewing the PR supplies that judgment: fix it in this branch, dismiss it, or file it to carry past merge. The record therefore goes where that reviewer already looks, the PR body. The pipeline files no tickets for these; one ticket per finding, decided by nobody, is how a run of small nits floods a tracker.

**When an authorized PR will carry this work:** compose a `## Unapplied review findings` section, one checkbox bullet per item so a human ticks it when they close it:

- For each unapplied actionable finding: `- [ ] <severity> — <file:line> — <title>`, plus the reviewer's `suggested_fix` on the next line when present.
- For each `settled_conflict`-stamped finding from step 4: the same bullet plus the conflicting KTD the stamp names — included even though the finding is report-only.
- For each proceeded-and-flagged `settled_decision_conflicts` entry from step 2: a bullet with the KTD, the evidence, and how it was routed.

Close the section with the review run context (`run_id`, `artifact_path`). Hand the section to step 9 as PR-description context; `references/shipping.md` says where step 9 passes it into `ce-commit-push-pr`. Step 9 writes the body, so nothing here edits the PR directly, and nothing posts a PR comment for these.

**When no PR will carry this work:** load `references/tracker-defer.md` in **non-interactive mode** with the same items, collect `{ filed: [...], failed: [...], no_sink: [...] }`, and state every `failed` and `no_sink` item verbatim in the DONE report. The report is the only record those get.

## Step 7 — compound before shipping

Invoke `ce-compound` with `mode:non-interactive` when the run corrected a wrong belief about how something behaves: the plan's approach failed, a review finding exposed a real defect, a diagnosis disproved its first hypothesis, or an assumption or document turned out wrong. A naming, style, or preference fix does not count, and a run that went as first planned skips this step. Do not judge whether the lesson deserves a document: `ce-compound` decides whether it qualifies and what holds it (a test or lint rule, a coding standard, or a learning on the branch). It asks no questions. Pass the plan or `root_cause`, the review residuals, and the fixes applied in step 5 as its context. `Documentation skipped` is a successful outcome, not a stop. Step 9 commits and pushes whatever it wrote with the rest of the change, so the lesson is in the PR at the moment it opens and CI runs against a head that contains it. Pass any `Recommended form` other than `none` to step 9 as PR-description context, so a form that needs product code stays visible. Do not run it after the babysit result: a push after "CI decided" leaves an unwatched head.
