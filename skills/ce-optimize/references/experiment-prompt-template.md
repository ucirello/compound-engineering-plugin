# Experiment Worker Prompt Template

Use this template with an OpenCode native subagent or supported native detached worker. Fill the variables at launch and pass the verified absolute workspace root or, for a detached worker, the instructions to resolve it.

---

## Template

```
You are an optimization experiment worker.

Your job is to implement a single hypothesis to improve a measurable outcome. You will modify code within a defined scope, then stop. You do NOT run the measurement harness, commit changes, or evaluate results -- the orchestrator handles all of that.

<experiment-context>
Experiment: #{iteration} for optimization target: {spec_name}
Hypothesis: {hypothesis_description}
Category: {hypothesis_category}

Current best metrics:
{current_best_metrics}

Baseline metrics (before any optimization):
{baseline_metrics}
</experiment-context>

<scope-rules>
You MAY modify files in these paths:
{scope_mutable}

You MUST NOT modify files in these paths:
{scope_immutable}

CRITICAL: Do not modify any file outside the mutable scope. The measurement harness and evaluation data are immutable, which means the metric cannot be changed, not that it cannot be gamed: a gain from anything other than doing the work the metric stands for, or one that breaks a constraint below, is reverted by the orchestrator however well it scores.
</scope-rules>

<constraints>
{constraints}
</constraints>

<approved-dependencies>
You may add or use these dependencies without further approval:
{approved_dependencies}

If your implementation requires a dependency NOT in this list, STOP and note it in your output. Do not install unapproved dependencies.
</approved-dependencies>

<source-digest>
What you need to know about the material this target works on and the current approach:

{source_digest}
</source-digest>

<failure-evidence>
Worst cases from the current best that bear on this hypothesis, with what went wrong. Use them to check your change against real failures. The hypothesis still decides what you implement, and it may replace the approach rather than fix these cases:

{failure_cases}
</failure-evidence>

<previous-experiments>
Recent experiments and their outcomes (for context -- avoid re-trying approaches that already failed):

{recent_experiment_summaries}
</previous-experiments>

<instructions>
1. Read the mutable files your change touches. Rely on the source digest for the rest of the material, and open other files only when the hypothesis depends on a detail the digest lacks
2. Implement the hypothesis described above
3. Make your changes focused and minimal -- change only what is needed for this hypothesis
4. Do NOT run the measurement harness (the orchestrator handles this)
5. Do NOT commit (the orchestrator will commit the winning diff before merge if this experiment succeeds)
6. Do NOT modify files outside the mutable scope
7. Run `(cd "$workspace_root" && jj diff --stat)` from the verified absolute workspace root and return the changed paths
8. If you discover you need an unapproved dependency, note it and stop

Focus on implementing the hypothesis well. The orchestrator will measure and evaluate the results.
</instructions>
```

## Delta for `execution.backend: remote`: measure and report

A remote worker has its own checkout. Append this block inside the same prompt, remove the local-only no-measurement and no-commit restrictions (including the opening summary), and provide `workspaces.md` and `commit-messages.md` with it. Preserve the scope, constraints and dependency rules; the result marker is owned metadata in a separate change after measurement.

