# Phase 4: wrap-up

Read this at wrap-up. The SKILL.md body states the post-completion options the user chooses from. This file carries what each one needs: the deferred-hypothesis presentation, the results summary, what is preserved and what is not, the mechanical-apply bar for review findings, and the cleanup rules.

## Phase 4: Wrap-Up

### 4.1 Present Deferred Hypotheses

If any hypotheses were deferred due to unapproved dependencies:
1. List them with their dependency requirements
2. Ask the user whether to approve, skip, or save for a future run
3. If approved: add to backlog and offer to re-enter Phase 3 for one more round

### 4.2 Summarize Results

Report from the persisted forecasts and measurements, with the final state confirmed using the configured measurement protocol. The confirmation measures the original baseline revision (the commit the optimization branch started from) and the final state as one pairing, and repeats that pairing on the holdout when one is configured; the per-keep holdout pairs compare successive states and do not stand in for it. Persist both pairings in `comparisons` (the held-out one as `kind: holdout`). If confirmation is unavailable, label the final values unconfirmed and state why. A legacy log remains reportable: missing forecasts, comparison baselines, or uncertainty stay unrecorded rather than being reconstructed from the final result.

The summary must contain:

- **Overall result:** original baseline -> final for every required objective (the primary when no objectives are declared), with units, absolute change, target status, and percentage change where meaningful. A zero baseline has no defined percentage change; an ordinal judge score is reported in score points, not as a percentage improvement.
- **Opportunity -> result:** each retained change's original expected benefit beside its measured before/after result, the comparison identity and workload, and whether the evidence supports the estimate. Identify standalone versus integrated results. If the forecast and result use different baselines or workloads, label them non-comparable instead of declaring that the forecast was met or missed.
- **Evidence quality:** measurement uncertainty and confirmation status, correctness checks and their results, and any unverified constraints, including each one a revert found the harness does not check (the change the harness needs before the next run). Each reported gain names what bounds it, such as the threshold it cleared and its sample count. Report a gain with no recorded bound as inconclusive, not as a result. Report measured incremental contributions only when the corresponding reference measurements exist. Do not add percentages from successive changes or count a standalone runner-up gain as its integrated contribution; the overall gain comes from original-to-final measurement.
- **Held-out result and regressions:** the final state's holdout comparison against the original baseline (or that no holdout was configured, so the reported gain was selected and reported on the same sample), and when `measurement.per_case` is set the list of cases the baseline passed and the final state fails. An empty regression list is reported as empty; an absent one as unrecorded.
- **Remaining opportunity:** what still costs time or resources, with current evidence and whether further work appears worthwhile. Without fresh evidence, label remaining estimates stale or unknown; do not claim a new bottleneck from the old profile alone.
- **Run accounting:** stopping reason, duration, outcome counts, judge cost when applicable, estimated whole-run cost with which parts are estimates, and the log path. Preserve the existing outcome distinctions, including `Not selected: <count>`, inconclusive, censored, deferred, errors, and timeouts. Short reports may omit individual rejected experiments, but retain required-objective results and evidence limitations.

### 4.3 Preserve and Offer Next Steps

The optimization bookmark (`optimize/<spec-name>`) is preserved with all commits from kept experiments.
The experiment log and strategy digest remain under `<state-root>` for resume and audit; they do not travel with the branch from either root (`.context/` is gitignored, and a durable store is outside the checkout).

