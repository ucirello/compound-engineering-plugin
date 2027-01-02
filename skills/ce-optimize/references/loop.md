# Phases 2-3: hypotheses and the optimization loop

Read this before generating hypotheses and follow it for the whole loop. The SKILL.md body states the dependency pre-approval gate (the check that stops the run until the user has approved new dependencies) and the stopping criteria. This file carries hypothesis generation, batch selection, experiment dispatch, result collection and persistence, batch evaluation, the state update, the tick boundary, and the cross-cutting concerns. `<state-root>` is the run's ledger directory resolved in Phase 0 (`references/persistence.md`).

## Phase 2: Hypothesis Generation

### 2.1 Analyze Current Approach

Read the code within `scope.mutable` to understand:
- The current implementation approach
- Obvious improvement opportunities
- Constraints and dependencies between components

When the baseline recorded `worst_cases`, read them. They show where the current approach fails and are one source of hypotheses, beside the code, attribution, and prior learnings. They do not limit the search: a hypothesis may replace the approach instead of fixing those cases.

Write `source-digest.md` in the run's scratch directory once, now. It holds what an experiment worker needs to know about the material the target works on (evaluation data, corpora, large inputs, and how the harness uses them) and about the current approach, short enough to include in every worker prompt. Each worker starts with an empty context, so without the digest every experiment pays to read that material again. Rewrite the digest only when a keep changes something it describes.

The next action is the cheapest executable step that would change what gets implemented. A locating measurement is one that finds where the cost actually sits (a profile, per-stage timing, a query count) rather than testing a change. It belongs in this phase when it is cheaper than an implementation experiment, would change whether a hypothesis is worth keeping or skipping, and can be taken. For a named workload's cost, the locating measurement is attribution: shares by stage, query, or call. Take it before an implementation experiment when the Phase 1 baseline total cannot say which hypothesis is worth keeping and those same conditions hold. The baseline total stays the scoring reference; the shares only decide what to try. A scored variant space does not require a performance profile: rubric evidence decides what to try, and numerical benefit may stay unknown.

Do not treat the implementation backlog as empty, and do not proceed to wrap-up, while a cheaper locating measurement can still be taken and would change whether a hypothesis is kept or skipped. If such a measurement would change that decision but cannot be obtained, wrap up and say what blocked it. Do not implement without that measurement.

Optionally read `references/agents/repo-research-analyst.md` and dispatch a generic native subagent seeded with that local prompt for deeper codebase analysis if the scope is large or unfamiliar. Do not dispatch a standalone agent by type/name. Apply the same mid-tier intent and model-selection permissions as Phase 0.3. Pass the active project and optimization context, request only question-specific scopes such as `patterns`, and go directly to current owning code. If the optimization cannot be scoped, allow one targeted root or workspace probe.

A generic subagent is one whose whole brief is the prompt you send it. When the host's subagent tool makes you name an agent, use only a name you have seen the host list, and list its agents before the first dispatch if you have not. Pick the plain one that adds no role of its own, which still counts as a generic subagent. Never pick a specialist, such as a reviewer or worker agent, whose own role prompt, output format, or tool limits would replace or narrow your prompt.

### 2.2 Generate Hypothesis List

Generate an initial set of hypotheses. Each hypothesis should have:
- **Description**: what to try
- **Category**: one of the standard categories (signal-extraction, graph-signals, embedding, algorithm, preprocessing, parameter-tuning, architecture, data-handling) or a domain-specific category
- **Priority**: high, medium, or low as a summary label
- **Required dependencies**: any new packages or tools needed
- **Opportunity**: the log schema's `opportunity` record (estimate or explicit unknown)

Include user-provided hypotheses if any were given as input.

Record an `opportunity` on every hypothesis using the log schema before implementation. Connect whatever observed cost or rubric evidence exists to the expected change in the target metric, with units, a comparison baseline, and the assumptions behind the estimate. Prefer a supported range or upper bound over a point estimate. If the benefit or the cost share cannot be estimated, record it as unknown and name the cheapest measurement that would resolve the uncertainty. A subjective priority score is not a measured benefit. The `priority` field does not rank the backlog.

An unknown opportunity may sit on the backlog. It is not a runnable implementation experiment while a cheaper locating measurement would change whether it is kept or skipped.

The backlog contains the credible opportunities supported by current evidence, not a required number of ideas. Rank by expected target benefit, confidence, implementation and measurement cost, and behavioral risk. Persist and verify the ranked opportunities and estimates at CP-2. Follow the SKILL.md body's reporting rule when you tell the user the findings that explain the chosen direction. The full backlog remains available on disk.

### 2.3 Dependency Pre-Approval

The SKILL.md body states this gate. A dependency the user does not approve stays in the backlog, is skipped in batch selection, and comes back at wrap-up. Record its outcome on each hypothesis as `dep_status: approved` or `needs_approval`, which is what batch selection reads.

