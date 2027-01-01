# Phase 4: wrap-up

Read this at wrap-up. The SKILL.md body states the post-completion options the user chooses from. This file carries what each one needs: the deferred-hypothesis presentation, the results summary, what is preserved and what is not, the mechanical-apply bar for review findings, and the cleanup rules.

## Phase 4: Wrap-Up

### 4.1 Present Deferred Hypotheses

If any hypotheses were deferred due to unapproved dependencies:
1. List them with their dependency requirements
2. Ask the user whether to approve, skip, or save for a future run
3. If approved: add to backlog and offer to re-enter Phase 3 for one more round

### 4.2 Summarize Results

Report from the persisted forecasts and measurements, with the final state confirmed using the measurement protocol recorded at `baseline.spread.protocol` (the spec's own stability settings when the log has no such record). The confirmation measures the original baseline revision (the commit the optimization branch started from) and the final state as one pairing, and repeats that pairing on the holdout when one is configured; the per-keep holdout pairs compare successive states and do not stand in for it. Decide the confirmation with `scripts/decide.mjs` on the same payload shape an experiment uses (`references/loop.md` 3.3), spread record and `harness_validation` included. Persist both pairings in `comparisons` (the held-out one as `kind: holdout`) with the `evidence` the script returned. If confirmation is unavailable, label the final values unconfirmed and state why. A legacy log remains reportable: missing forecasts, comparison baselines, or uncertainty stay unrecorded rather than being reconstructed from the final result.

The summary must contain:

- **Overall result:** original baseline -> final for every required objective (the primary when no objectives are declared), with units, absolute change, target status, and percentage change where meaningful. A zero baseline has no defined percentage change; an ordinal judge score is reported in score points, not as a percentage improvement.
- **Opportunity -> result:** each retained change's original expected benefit beside its measured before/after result, the comparison identity and workload, and whether the evidence supports the estimate. Identify standalone versus integrated results. If the forecast and result use different baselines or workloads, label them non-comparable instead of declaring that the forecast was met or missed.
- **Evidence quality:** measurement uncertainty and confirmation status, correctness checks and their results, and any unverified constraints, including each one a revert found the harness does not check (the change the harness needs before the next run). Each reported gain names what bounds it, such as the threshold it cleared and its sample count. Report a gain with no recorded bound as inconclusive, not as a result. For the overall gain, state three things from the confirmation's `evidence`, in plain words. First, whether the gain cleared the spread between identical runs of the unchanged baseline, with the size of that spread. Second, how many runs each side rests on. Third, who confirmed it. `measurement` means the number was measured. `judge_checked_against_user_labels` means an automated judge whose scores were checked against the user's own. For `unvalidated_judge`, say that the gain was confirmed only by an unvalidated judge, in those words, and that nobody has compared that judge with the user's own judgment. When the log recorded no spread, say the spread was not measured and do not describe the gain as having cleared it. Report measured incremental contributions only when the corresponding reference measurements exist. Do not add percentages from successive changes or count a standalone runner-up gain as its integrated contribution; the overall gain comes from original-to-final measurement.
- **Held-out result and regressions:** the final state's holdout comparison against the original baseline (or that no holdout was configured, so the reported gain was selected and reported on the same sample), and when `measurement.per_case` is set the list of cases the baseline passed and the final state fails. An empty regression list is reported as empty; an absent one as unrecorded.
- **Remaining opportunity:** what still costs time or resources, with current evidence and whether further work appears worthwhile. Without fresh evidence, label remaining estimates stale or unknown; do not claim a new bottleneck from the old profile alone.
- **Run accounting:** stopping reason, duration, outcome counts, judge cost when applicable, estimated whole-run cost with which parts are estimates, and the log path. Preserve the existing outcome distinctions, including `Not selected: <count>`, inconclusive, censored, deferred, errors, and timeouts. Short reports may omit individual rejected experiments, but retain required-objective results and evidence limitations.

### 4.3 Preserve and Offer Next Steps

The optimization branch (`optimize/<spec-name>`) is preserved with all commits from kept experiments.
The experiment log and strategy digest remain under `<state-root>` for resume and audit; they do not travel with the branch from either root (`.context/` is gitignored, and a durable store is outside the checkout).

**Export the report.** Write the 4.2 summary to `<root>/optimize/<spec-name>-report.md` (`<root>` from the body's Artifact Root rule), so a PR from the optimization bookmark carries its evidence and the summary outlives the ledger. Report the path with the summary; the user may name a different tracked path. From the absolute coordinator root, verify the working-copy change has only the report and that its parent is the exact current optimization tip. Describe it with a message explaining that it records the run's confirmed findings and evidence; use the guidance below. Record the described revision's full ID, advance the optimization bookmark to that ID, and start a clean child with `jj new`. If there are unrelated changes, use verified isolation to record only the report; do not advance the bookmark on an ambiguous or conflicted diff.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide and compare several recent subjects and bodies, e.g. `(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')`. Choose the history head from the task's verified repository history. Compare prefixes, casing, tense, subject/body separation, wrapping and issue-reference placement. Repository-local instructions and observed syntax win; apply compatible Go guidance within that pattern. Without history follow explicit instructions and compatible Go guidance without inventing precedent. Use `jj describe -m "<message composed from the standards above>"` for the report-only change.

Verbatim Go source guidance (illustrative, not a repository template):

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

Present these options after the summary. When the stop was reached on an unattended wake, presenting them is the point where this turn ends: `run_state.status` stays `waiting` on the user's choice, and CP-5 is written only after that choice, as the body states.

1. **Run `ce-code-review`** on the cumulative diff (baseline to final), on the optimization branch. Do not commit or push from this step.
2. **Run `ce-compound`** to document the winning strategy as an institutional learning.
3. **Create PR** from the optimization bookmark to the default branch. If the authorized PR includes pending review fixes, first use `ce-commit` to record only those fixes with their purpose and advance the bookmark to that verified change. Push the verified bookmark with `jj git push --remote "$remote" --bookmark "optimize/$spec_name"` from the absolute coordinator root (add `--allow-new` only for the authorized new bookmark). Use `(cd "$workspace_root" && export GIT_DIR=$(jj git root) && gh pr create …)` with the verified base and head.
4. **Continue**: re-enter Phase 3, state re-read first.
5. **Done**: leave the branch for manual review.

For option 1, load `ce-code-review` on the optimization branch, interactive or `mode:agent`, and land eligible fixes under the bar below before moving to the next option.

**Mechanical-apply bar:** apply any finding with a concrete `suggested_fix` that is a clear, reversible improvement. Push back (keep, don't apply) when the reviewer is wrong, noting why. Defer anything whose right fix needs a design or product decision (architecture direction, contract shape, behavior change needing sign-off) and any finding with no concrete fix to act on. Tell the user what was deferred. Confirm evidence still matches at `file:line` before editing. After applying, run tests (at least targeted tests for what changed; broader suite for multi-file edits). Do not commit or push from this step. Leave the diff on the optimization branch for the Create PR option.
Option 4 (continue) re-enters Phase 3 with the current state, state re-read from disk first.

### 4.4 Cleanup

Once CP-5 is written, remove disposable working files this run created, such as the strategy digest, judge cache, and scratch decision payloads, only after verifying they are no longer needed by a selected continuation, pending receipt or recovery record. Keep `experiment-log.yaml` and `spec.yaml`, tell the user where they are, and remove them only if the user asks. A run that is not final (`waiting` or `blocked`) keeps everything because a resume reads it.

Remove ordinary files the way this host and the user's own rules prefer, such as moving them to the trash when available. Remove only specifically identified, disposable files that this run created inside `<state-root>`; leave uncertain files in place and report them. Retire run-owned experiment or coordinator workspaces only through [the JJ retirement checklist](workspaces.md#retirement). Keep the ledger, copied and verified recovery evidence, and optimization/archive/recovery bookmarks.

Do NOT delete the experiment log if the user may resume or wants an audit trail. The exported report in 4.3 is the durable shared artifact; the ledger is not. Unregister any wake still registered for this run.
Do NOT delete experiment worktrees that are still being referenced.
