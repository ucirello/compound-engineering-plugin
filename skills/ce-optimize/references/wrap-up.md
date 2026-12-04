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

Preserve the optimization bookmark (`optimize/<spec-name>`) with all commits from kept experiments.
The experiment log and strategy digest remain under `<state-root>` for resume and audit; they do not travel with the bookmark because both local scratch and the harness's durable store are outside tracked content.

**Export the report.** From clean, verified isolation at the optimization bookmark's current tip, write the 4.2 summary to `<root>/optimize/<spec-name>-report.md` (`<root>` from the body's Artifact Root rule, resolved in that workspace). Follow [Change descriptions](loop.md#change-descriptions), anchored at that tip: describe the report's target and evidence, commit only the report path, and verify the commit before advancing the bookmark. Record the report commit and the measured best separately, preserving the original confirmation identity. If resuming an interrupted wrap-up, verify the previous export and reuse it if the summary is already current. This lets a PR carry the evidence and the summary outlive the ledger. Report the path to the user together with the summary; the user may name a different tracked path instead.

Present these options after the summary. When the stop was reached on an unattended wake, presenting them is the point where this turn ends: `run_state.status` stays `waiting` on the user's choice, and CP-5 is written only after that choice, as the body states.

1. **Run `ce-code-review`** on the exact cumulative baseline-to-final range at the optimization bookmark. Do not substitute a single parent diff, commit, or push from this step.
2. **Run `ce-compound`** to document the winning strategy as an institutional learning.
3. **Create PR** from the optimization bookmark to the verified default branch.
4. **Continue**: re-enter Phase 3, state re-read first.
5. **Done**: leave the bookmark for manual review.

For option 1, load `ce-code-review` in the verified optimization workspace, interactive or `mode:agent`. Apply the body's delegation, model, and depth rules; disclose incomplete coverage and handle returned findings under the bar below before moving to the next option.

For option 3, after the user authorizes it, invoke `ce-commit-push-pr` in the verified optimization workspace with the exact bookmark and destination. For any repository-scoped `gh` call, set its repository context from that target: `(cd "$target_workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh <command>)`.

**Mechanical-apply bar:** apply any finding with a concrete `suggested_fix` that is a clear, reversible improvement. Push back (keep, don't apply) when the reviewer is wrong, noting why. Defer anything whose right fix needs a design or product decision (architecture direction, contract shape, behavior change needing sign-off) and any finding with no concrete fix to act on. Tell the user what was deferred. Confirm evidence still matches at `file:line` before editing. After applying, run tests (at least targeted tests for what changed; broader suite for multi-file edits). Do not commit or push from this step. Leave the diff in the workspace immediately above the optimization bookmark for the Create PR option, and preserve that workspace while the diff is needed.
Option 4 (continue) re-enters Phase 3 with the current state, state re-read from disk first.

### 4.4 Cleanup

Once CP-5 is written the run is over, so leave behind only what someone will still read. After workspace cleanup and evidence readback, remove disposable working files this run created under `<state-root>`: the strategy digest, judge cache, redundant result markers, and scratch payloads or decision files. Keep `experiment-log.yaml`, `spec.yaml`, and any evidence or records still needed for recovery, failed cleanup, or audit. Tell the user where they are; remove the log or spec only if the user asks. A run that is not final (`waiting` or `blocked`) keeps everything a resume reads.

Remove loose files the way this host and the user's own rules prefer, such as moving them to the trash when available. Remove only named, verified run-created files inside `<state-root>`; leave uncertain paths in place and report them.

Do NOT delete the experiment log if the user may resume or wants an audit trail. The exported report in 4.3 is the durable shared artifact; the ledger is not. Unregister any wake still registered for this run.

#### Retire a run-owned workspace

Apply this procedure to individual completed experiments in Phase 3 and remaining disposable workspaces at wrap-up. Do not remove a workspace still referenced by a worker, receipt, pending test or confirmation, report/publish handoff, or resume. A workspace's completion does not authorize removing a user- or harness-owned workspace; use the harness's authorized lifecycle control if it owns isolation. Use the [JJ workspace lifecycle](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) for the actual deletion.

1. Stop the workspace's workers and unregister completed or canceled wakes as appropriate. Leave the target directory and move any active harness session to a surviving workspace before removal. Compare the exact registered name and canonical absolute path with the verified run ownership record in `<state-root>/workspaces.yaml`. Do not infer ownership from a path prefix alone.
2. In the target root inspect `jj status`, scope diffs and conflicts, and compare the file inventory on disk against `jj file list` plus known run-provisioned files to account for ignored and untracked content. Verify required integrations at the optimization bookmark. Copy and read back the relevant result marker, logs, and required profiling or measurement evidence outside the target. Preserve any needed commit via a verified durable bookmark and preserve required untracked or ignored evidence separately; the removal snapshot does not protect ignored or unsnapshotted files. Keep secrets out of exports. Leave any unrelated, ambiguous, or non-disposable content in place and report it.
3. With cleanup authorized for that exact disposable workspace, run:

   ```bash
   (cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")
   ```

4. Verify from the surviving workspace that `jj workspace list` no longer registers the name and that the target path has disappeared, including symlinks. A successful exit alone is insufficient. If either verification fails, preserve remaining state and report the blocker; do not force-delete or use another removal tool. `jj workspace forget` is only for an explicitly authorized unregister-only operation that keeps the files. Manage bookmark deletion separately, keeping the best, archive, and recovery bookmarks and anything still needed by an outstanding reference.