### 2.4 Record Hypothesis Backlog (CP-2)

**MANDATORY CHECKPOINT.** Write the initial backlog to the experiment log file and verify. CP-2 is incomplete until each hypothesis in that write carries its opportunity record.
```yaml
hypothesis_backlog:
  - description: "Remove template boilerplate before embedding"
    category: "signal-extraction"
    priority: high
    dep_status: approved
    required_deps: []
    opportunity:
      workload: "notification-clustering fixture"
      baseline: "CP-1 baseline"
      evidence: "judge rubric: boilerplate dilutes embeddings; no profile"
      expected_benefit: "unknown; cheapest resolve: one judged stripped-vs-current sample"
      confidence: "low: unmeasured"
      cost_and_risk: "small edit; judge sample; no new deps"
  - description: "Try HDBSCAN clustering algorithm"
    category: "algorithm"
    priority: medium
    dep_status: needs_approval
    required_deps: ["scikit-learn"]
    opportunity:
      workload: "notification-clustering fixture"
      baseline: "CP-1 baseline"
      evidence: "algorithm family untried on this fixture"
      expected_benefit: "unknown; cheapest resolve: one exploratory run after dep approval"
      confidence: "low: unmeasured"
      cost_and_risk: "new dependency scikit-learn; judge sample"
```

---

## Phase 3: Optimization Loop

This phase runs in ticks until a stopping criterion is met. One tick is one batch: select (3.1), dispatch (3.2), collect and persist each result as it lands (3.3), evaluate (3.4), update state (3.5), check the stopping criteria (3.6). The tick boundary is the only place a turn may end with work outstanding; what that requires is stated there. A tick reaches the tick boundary after 3.6, or earlier at any step that cannot go further until results arrive for receipts recorded in `run_state.pending_waits` and has nothing else it can do first. An early crossing leaves the rest of the tick undone. It writes `run_state` with the in-tick time not yet counted added to `active_seconds`, and it leaves `tick` unchanged. When the awaited results land, the resumed turn continues the same batch at the step that was waiting. It does not select a new batch at 3.1. In a session with no wake capability, ticks follow one another in this session exactly as batches did before, and nothing in this file asks you to do anything else.

### 3.1 Batch Selection

Select hypotheses for this batch:
- Build a runnable backlog by excluding hypotheses with `dep_status: needs_approval`
- A hypothesis is not runnable while a cheaper locating measurement would still change whether it is kept or skipped
- If `execution.mode` is `serial`, or the current decision needs to attribute a cost change to one lever, force `batch_size = 1`
- Otherwise, `batch_size = min(runnable_backlog_size, execution.max_concurrent)`, further capped by `execution.max_experiments_per_tick` when the spec sets it
- Shrink the batch until its estimated worker and judge cost fits every configured spend cap (3.6). If not even one experiment fits, stop with that criterion
- Select by the ranked expected benefit, confidence, cost, and risk above; the priority label does not decide order. Category diversity breaks remaining ties.

When a cheaper locating measurement can be taken and would still change whether a hypothesis is kept or skipped, take that measurement and update the backlog before selecting a batch. Do not treat that state as an empty backlog.

When no executable next action remains, proceed to Phase 4 (wrap-up). An action is executable only if it can be taken now. A locating measurement that would change a keep-or-skip decision but cannot be obtained is a blocker, not a reason to keep the loop open. Wrap up and say what blocked it. Deferred dependencies are presented at wrap-up instead of the loop spinning forever.

### 3.2 Dispatch Experiments

The experiment's forecast is the backlog `opportunity` as of dispatch. Do not reconstruct it from later results. Copy that backlog value into the experiment entry at its first CP-3 write, including when that write recovers a `result.yaml` marker that has no forecast. Revised estimates for later experiments must not overwrite an earlier experiment's forecast. Missing forecasts in resumed legacy runs stay unrecorded.

For each hypothesis in the batch, dispatch according to `execution.mode`. In `serial` mode, run exactly one experiment to completion before selecting the next hypothesis. In `parallel` mode, dispatch the batch concurrently.

**Bounded dispatch.** Do not assume the host will accept all concurrent subagents at once; the active-subagent cap varies by host and profile and is independent of `execution.max_concurrent` (which caps worktrees, a separate budget). Queue the selected experiments, dispatch only as many as the host accepts, and when a capacity or active-agent-limit error appears, treat it as backpressure: retry the queued experiment after a slot frees rather than marking it failed. Mark an experiment failed only when dispatch fails for a non-capacity reason that survives correcting the invocation, or a successfully dispatched experiment errors/times out.

The Phase 3 blocks below each set `SKILL_DIR` inline as well (the loaded `ce-optimize` skill directory; see the Bundled scripts note in Phase 1). Shell state does not persist from Phase 1, so each block carries its own assignment.

**One dispatch recipe, per experiment.** The backend changes where the experiment runs and how its result comes back, not what the worker is told.

