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

When `ce-work`'s return carries `simplified_through: <sha>`, its own pass already covered everything up to that commit, so pass only the changes after it as the scope (`(cd "$workspace_root" && jj diff --from "<verified-sha>" --to @)`, which includes the working copy). Otherwise let `ce-simplify-code` resolve the branch-diff scope itself. Either way it preserves behavior and runs the test suite, and the sub-10-line skip applies to that scope. Pass the `size-cutoff:` token step 3 names unchanged; `ce-simplify-code` measures the scope and picks single-pass or the full team. Pass the plan path from step 1 as context about structure the simplification must keep, not as the simplification scope; on the defect route pass the debug return's `root_cause` and `changed_files` instead, so the fix is not simplified away. On either route, pass each test `verification_evidence` names as proving the work (the regression or red-before-fix test, characterization coverage, or an existing test used unchanged) as its own `proof-test:<path>`, so the simplification leaves those tests untouched. Add a one-line constraint: KTDs labeled `session-settled:` describe structure the simplification must preserve, so deliberate duplication stays duplicated.

Do not commit in this step. `ce-simplify-code` leaves its changes in the working copy; step 4's review scopes the working copy (uncommitted changes included), and step 9 commits the remaining run-owned changes. Committing here could sweep in still-uncommitted `ce-work` edits and could stall on a working copy that never goes clean.

## Step 4 — invoke `ce-code-review`

Load `ce-code-review` from the host catalog's listed path. A host skill named `review` is not this step; do not invent `skills/review/SKILL.md` under this plugin.

```
ce-code-review mode:agent plan:<plan-path-from-step-1>
```

Read the **Actionable Findings** summary and artifact path. Do not pass `mode:autofix`.

Pass the plan file path from step 1 so `ce-code-review` can verify requirements completeness. On a one-pass statement there is no plan: omit `plan:` and pass the statement as review context. On the defect route there is no plan: omit `plan:` and pass the `root_cause` summary as review context; the requirements check is additive by `ce-code-review`'s own contract and review still covers the diff. Also read any findings stamped `settled_conflict` (each names the conflicting KTD). Stamped findings that are matters of preference do not stop the pipeline (they are report-only), but they must reach step 6's record of unapplied findings.