**Export the report.** On a clean working-copy change directly above the verified optimization bookmark tip, write the 4.2 summary to `<root>/optimize/<spec-name>-report.md` (`<root>` from the body's Artifact Root rule). Follow [Change descriptions](loop.md#change-descriptions) and describe the exported optimization evidence. Run `jj commit` limited to that report path from the absolute target workspace root, then advance the optimization bookmark to the verified report commit so a PR carries its evidence and the summary outlives the ledger. Report the path to the user together with the summary; the user may name a different tracked path instead.

Present these options after the summary. When the stop was reached on an unattended wake, presenting them is the point where this turn ends: `run_state.status` stays `waiting` on the user's choice, and CP-5 is written only after that choice, as the body states.

1. **Run `ce-code-review`** on the cumulative diff (baseline to final), on the optimization branch. Do not commit or push from this step.
2. **Run `ce-compound`** to document the winning strategy as an institutional learning.
3. **Create PR** from the optimization bookmark to the default branch after verifying the exact target and remote, using `ce-commit-push-pr`. For repository-scoped GitHub CLI calls, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)` from the absolute target workspace root. An authorized choice to create the PR covers routine actions in that workflow; preserve its substantive decision gates.
4. **Continue**: re-enter Phase 3, state re-read first.
5. **Done**: leave the branch for manual review.

For option 1, load `ce-code-review` on the optimization branch, interactive or `mode:agent`, and land eligible fixes under the bar below before moving to the next option.

**Mechanical-apply bar:** apply any finding with a concrete `suggested_fix` that is a clear, reversible improvement. Push back (keep, don't apply) when the reviewer is wrong, noting why. Defer anything whose right fix needs a design or product decision (architecture direction, contract shape, behavior change needing sign-off) and any finding with no concrete fix to act on. Tell the user what was deferred. Confirm evidence still matches at `file:line` before editing. After applying, run tests (at least targeted tests for what changed; broader suite for multi-file edits). Do not commit or push from this step. Leave the diff on the optimization branch for the Create PR option.
Option 4 (continue) re-enters Phase 3 with the current state, state re-read from disk first.

### 4.4 Cleanup

Once CP-5 is written the run is over. After verifying workspace retirement and required evidence preservation, remove disposable working files this run created: the strategy digest, judge cache, result markers, and scratch payloads or decision files. Keep `experiment-log.yaml` and `spec.yaml`, tell the user where they are, and remove them too only if the user asks. A run that is not final (`waiting` or `blocked`) keeps its resume evidence.

Remove files the way this host and the user's own rules prefer, such as moving them to the trash rather than deleting them permanently when that is available. Remove only files you can name that this run created inside `<state-root>` or the verified project-local scratch directory; never compose a path to delete from a pattern or an unresolved placeholder. Keep any evidence still needed to recover a failed or unfinished workspace cleanup.

**Retire disposable experiment workspaces at batch close or wrap-up.** Stop all workers that can access the target, leave its directory, and move any active harness session to a surviving workspace first. Respect cleanup authorization and harness-owned lifecycle authority; completion does not authorize removing a user workspace. Reconcile the ledger's run ownership, exact registered name, absolute path, and workspace identity with `jj workspace list` and observations from the target root. Preserve anything unowned, ambiguous, active, still referenced, or nondisposable. Before removing a kept experiment, prove its intended changes are integrated under the optimization bookmark. Preserve best, archive, and recovery bookmarks separately; if any needed candidate state has no durable reference, create and verify a recovery bookmark before removal. Copy required results, logs, and other evidence outside the target and read them back.

Inspect `jj status`, the tracked diff and conflicts, and ignored/untracked filesystem contents from the absolute target root. Removal snapshots the working copy but does not protect ignored files or files left untracked. Preserve unexpected edits and any nondisposable content instead of removing the workspace. For a verified disposable run-owned workspace within the run's authority, remove it using `(cd "$surviving_workspace_root" && jj workspace remove "$name")`. Check both that the precise registration vanished and that the absolute directory is gone, including any dangling symlink at that path. If either check fails, preserve remaining state and report the blocker. Never force-delete the directory or use a second cleanup mechanism. Bookmark deletion is a separate decision for verified disposable experiment refs only.

Do NOT delete the experiment log if the user may resume or wants an audit trail. The exported report in 4.3 is the durable shared artifact; the ledger is not. Unregister any wake still registered for this run.
Do NOT delete experiment worktrees that are still being referenced.