1. **Isolate.** For `worktree`, resolve the local optimization bookmark to the exact base commit and record it for the batch. Never run parallel experiments in the controller's working copy. Detect existing isolation first: on retry or resume, reuse a workspace only with verified ledger ownership, exact registration and path, and a verified base or recorded candidate. Recover any unlogged `result.yaml` before proceeding. Leave existing names and source bookmarks alone; retain unexpected state and stop instead of resetting or cleaning it.

   For a new workspace, capture the local `YYYYMMDD` date once and choose `YYYYMMDD-optimize-<spec-name>-exp-<NNN>`, for example `20261008-optimize-query-latency-exp-003`. Normalize any supplied slug without adding a second date prefix. Use that identity for both name and basename under `$workspace_root/.tmp/workspaces/`; check `jj workspace list` and the destination (including symlinks), appending `-2`, `-3`, etc. on collisions. Record the date, name, absolute path and base before creation; reuse the identity on retry or resume. For tool-managed isolation request that same dated identity and colocated JJ capability; respect its lifecycle and verify the result. If required naming or colocation is unavailable, report the blocker rather than replacing already provisioned isolation.

   Otherwise verify the parent is local and ignored, create that parent if needed, and use native [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace):
   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$workspace_name" --revision "$verified_base" "$experiment_root")
   (cd "$experiment_root" && jj git colocation status)
   ```
   Require a colocated status and verify the registered identity and exact path using `(cd "$workspace_root" && jj workspace list -T 'name ++ "\t" ++ root ++ "\n"')`. From the experiment root verify the working copy is empty directly above the recorded base. Adopt the absolute experiment root through the harness's supported workspace/session mechanism where available; at minimum require the worker to use that absolute root as cwd for repository commands and constrain edits to it.

   Copy the controller's `.env*` files other than `.env.example` and the explicitly declared shared files/directories (for example, database snapshots) into the verified new workspace. Check that source and destination paths resolve inside their respective roots, excluding repository metadata; preserve relative paths, do not follow links outside either workspace, and do not overwrite tracked or unexpected content. Report missing required inputs and copy failures before dispatch. Apply configured port parameterization through measurement environment variables.

   For `remote`, isolation is the worker's own checkout. Record `base_sha` from `(cd "$workspace_root" && jj log --no-graph -r "$optimization_bookmark" -T 'commit_id ++ "\n"')`, accepting exactly one resolved commit. Verify that the authorized remote and bookmark advertise that exact ID before dispatch; any needed push uses `jj git push` from the absolute controller root and requires push authority.
2. **Brief.** Fill the experiment prompt template (`references/experiment-prompt-template.md`): iteration number and spec name; hypothesis description and category; current best and baseline metrics; mutable and immutable scope; constraints and approved dependencies; the rolling window of the last 10 experiments as concise summaries; the source digest; and the current best's relevant `worst_cases`, from its kept entry or the baseline before any keep. For `remote`, append the template's measure-and-report delta with `base_sha`, the result ref `optimize-exp/<spec_name>/exp-<NNN>`, the measurement command, and the paired sample count the current ladder step needs.
3. **Dispatch** by `execution.backend`, then record the return shape.

| Backend | Dispatch | What returns |
|---|---|---|
| `worktree` | A native OpenCode subagent with the filled prompt and verified experiment workspace | The subagent's completion, with its edits in that workspace |
| `remote` | The detached-worker dispatch the body's Execution Surface names, with the filled prompt; when no such capability is in the tool list, use the `worktree` row for the whole run and log the fallback | A receipt naming the launch. The result is the pushed result ref (`result.yaml` at its root) or, when the host delivers results as a store file or terminal message, that file or message |

**Native delegation.** Honor the configured model/tier when OpenCode exposes it (`opencode models`) and the host permits explicit model selection. If overrides require an explicit user request, omit the model argument unless that condition holds. Use a suitable inherited model where the contract permits; log unmet requirements. Where the host permits user- or skill-requested dispatch, this recipe explicitly requests it. A missing tool, actual denial, model-selection rejection and exhausted nesting depth are separate blockers; classify the actual error. Never bypass one with another harness. Only a transient active-agent capacity limit is backpressure. If a prompt must be staged, use the workspace's local `.tmp/`.

**Return shape.** A dispatch returns either a **result** (the work is done and its edits are where the table says) or a **receipt** (a handle for work that will finish after this call returns). A result goes straight to 3.3. A receipt is a pending wait: record it in `run_state.pending_waits` as `references/persistence.md` specifies, including the observable that will carry the result and the action to take (collect it through 3.3), and verify the write before dispatching the next experiment. Collect a receipt's result when that observable arrives, never by polling in a foreground loop.

### 3.3 Collect and Persist Results

Persist a `comparisons` record for each distinct reference, candidate, and workload pairing used in a decision. Each side's identity must uniquely identify the bytes that were measured; a shared HEAD is not enough when the candidate is uncommitted. Record the workload, both snapshots, and the decision's uncertainty and correctness evidence. Standalone and integrated pairings stay distinct in this array; a later in-place update must not replace a previously persisted distinct pairing. A runner-up's contribution is its confirmed change against the branch it was added to, not its standalone gain. These records explain results. `decide.mjs` still makes the accept or revert decision, using the existing snapshot fields.

A measurement used to keep, skip, or claim a result names what bounds it. For a comparison, the bound is the threshold `decide.mjs` applied, the baseline spread the gain had to clear, and the sample count behind the decision. For a locating measurement, the bound is the most gain the measured cost share leaves possible. With no bound, the claim is inconclusive and does not justify the keep or the skip.

Process experiments as they complete: do NOT wait for the entire batch to finish before writing results. An experiment dispatched as a receipt completes when its recorded observable arrives; collect it through the same steps, then clear its `pending_waits` entry in the CP-3 write.

**Collecting a `remote` result.** From the absolute controller root fetch just the authorized result bookmark with `jj git fetch --remote "$verified_remote" --branch "exact:$result_bookmark"`. Resolve the fetched remote-tracking bookmark to the exact result tip, verify any ID named in the receipt, and read its marker with `jj file show -r "$result_tip" result.yaml`. For a store-file or message receipt, require equivalent proof of the exact candidate and marker commits before accepting its content. Accept only when `base_sha` equals the dispatched base, the result tip adds only `result.yaml` and its sole parent is `head_sha`, the candidate descends from `base_sha`, the commit range `base_sha..head_sha` touches only `scope.mutable`, and both `baseline` and `candidate` snapshots are present with the required objectives. Check each commit in the range as well as the cumulative diff so intermediate out-of-scope edits cannot be hidden. A result failing any of these is `error` with the reason, logged and closed like a failed measurement; never repair a worker's numbers. An accepted result replaces steps 1 and 2 below: the worker's paired snapshots are the measurement and its `result.yaml` is the marker (copy and read it back at `<state-root>/exp-<NNN>-result.yaml` so recovery does not depend on the remote ref). Continue from step 3 with the worker's `baseline` as the reference snapshot for `decide.mjs`, and record `machine` and `measured_by: worker` on the `comparisons` entry. A worker's `result.yaml` carries only the selection pairing, so a configured holdout answers a would-be keep with `next_measurement: holdout` exactly as for any other backend; that holdout is collected by the independent confirmation in 3.4, on the confirming machine, never by the worker that wrote the candidate. When `decide.mjs` asks for more selection samples (`add_sample`, `confirm`), re-dispatch the same worker (or a new one from the same `head_sha`) for that count; the entry stays one experiment.

For each completed experiment, **immediately**:

1. **Run measurement** in the experiment's worktree. Spend only the measurement the current decision needs (see Phase 1). When `stability.mode` is `ladder` and a smoke command is set, run that smoke check first. A smoke failure is terminally `degenerate`, and success proceeds to the first exploratory sample of `measurement.command` before comparison. Otherwise start with one exploratory sample. Pass `CE_OPTIMIZE_CENSOR_AFTER` to `measure.sh` only when elapsed wall time itself proves the candidate cannot become eligible, meaning every required objective is already hopeless, not merely the primary. Otherwise let measurement finish so other required objectives can still win, and let `decide.mjs` assess futility after the payload is complete.
   ```bash
   SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
   bash "$SKILL_DIR/scripts/measure.sh" "<measurement.command>" <timeout_seconds> "<worktree_path>/<measurement.working_directory or .>" <env_vars...>
   ```
   How many times a version is measured comes from the protocol recorded at `baseline.spread.protocol` in the log, not from a default read off the spec. Under `repeat`, measure that many times and keep every run as a sample, as in Phase 1. Under `stable`, measure once. A log with no `baseline.spread` predates that record: use the spec's own stability settings, and one run per version when the spec sets none.

2. **Write crash-recovery marker.** Immediately after measurement, write `result.yaml` in the experiment worktree containing the raw metrics. This keeps the measurement recoverable even if the agent crashes before updating the main log.

3. **Read raw JSON output** from the measurement script. When it reports per-case results, keep the worst few, with what went wrong, as `worst_cases` for step 7.

4. **Evaluate degenerate gates** (the cheap hard checks in `metric.degenerate_gates` that reject obviously broken output):
   - For each gate in `metric.degenerate_gates`, parse the operator and threshold
   - Compare the metric value against the threshold
   - If ANY gate fails, mark the outcome `degenerate` and skip judge evaluation. This saves money.

5. **If the degenerate gates pass AND primary type is `judge`**:
   - **Check judge independence before dispatching.** A judge must not have authored the hypothesis or run the experiment it is scoring, and must not see other judges' results. That independence is what makes these scores usable for the accept or revert decision. If the host exposes no way to dispatch judges as separate agents, do **not** score inline. Mark the experiment's outcome `error` with the reason (judges undispatchable), skip judge evaluation exactly as a failed degenerate gate does, and continue to the log-and-append step so the entry is still written to disk. An experiment stopped here never carries judge metrics, so it is not eligible to become `best` and does not enter the accept/revert comparison. It is unmeasured, not poor-scoring. Report the blocker and its effect on the run to the user.
   - Read the experiment's output (cluster assignments, search results, etc.)
   - Apply stratified sampling per `metric.judge.stratification` config (using `sample_seed`)
   - Group samples into batches of `metric.judge.batch_size`
   - **Judge cache.** Before filling a batch, hash each sampled item's bytes and look the hash up in `judge-cache.yaml` beside the experiment log. An item already scored in this run under this rubric reuses its cached result (scores, `reason`, `feedback`, `ambiguous`); only uncached items are dispatched, and their results are written to the cache as they land. When a version is measured more than once, key each entry by the measurement run number as well as the hash. The second and third scorings of a version are then fresh and never read the first one's result, while an item whose bytes did not change reuses the score its reference got in the same-numbered run, so unchanged output cannot win or lose a paired comparison by rescoring luck. Identical output is scored once per numbered run.
   - Fill the judge prompt template (`references/judge-prompt-template.md`) for each batch. Resolve `metric.judge.model` with `opencode models` and the Native delegation rules in 3.2. Judge independence requires a separate context; a suitable inherited model can satisfy that context requirement when overrides are unavailable, but cannot satisfy a separately required fixed or different-model route. Log and block an unmet required route as undispatchable.
   - Dispatch the `ceil(sample_size / batch_size)` judge sub-agents using the same bounded dispatch as Phase 3.2: queue them, dispatch to whatever concurrency the host accepts, and treat a capacity error as backpressure (retry the queued batch after a slot frees) rather than a scoring failure. These judge sub-agents are a separate budget from the experiment worktrees.
   - Each sub-agent returns structured JSON scores with a `feedback` string per item. A batch that comes back without `feedback` is re-dispatched once; persist what the second call returns. Store every item under the entry's `judge.items[]` with its `content_hash`; the digest reads that feedback in step 3.5.
   - Aggregate scores: compute the configured primary judge field from `metric.judge.scoring.primary` (which should match `metric.primary.name`) plus any `scoring.secondary` values
   - Keep the items that scored worst by `metric.primary.direction`, about five, with their `reason` as `worst_cases` for step 7
   - If `singleton_sample > 0`: also dispatch singleton evaluation sub-agents

6. **Compare with `decide.mjs`.** Invoke it only after the degenerate gates pass and the payload holds every required objective value, meaning the hard metrics from measurement and the judge scores when those were collected. The payload is the spec as loaded plus the baseline and candidate snapshots, the log's `baseline.spread` record under the key `spread`, and the log's `harness_validation` record. A log with no `baseline.spread` omits that key. The script then holds no gain to a spread and does not hold the selection pair to `repeat_count`; the holdout pair is still held to the spec's count. The script reads the nested spec (`metric`, `measurement.stability`) and decides eligibility, noise, and the ladder next step. A gain inside the recorded spread comes back `inconclusive`, and a would-be keep on fewer runs than the protocol's count comes back `promising` with `next_measurement: confirm`. Do not reconstruct a flattened payload, and do not re-derive the threshold in prose.
   ```bash
   SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
   NODE="$(for c in node nodejs; do command -v "$c" >/dev/null 2>&1 && "$c" -e '' >/dev/null 2>&1 && { echo "$c"; break; }; done)";
   [ -n "$NODE" ] || { echo "no working Node runtime on PATH (tried node, nodejs)" >&2; exit 1; };
   "$NODE" "$SKILL_DIR/scripts/decide.mjs" "<payload.json>"
   ```
   If that probe finds no runtime, do not invoke an empty command. Mark the experiment `error` with that reason and continue the batch. Use `decision` and `next_measurement`. Collect the requested measurement and repeat this sequence whenever `next_measurement` is not `none`. Do not keep a candidate until `next_measurement` is `none`. Record `inconclusive` and `censored` as those outcomes, not as `reverted`. Each extra sample belongs to this same experiment: write it onto the existing entry at CP-3, then decide again. Persist the returned `evidence` on the pairing's `comparisons` record; it says whether the gain cleared the spread, how many runs each side rests on, and who confirmed it.

   **Held-out confirmation.** When the spec configures a holdout, `decide.mjs` answers a would-be keep with `next_measurement: holdout` until the payload carries a `holdout` snapshot pair with the protocol's run count on both sides. Collect it then and not before: the holdout depends on the selection decision, so it is never dispatched alongside the selection measurement, however independent the two calls look. Scoring it early spends on candidates that would have been rejected anyway and puts held-out feedback in front of you before the next hypothesis. Run `measurement.holdout.command` (or, for a judge primary, the judge sample under `metric.judge.confirmation_seed`, drawn only from items of each output that the selection sample did not draw) on the reference and on the candidate under the same protocol as the selection pair, persist the pairing as `kind: holdout` in `comparisons`, and decide again. When the script asks for the holdout again because the pair has too few runs, measure the missing runs, add them to that same pair with every run kept as a sample, and decide again. The holdout result decides keep or not; it does not enter the digest, the rolling window summaries, or hypothesis generation. A holdout that does not confirm the gain withholds the keep; record the outcome the script returned.

   **Per-experiment diagnostics.** When the harness or the judge dispatch reports cost, tokens, or latency, record them under the entry's `cost`. When `measurement.per_case` is true, record the script's `regressions` on the entry. Neither changes the decision.

7. **IMMEDIATELY persist this experiment on disk (CP-3).** Do not defer this to batch evaluation. The durable unit is one log entry per experiment at `<state-root>/experiment-log.yaml`. After the first measurement, append that entry, including any `worst_cases`. After every later ladder sample for the same experiment, write the accumulated metrics and current outcome onto that same entry. Do not append a second entry for the same hypothesis, and do not rewrite a different experiment's samples. Write a decide terminal only when `next_measurement` is `none`. Until then the entry stays nonterminal, `promising` while the keep path still needs samples and `measured` otherwise (including an inconclusive result that still wants samples). When `next_measurement` is `none`, an eligible result stays `measured` until its diff is on the optimization branch; a non-eligible result gets the decide terminal (`reverted`, `inconclusive`, `censored`, `degenerate`). `kept` and `runner_up_kept` wait until that integration. The raw metrics are on disk and safe from context compaction.

8. **VERIFY the write (CP-3 verification).** Read the experiment log back from disk and confirm the entry just written is present. If verification fails, retry the write. Do NOT proceed to the next experiment until this entry is confirmed on disk.

**Why immediately + verify?** The agent's context window is NOT a durable store. Context compaction, session crashes, and restarts are expected during long runs, so results that exist only in the agent's memory are lost. The verification step catches silent write failures that would otherwise lose data.

### 3.4 Evaluate Batch

Every retained change must have earned its gain by doing the work the metric stands for. Before retaining any integration, including a runner-up, read the combined diff against the spec's `description` and `constraints`; a gain beyond the hypothesis's recorded opportunity upper bound calls for a slower read. A gain that comes from what the harness does not observe, or from breaking a `constraints` entry the harness does not check, is not a keep even though the gates, the ladder, and the holdout passed: revert it, record in the entry's `learnings` which observation or constraint the harness lacks, and carry that gap into the report. Closing the gap is a harness or spec change for a new run, not something this run patches.

After all experiments in the batch have been measured:

1. **Decide eligibility from `decide.mjs`, not from the primary metric alone.** An experiment is eligible when it improves at least one required objective beyond the configured comparison threshold and the recorded baseline spread, and does not violate any other required objective. When `metric.objectives` is absent, the primary is the only required objective. `inconclusive` is not a keep.

2. **Rank** the eligible experiments in the batch by the script's `rank_score` (primary relative gain when the primary moved; otherwise the strongest required-objective relative gain). Identify that winner as the experiment to keep. An eligible experiment may be kept even if the ranking primary did not move.

3. **Confirm a `remote` winner independently before the keep test.** A `remote` winner enters this step when the decision on the worker's pair is eligible and asks for nothing more than the holdout: `keep` with `next_measurement: none`, or `promising` with `next_measurement: holdout`. For that winner, one independent measurement owns both the confirmation and the holdout: obtain a pairing the candidate's author did not produce by fetching `head_sha`, inspecting the diff against `base_sha`, and measuring it paired on this checkout or through a fresh confirmation worker that did not implement it, at the full configured protocol. When the worker's decision asked for `holdout`, that same measurement also runs the holdout on the reference and the candidate. Persist each pairing in `comparisons` (`kind: standalone` for the confirmation pair, `kind: holdout` for the holdout pair), every one with the `machine` and `measured_by` that produced it. Run `decide.mjs` on the payload built from those independent snapshots, never from the worker's. When that decision is not `keep` with `next_measurement: none`, the experiment takes that decide terminal and the worker's own claim is recorded as unconfirmed. The same independence that makes judge scores usable makes a self-measured keep usable.

4. **If the winner's deciding result is `keep` with `next_measurement: none`: KEEP**
   - For a `remote` winner, the deciding result is the independent decision from step 3. For any other winner, it is the last `decide.mjs` result from 3.3.
   - A `keep` has already passed held-out confirmation when the spec configures one; an entry whose last decision is `promising` with `next_measurement: holdout` is not a keep until the holdout pair is collected and the script decides again
   - Inspect the exact candidate diff and materialize a conflict-free, mutable-scope-only JJ change. Isolate approved paths with `jj split` if needed, preserving incidental material separately; if no eligible diff remains, treat the experiment as non-improving. Describe the candidate from its absolute workspace with `(cd "$experiment_root" && jj describe -r "$candidate" -m "<message composed from the standards below>")`. The message records the hypothesis and the change it produced. A remote winner already has a candidate commit at `head_sha`; use that commit and leave the marker commit out.
   - If the candidate's sole parent is the exact optimization tip, advance the bookmark to the verified candidate. Otherwise use `(cd "$workspace_root" && jj duplicate "$candidate" --destination "$verified_tip")` to replay its diff on the current tip. Verify the resulting commit, parent, scope and absence of conflicts; if this changes the measured snapshot, take a fresh combined measurement before keeping it. Update the bookmark only after verification, with `(cd "$workspace_root" && jj bookmark move "$optimization_bookmark" --from "$verified_tip" --to "$integrated_commit")`. Align a clean controller as in Phase 0.5.
   - After integration succeeds, record the integrated commit and retire the winner's workspace under the safeguards in `references/wrap-up.md`. The integrated commit is the durable artifact.
   - This is now the new baseline for subsequent batches

5. **Check file-disjoint runners-up** (up to `max_runner_up_merges_per_batch`):
   - For each runner-up that also improved, check file-level disjointness with the kept experiment
   - **File-level disjointness**: two experiments are disjoint if they modified completely different files. Same file = overlapping, even if different lines.
   - If disjoint, prepare the runner-up change with the same scope and description rules, then duplicate it onto the exact new baseline using the command above. Measure that combined snapshot in the experiment workspace before moving the optimization bookmark. Run the same decide loop as step 3.3 against fresh samples; do not reuse standalone samples from the previous baseline. Collect further measurement whenever `next_measurement` is not `none`. Persist the combined pairing as `kind: integrated` on the same entry without replacing the standalone comparison.
   - Advance the bookmark only when the combined result is eligible and `next_measurement` is `none` (outcome: `runner_up_kept`); verify integration and then retire the workspace per `references/wrap-up.md`.
   - Otherwise leave the bookmark at the verified baseline, log "promising alone but neutral/harmful in combination" (outcome: `runner_up_reverted`), and retire the workspace only after preserving evidence and any required recovery references.
   - Stop after first failed combination

6. **Handle deferred dependencies.** Experiments that need unapproved dependencies get outcome `deferred_needs_approval`

7. **Close the rest.** Retire only disposable workspaces using `references/wrap-up.md`. A `remote` result bookmark may be deleted separately once its exact identity and ownership are verified, its log entry and `result.yaml` copy in `<state-root>` are read back, and no references or recovery needs remain. `kept` and `runner_up_kept` are only for diffs on the optimization branch. Eligible candidates that were not integrated become `not_selected`. Leave `inconclusive`, `censored`, and `degenerate` as `decide.mjs` returned them.

#### Compose optimization change descriptions

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before describing any candidate, result marker, report or other run change, read the full Go guide and inspect several complete recent subjects and bodies from the history relevant to that change:

```bash
(cd "$target_workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Resolve the anchor from the candidate's verified base, the marker's candidate parent, or the report's optimization tip as appropriate. Compare prefixes/package names, casing, tense, subject/body separation, wrapping and issue-reference placement. Project instructions and observed local syntax win over Go guidance; use compatible Go advice for clarity and structure. If there is no history, use explicit project/user rules and Go guidance without asserting precedent.

Go source guidance, including an illustrative example (never a required repository template):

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

### 3.5 Update State (CP-4)

**MANDATORY CHECKPOINT.** By this point, individual experiment results are already on disk (written in step 3.3). This step updates aggregate state and verifies.

1. **Re-read the experiment log from disk.** Do not trust in-memory state. The log is the source of truth.

2. **Finalize outcomes.** Update experiment entries from the step 3.4 evaluation (mark `kept`, `reverted`, `runner_up_kept`, etc.). Write these outcome updates to disk immediately.

3. **Update the `best` section** in the experiment log if a new best was found. Update the running spend totals there too: judge spend, and the estimated spend of the whole run, which counts experiment workers, judges, and research subagents. Use the usage the host reports where it reports any, estimate the rest from the work dispatched, and record which parts are estimates. Write to disk.

4. **Write strategy digest** to `<state-root>/strategy-digest.md`:
   - Categories tried so far (with success/failure counts)
   - Key learnings from this batch and overall
   - Failure patterns that recur across `worst_cases`, and which ones the current best still shows
   - Remaining opportunities, their supporting evidence, and whether current measurements still support their estimates; mark stale estimates for reassessment before selecting them
   - Current best metrics and improvement from baseline
   - **Failure themes:** the recurring `feedback` strings from the current best's `judge.items[]` (or its failing `cases` when `measurement.per_case` is set), grouped by what is wrong, each with a count and one representative item. Selection-sample items only; holdout items never enter the digest

5. **Generate new hypotheses** based on learnings:
   - Re-read the strategy digest from disk (not from memory)
   - Read the rolling window (last 10 experiments from the log on disk)
   - Do NOT read the full experiment log -- use the digest for broad context
   - Start from the failure themes: a theme with a count worth acting on becomes at most one hypothesis that addresses the theme, with the representative item as its evidence. A rule per failing item is not a hypothesis; it is the pattern that overfits the selection sample
   - After a keep on a cost target, re-measure how the cost divides among the parts before adding implementation hypotheses only when the keep leaves the current shares unable to say whether the next hypothesis is worth keeping
   - Add new hypotheses to the backlog and write the updated backlog to disk

6. **Write the updated hypothesis backlog to disk.** The backlog section of the experiment log must reflect newly added hypotheses and removed (tested) ones.

7. **Write `run_state`.** Add the in-tick time not yet counted to `active_seconds`, increment `tick`, set `status`, and preserve all outstanding waits in `pending_waits`, including the deadline timer (`references/persistence.md`).

**CP-4 Verification:** Read the experiment log back from disk. Confirm: (a) all experiment outcomes from this batch are finalized, (b) the `best` section reflects the current best, (c) the hypothesis backlog is updated, (d) `run_state` reflects this tick. Read `strategy-digest.md` back and confirm it exists. Only THEN proceed to the stopping criteria check.

**Checkpoint: at this point, all state for this tick is on disk. If the agent crashes and restarts, it can resume from the experiment log without loss.**

### 3.6 Check Stopping Criteria

Stop the loop as soon as any one of these holds. Two clocks are involved: `run_state.active_seconds` counts time spent inside ticks since Phase 3 started, summed across ticks and excluding time spent waiting; `run_state.phase3_started_at` anchors calendar time. In a single uninterrupted session the two clocks read the same.

- **Target reached**: `stopping.target_reached` is true and the current best meets every declared required target (`decide.mjs` `target_reached` on the current-best snapshot). When `metric.objectives` is absent, that is the single `metric.primary.target` if set. Do not stop for a primary-only hit while another required target is still unmet.
- **Max iterations**: total experiments run >= `stopping.max_iterations`
- **Max active hours**: `run_state.active_seconds` (not time since the invocation, not time spent waiting) >= `stopping.max_hours`
- **Wall-clock backstop**: calendar time since `run_state.phase3_started_at` >= `stopping.max_wall_hours`. No wake extends it. A wake that fires after it has passed collects any arrived results, then goes to Phase 4.
- **Spend cap reached**: the spend already recorded plus the estimated cost of the next dispatch would pass a configured cap: `metric.judge.max_total_cost_usd` for judge spend, `stopping.max_total_cost_usd` for whole-run spend. A cap limits spend; it does not trigger after spend passes it. Check it before every dispatch that costs money, including Phase 2 research and each batch with its judge passes, not only at this step
- **Plateau**: no improvement for `stopping.plateau_iterations` **consecutive** experiments
- **Manual stop**: the user interrupts. Save state, then go to Phase 4.
- **No runnable hypothesis left**: no executable next action remains

If none is met, cross the tick boundary.

**Tick boundary.** Check the wall deadline before crossing, including an early crossing while results are missing. At or after the deadline, persist already-arrived results and go to Phase 4 without waiting or integrating candidates. Otherwise, with experiment receipts pending, apply `references/persistence.md` (The Wait Record and Ticks) to continue an attached wait, park with bounded automatic resumption, or hand back a manual-resume checkpoint. Resume the same batch at its waiting step. With no experiment receipts pending, start the next tick at 3.1; a deadline timer alone is not an experiment to wait for.

### 3.7 Cross-Cutting Concerns

**Dispatch failure cascade**: Track consecutive failures of an optional configured model route. After 3 consecutive execution failures, disable that route for the remaining experiments and log the switch to suitable inherited-model dispatch if the route is optional. Report a required route as unavailable. Do not retry denied operations or treat exhausted nesting depth as transient backpressure.

**Error handling**: Classify a failed measurement from what `measure.sh` actually signaled. The censored stderr marker (with exit 125) is `censored`. Exit 124 is `timeout`. Any other non-zero exit (including 125 without that marker) is `error`. Log that outcome with the error message, revert the experiment, and continue the batch.

**Progress reporting:** follow the SKILL.md body's reporting rule. Base any reported improvement on persisted, verified measurements, distinguish preliminary from confirmed results, and state what was measured and any limits on the claim. Batch counts and cumulative scoring cost remain in the log for wrap-up. Report them to the user during the run when they affect a decision.

**Crash recovery**: See the Persistence Discipline section. Per-experiment `result.yaml` markers are written in step 3.3. Individual experiment results are appended to the log immediately in step 3.3. Tick-level state (outcomes, best, digest, `run_state`) is written in step 3.5. On resume (Phase 0.4), the log at `<state-root>` is the ground truth. Scan for any `result.yaml` markers not yet reflected in the log, then collect any pending wait whose result has arrived.

---