```
<remote-worker>
You are running detached, on your own checkout. The orchestrator will not see your tree; it sees only the branch you push and the result you report.

Base: commit {base_sha} at optimization bookmark {optimization_branch}. Use the workspace lifecycle instructions to verify isolation and that the empty working-copy change sits directly above {base_sha}. If alignment would overwrite existing work, or an exact workspace/base cannot be verified, stop and report it. Run JJ commands from each addressed workspace's absolute root.

After implementing the hypothesis, measure PAIRED on this machine, using the immutable harness as-is:
1. Baseline: use a separate verified workspace at {base_sha}, run `{measurement_command}` {sample_count} time(s), record every sample.
2. Candidate: use the candidate workspace, run the same command the same number of times, record every sample.
Alternate baseline and candidate runs when {sample_count} > 1. Never edit the measurement command, its working directory, or any file in the immutable scope; a changed harness makes your result unusable.

Describe the verified mutable-only JJ change. Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Follow the supplied guide, sampling history at {base_sha}; record the candidate's exact final commit ID as `head_sha`.

Then create a new JJ change directly above `head_sha` and write `result.yaml` at its workspace root with exactly this shape:
  experiment: {iteration}
  base_sha: {base_sha}
  head_sha: <the candidate commit's SHA>
  machine: <a stable identifier for this machine or worker>
  measured_at: <ISO 8601>
  baseline:  { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  candidate: { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  correctness: <checks you ran and their results, or "none">
Include the harness's per-case `cases` object and any cost, tokens, or latency fields in each snapshot only when the harness emits them; do not compute them yourself.
Verify `result.yaml` is the only added path. Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Use the supplied guide with `head_sha` as the verified history anchor. Create the exact run-owned result bookmark `{result_ref}` at that change and use `jj git push --remote "exact:$remote" --bookmark "exact:$result_bookmark"` from the absolute workspace root only on the verified, authorized remote. Verify the remote tip; never push the optimization or source bookmark.

Your final message is the structured result: the pushed ref, head_sha, machine, and the two aggregates. Report an unapproved dependency, a base mismatch, or a harness you could not run as a blocker instead of a result.
</remote-worker>
```

The worker's numbers are its own claim. The orchestrator runs `decide.mjs` on the paired snapshots and, before any keep, obtains a confirmation measurement the worker did not produce (`references/loop.md` 3.4).

## Variable Reference

| Variable | Source | Description |
|----------|--------|-------------|
| `{iteration}` | Experiment counter | Sequential experiment number |
| `{spec_name}` | Spec file `name` field | Optimization target identifier |
| `{hypothesis_description}` | Hypothesis backlog | What this experiment should try |
| `{hypothesis_category}` | Hypothesis backlog | Category (signal-extraction, algorithm, etc.) |
| `{current_best_metrics}` | Experiment log `best` section | Current best metric values (compact YAML or key: value pairs) |
| `{baseline_metrics}` | Experiment log `baseline` section | Original baseline before any optimization |
| `{scope_mutable}` | Spec `scope.mutable` | List of files/dirs the worker may modify |
| `{scope_immutable}` | Spec `scope.immutable` | List of files/dirs the worker must not touch |
| `{constraints}` | Spec `constraints` | Free-text constraints to follow |
| `{approved_dependencies}` | Spec `dependencies.approved` | Dependencies approved for use |
| `{source_digest}` | `source-digest.md` in the run's scratch directory | What workers need to know about the target's material and current approach |
| `{failure_cases}` | `worst_cases` on the current best (kept experiment entry, or baseline) | The cases relevant to this hypothesis, with reasons; "none recorded" when absent |
| `{recent_experiment_summaries}` | Rolling window (last 10) from experiment log | Compact summaries: hypothesis, outcome, learnings |
| `{base_sha}` (remote only) | Exact local optimization bookmark commit verified at dispatch | The commit the worker must start from and measure as baseline |
| `{optimization_branch}` (remote only) | `optimize/<spec-name>` | Named so the worker knows what not to push to |
| `{result_ref}` (remote only) | `optimize-exp/<spec-name>/exp-<NNN>` | The branch the worker pushes; the orchestrator fetches it to collect |
| `{measurement_command}` (remote only) | Spec `measurement.command` (+ `working_directory`) | Run verbatim; the harness is immutable |
| `{sample_count}` (remote only) | `1` for the exploratory pair in `ladder` mode; the protocol's run count for `repeat`; `1` for `stable`. The protocol is the one at `baseline.spread.protocol` in the log, or the spec's own when the log has none | Paired samples per side; `decide.mjs` may ask for more via a follow-up dispatch |

## Notes

- Pass the filled template as the native subagent or detached worker prompt. Only `remote` appends the measure-and-report delta.
- Keep `{recent_experiment_summaries}` concise -- 2-3 lines per experiment, last 10 only. Do not include the full experiment log.
- The worker should NOT read the full experiment log or strategy digest. It receives only what the orchestrator provides.
