# Experiment Worker Prompt Template

This template is used by the orchestrator to dispatch each experiment to an OpenCode-native subagent or a supported native detached worker. Variable substitution slots are filled at spawn time.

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
7. When done, run `(cd "$target_workspace_root" && jj diff --stat)` from your verified absolute workspace root so the orchestrator can see your changes
8. If you discover you need an unapproved dependency, note it and stop

Focus on implementing the hypothesis well. The orchestrator will measure and evaluate the results.
</instructions>
```

## Delta for `execution.backend: remote`: measure and report

A remote worker has its own checkout on its own machine, so the orchestrator cannot measure its tree. In the same prompt, replace the local-only prohibitions on measuring and committing (in the opening paragraph and instructions 4–5) and the local closing line with this block. Scope, constraints, and dependency rules are identical. Include the full [Change descriptions](loop.md#change-descriptions) instructions verbatim in the worker brief.

```
<remote-worker>
You are running detached, on your own checkout. Use the verified absolute target workspace root for each JJ command. The orchestrator sees the result you report and the exact revision you make available.

Base: exact commit {base_sha} from bookmark {optimization_branch}. Fetch from the verified remote if necessary, and verify you have that exact commit and a clean, owned working copy. An empty @ directly above {base_sha} is ready; otherwise start a new change with `jj new` at that exact commit only in a clean owned workspace. If the exact base or safe isolation cannot be verified, report the blocker.

After implementing the hypothesis, commit your mutable-scope changes only. Use the supplied Change descriptions instructions (including reading the full Go guide and recent full subjects and bodies from the verified base). The message describes the hypothesis and its implementation for this spec and iteration. Verify the committed candidate is based on {base_sha}, report its full commit ID as `head_sha`, and measure PAIRED on this machine using the immutable harness as-is:
1. From a clean owned workspace at the exact {base_sha} tree, run `{measurement_command}` {sample_count} time(s), recording each sample.
2. Run the same command the same number of times against the exact candidate tree, recording each sample.
Alternate baseline and candidate runs when {sample_count} > 1. Never edit the measurement command, its working directory, or any file in the immutable scope; a changed harness makes your result unusable.
Use clean working copies for each side; if separate workspaces are needed follow the Local workspace procedure in `references/loop.md` for explicit colocated creation and verification. Additional samples for a known `head_sha` measure that exact candidate rather than generating a new diff.

Then write `result.yaml` at the repo root of your checkout with exactly this shape:
  experiment: {iteration}
  base_sha: {base_sha}
  head_sha: <the candidate commit's SHA>
  machine: <a stable identifier for this machine or worker>
  measured_at: <ISO 8601>
  baseline:  { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  candidate: { gates: {...}, metrics: { <name>: { aggregate: <n>, samples: [...] } }, diagnostics: {...} }
  correctness: <checks you ran and their results, or "none">
Include the harness's per-case `cases` object and any cost, tokens, or latency fields in each snapshot only when the harness emits them; do not compute them yourself.
If root-level `result.yaml` is already project data at the candidate, stop and report the result-ref protocol conflict. Commit the new marker alone in a change directly on `head_sha`, using the same Change descriptions instructions and the verified candidate as the history anchor. The message describes the recorded measurements and identifies the experiment. Verify the result tip has `head_sha` as its sole parent and adds only `result.yaml`. With push authority, create the exact assigned `{result_ref}` as a bookmark at that tip and push only it with `jj git push --remote <verified-remote> --bookmark <assigned-result-ref>` from the worker's absolute workspace root. Do not move or push {optimization_branch}. Use the assigned separate receipt ref for follow-up samples where a new tip would otherwise replace an existing result; never overwrite another worker's ref. If the authorized native transport supplies a store file or message instead, deliver the marker and exact verifiable candidate identity through that transport.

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
| `{base_sha}` (remote only) | Full JJ commit ID of the verified optimization bookmark at dispatch | The commit the worker must start from and measure as baseline |
| `{optimization_branch}` (remote only) | `optimize/<spec-name>` | Named so the worker knows what not to push to |
| `{result_ref}` (remote only) | `optimize-exp/<spec-name>/exp-<NNN>` | The branch the worker pushes; the orchestrator fetches it to collect |
| `{measurement_command}` (remote only) | Spec `measurement.command` (+ `working_directory`) | Run verbatim; the harness is immutable |
| `{sample_count}` (remote only) | `1` for the exploratory pair in `ladder` mode; `repeat_count` for `repeat`; `1` for `stable` | Paired samples per side; `decide.mjs` may ask for more via a follow-up dispatch |

## Notes

- Pass the filled template as the native subagent prompt. Only `remote` includes the measure-and-report delta; include the necessary workspace lifecycle instructions if it needs extra isolation.
- Keep `{recent_experiment_summaries}` concise -- 2-3 lines per experiment, last 10 only. Do not include the full experiment log.
- The worker should NOT read the full experiment log or strategy digest. It receives only what the orchestrator provides.