Follow the loaded review skills' native dispatch instructions. When the host allows delegation explicitly requested by either the user or a loaded skill, a loaded review skill that requests reviewers satisfies that condition. Model selection and available nesting depth are separate: use the inherited model when an override is forbidden and it can meet the review contract; same-model reviewers do not establish cross-model independence. Distinguish tool absence, denial, model-argument rejection, and depth exhaustion from the actual error. Use only an allowed fallback that preserves the required coverage, and pass back incomplete required coverage as a blocker.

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
2. Apply eligible fixes in the working tree in severity order (`#` stable from the review).
3. Run targeted tests when `requires_verification: true` on any applied finding.
4. Inspect `(cd "$workspace_root" && jj diff --summary)` and commit only the verified review-driven edits using [Compose and commit owned changes](#compose-and-commit-owned-changes). The message describes the review findings addressed and why the fixes were needed. If no eligible fixes were applied, say so explicitly and skip the commit.
5. After that commit, push before step 6 **when a remote is configured and the run is not local-only** (per LFG's shipping precondition) and, on the defect route, when everything the push would publish is work the user offered (`references/debug-return.md`). Verify the feature bookmark and its tracked remote; for a new bookmark prefer a verified writable `origin`, then the first configured remote verified writable for this run. Check that the range to be published contains only authorized work and advances the remote bookmark without rewriting it. From the workspace root, use `jj bookmark create --revision "$verified_commit" -- "$bookmark"` for a verified new name or `jj bookmark move --from "$verified_previous_commit" --to "$verified_commit" -- "exact:$bookmark"` to advance the existing bookmark. Never point it at the fresh `@` left by `jj commit`. Use `(cd "$workspace_root" && jj git push --remote "exact:$remote" --bookmark "exact:$bookmark")`; this tracks a new remote bookmark automatically. Unknown authority, a conflicting destination or ambiguous refs block the push. With no remote, keep the commit local.

### Compose and commit owned changes

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and the project's instructions. From the target workspace's absolute root, examine several recent subjects **and bodies** using `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`, substituting the verified task-relevant history head. Compare prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Where actual repository conventions differ, use those conventions, applying compatible Go guidance for clarity and structure. If there is no history, use explicit project/user instructions and the guide without inventing a precedent.

Go source guidance; this example is illustrative, subordinate to repository-local syntax:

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

For separate owned files, build a nonempty list of exact `root-file:"path"` filesets, quoting each workspace-relative path as a JJ string literal, and use `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "${owned_filesets[@]}")`. Ensure the selected paths contain only owned edits. For mixed ownership in a file, use `jj commit --interactive` from the workspace root only if the owned hunks can be separated and verified safely. Inspect the resulting parent commit and new `@` to verify scope and preserve excluded edits. If separation cannot be verified, stop and report the ownership blocker.

## Step 6 — residual handoff

Residuals are the findings left over: actionable findings **not** applied in step 5. They are not leftovers from an autofix inside `ce-code-review`. Use the Actionable Findings summary / artifact from step 4.

Two further triggers also require step 6, both outside the apply path: step 4 emitted any `settled_conflict`-stamped findings, or step 2's return carried proceeded-and-flagged `settled_decision_conflicts` entries. These are the findings where the work diverged from a settled decision, and this step is where they get written down somewhere that lasts.

A residual at this point is undecided, not accepted debt. Step 5 declined it because it needs judgment, and the pipeline does not merge unless the user granted it, so the human reviewing the PR supplies that judgment: fix it in this branch, dismiss it, or file it to carry past merge. The record therefore goes where that reviewer already looks, the PR body. The pipeline files no tickets for these; one ticket per finding, decided by nobody, is how a run of small nits floods a tracker.

**When a PR will exist (a remote is configured):** compose a `## Unapplied review findings` section, one checkbox bullet per item so a human ticks it when they close it:

- For each unapplied actionable finding: `- [ ] <severity> — <file:line> — <title>`, plus the reviewer's `suggested_fix` on the next line when present.
- For each `settled_conflict`-stamped finding from step 4: the same bullet plus the conflicting KTD the stamp names — included even though the finding is report-only.
- For each proceeded-and-flagged `settled_decision_conflicts` entry from step 2: a bullet with the KTD, the evidence, and how it was routed.

Close the section with the review run context (`run_id`, `artifact_path`). Hand the section to step 9 as PR-description context; `references/shipping.md` says where step 9 passes it into `ce-commit-push-pr`. Step 9 writes the body, so nothing here edits the PR directly, and nothing posts a PR comment for these.

**When no PR will exist (no remote):** load `references/tracker-defer.md` in **non-interactive mode** with the same items, collect `{ filed: [...], failed: [...], no_sink: [...] }`, and state every `failed` and `no_sink` item verbatim in the DONE report. The report is the only record those get.

## Step 7 — compound before shipping

Invoke `ce-compound` with `mode:non-interactive` when the run corrected a wrong belief about how something behaves: the plan's approach failed, a review finding exposed a real defect, a diagnosis disproved its first hypothesis, or an assumption or document turned out wrong. A naming, style, or preference fix does not count, and a run that went as first planned skips this step. Do not judge whether the lesson deserves a document: `ce-compound` decides whether it qualifies and what holds it (a test or lint rule, a coding standard, or a learning on the branch). It asks no questions. Pass the plan or `root_cause`, the review residuals, and the fixes applied in step 5 as its context. `Documentation skipped` is a successful outcome, not a stop. Step 9 commits and pushes whatever it wrote with the rest of the change, so the lesson is in the PR at the moment it opens and CI runs against a head that contains it. Pass any `Recommended form` other than `none` to step 9 as PR-description context, so a form that needs product code stays visible. Do not run it after the babysit result: a push after "CI decided" leaves an unwatched head.
