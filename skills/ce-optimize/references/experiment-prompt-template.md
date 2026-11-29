# Experiment Worker Prompt Template

Fill this template at dispatch and pass it to the native OpenCode subagent.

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
5. Do not describe or finalize the change; the orchestrator handles winning candidates
6. Do NOT modify files outside the mutable scope
7. Run `(cd "{workspace_root}" && jj diff --stat -r @)` and report what changed
8. If you discover you need an unapproved dependency, note it and stop

Focus on implementing the hypothesis well. The orchestrator will measure and evaluate the results.
</instructions>
```

## Delta for `execution.backend: remote`: measure and report

A detached OpenCode worker measures on its own machine. Replace instructions 4–5 and 7 (and the introductory and closing lines about who measures and finalizes changes) with the block below. Scope, constraints, and dependency rules still apply. Include the full “Describing optimization changes” section from `references/persistence.md` at the substitution below so the remote worker receives the history and Go requirements even without this skill directory.

```
<remote-worker>
You are running detached, in your own JJ workspace. The orchestrator uses the exact result bookmark and reported evidence. Run JJ commands with cwd set to the absolute workspace root you target.

Base: commit {base_sha} from bookmark {optimization_branch}. Before changing anything, verify that your workspace is dedicated to this run and at that exact tree (an empty @ with sole parent {base_sha} is aligned). If a clean dedicated workspace is at a different base, fetch the named bookmark with `jj git fetch` from {remote}, verify the full ID, and start an empty child with `jj new {base_sha}`. If ownership, cleanliness, colocation or the base cannot be verified, stop and report it. Use existing verified isolation first. If new baseline and candidate workspaces are needed, follow the coordinator-provided Workspace ownership and lifecycle instructions (dated, stable names in local .tmp, `jj workspace add --colocate`, verify `jj git colocation status` from the created root); return their identities and evidence to the coordinator.

{change_description_guidance}

After implementing the hypothesis, verify the exact diff against {base_sha} includes only mutable scope, then use `jj describe -m "<message composed from the standards above>"` on the candidate. Capture the experiment number and hypothesis in the message. Record its full commit ID as `head_sha` and measure PAIRED on this machine with the unchanged harness:
1. Baseline: use a verified workspace on {base_sha}, run `{measurement_command}` {sample_count} time(s), and record every sample.
2. Candidate: use the exact verified `head_sha` tree, run the same command the same number of times, and record every sample.
Alternate baseline and candidate runs when {sample_count} > 1. Never edit the measurement command, its working directory, or any file in the immutable scope; a changed harness makes your result unusable.

Verify the candidate still matches `head_sha` and that `result.yaml` is available as a new result-only path. On a clean child of `head_sha` (`jj new "$head_sha"`), write `result.yaml` alone at the workspace root with exactly this shape:
  experiment: {iteration}
  base_sha: {base_sha}
  head_sha: <the candidate commit's SHA>
  machine: <a stable identifier for this machine or worker>
  measured_at: <ISO 8601>
  baseline:  { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  candidate: { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  correctness: <checks you ran and their results, or "none">
Include the harness's per-case `cases` object and any cost, tokens, or latency fields in each snapshot only when the harness emits them; do not compute them yourself.
Describe the marker change using the same message guidance. Verify its sole parent is `head_sha` and its diff is only `result.yaml`. Set the run-owned `{result_ref}` bookmark to that exact marker change, verifying ownership and the expected prior tip before any update, then push only that bookmark with `jj git push --remote "{remote}" --bookmark "{result_ref}"`. Do not push to {optimization_branch} or any other bookmark.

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
| `{workspace_root}` | Verified absolute local experiment workspace root | The working directory of the local worker |
| `{base_sha}` (remote only) | Full commit ID at the verified optimization bookmark at dispatch | The commit the worker must start from and measure as baseline |
| `{optimization_branch}` (remote only) | `optimize/<spec-name>` | Named so the worker knows what not to push to |
| `{result_ref}` (remote only) | `optimize-exp/<spec-name>/exp-<NNN>` | The branch the worker pushes; the orchestrator fetches it to collect |
| `{remote}` (remote only) | Verified authorized JJ remote name | The source of the base and destination of the result |
| `{change_description_guidance}` (remote only) | Describing optimization changes, `references/persistence.md` | Include the full section, along with Workspace ownership and lifecycle, in the remote prompt |
| `{measurement_command}` (remote only) | Spec `measurement.command` (+ `working_directory`) | Run verbatim; the harness is immutable |
| `{sample_count}` (remote only) | `1` for the exploratory pair in `ladder` mode; `repeat_count` for `repeat`; `1` for `stable` | Paired samples per side; `decide.mjs` may ask for more via a follow-up dispatch |

## Notes

- Pass the filled template directly as the native OpenCode subagent prompt. Only `remote` adds the measure-and-report delta.
- Keep `{recent_experiment_summaries}` concise -- 2-3 lines per experiment, last 10 only. Do not include the full experiment log.
- The worker should NOT read the full experiment log or strategy digest. It receives only what the orchestrator provides.
