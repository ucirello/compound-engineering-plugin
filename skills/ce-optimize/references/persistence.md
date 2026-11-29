# Persistence: the rules, the checkpoints, and resume

Read this before Phase 0 and follow it for the whole run. The body states the invariant and names the six checkpoints; this file carries the rules that implement them, the state root, the checkpoint table, the file layout, the wait record, and the resume procedure.

### Core Rules

1. **Write each experiment result to disk IMMEDIATELY after measurement.** Not after the batch, not after evaluation, IMMEDIATELY. Append the experiment entry to the experiment log file the moment its metrics are known, before evaluating the next experiment. This is the #1 crash-safety rule.

2. **VERIFY every critical write.** After writing the experiment log, read the file back and confirm the entry is present. This catches silent write failures. Do not proceed to the next experiment until verification passes.

3. **Re-read from disk at every phase boundary and before every decision.** Never trust in-memory state across phase transitions, batch boundaries, or after any operation that might have taken significant time. Re-read the experiment log and strategy digest from disk.

4. **One experiment, one log entry.** Append a new experiment entry on its first measurement. Later ladder samples for that same experiment update that entry's metrics and outcome in place so a crash can resume the ladder without losing samples or duplicating the hypothesis. Distinct `comparisons` pairings accumulate on that same entry; in-place updates must not replace a previously persisted distinct pairing. Never rewrite a different experiment's samples or gate values. Outcome, `best`, and `hypothesis_backlog` are also updated in place at batch evaluation (CP-4). Do not rebuild the file from memory.

5. **Per-experiment result markers for crash recovery.** Immediately after each local measurement, write a marker under the experiment workspace's ignored `.tmp/rocketclaw/ce-optimize/`. On resume, inspect the recorded paths to recover measured experiments not yet logged.

6. **Write the strategy digest after every batch, before generating new hypotheses.** The agent reads the digest (not its memory) when deciding what to try next.

7. **Never present results to the user without writing them to disk first.** The order is: measure -> write to disk -> verify -> THEN show the user. Not the reverse.

### The State Root

`<state-root>` is the directory that holds the run's ledger. Resolve it once, in Phase 0, by the body's Execution Surface rule: when the harness names a durable state root, `<state-root>` is `<that location>/ce-optimize/<spec-name>/`, placed where that location's own conventions keep working state rather than user-facing documents; otherwise it is `.context/ce-optimize/<spec-name>/` in the repo checkout, which is gitignored and survives a local resume only on this machine. A run's root is wherever its log already is: never move a ledger mid-run, and a resume that finds the log at one root uses that root even when the other is now available. Give every subagent and worker the resolved path, not the rule.

Use the durable store, wake scheduler, and detached-worker service only when the OpenCode session exposes those native capabilities. A scheduler must provide result and deadline wakes; a detached-worker launch must return a receipt that identifies a pushed bookmark, store file, or delivered result. With no wake facility, the user's escalation is to schedule the printed resume invocation themselves.

When the harness shows the user a status surface for this run, write a one-line run status there at CP-4 and at each stop, in addition to the log.

### Mandatory Disk Checkpoints

These are non-negotiable write-then-verify steps. At each checkpoint, the agent MUST write the specified file and then read it back to confirm the write succeeded.

| Checkpoint | File Written | Phase |
|---|---|---|
| CP-0: Spec saved | `spec.yaml` | Phase 0, after user approval |
| CP-1: Baseline recorded | `experiment-log.yaml` (initial with baseline) | Phase 1, after baseline measurement |
| Approval recorded | `experiment-log.yaml` (`approval` section) | Phase 1.7, the moment the user approves |
| CP-2: Hypothesis backlog saved | `experiment-log.yaml` (hypothesis_backlog section) | Phase 2, after hypothesis generation |
| CP-3: Each experiment result | `experiment-log.yaml` (append on first measurement; update that entry on later samples) | Phase 3.3, immediately after each measurement |
| CP-4: Batch summary | `experiment-log.yaml` (outcomes + best + `run_state`) + `strategy-digest.md` | Phase 3.5, after batch evaluation |
| CP-5: Final summary | `experiment-log.yaml` (final state) | Phase 4, at wrap-up |

**Format of a verification step:**
1. Write the file using the native file-write tool
2. Read the file back using the native file-read tool
3. Confirm the expected content is present
4. If verification fails, retry the write. If it fails twice, alert the user.

### File Locations (all under `<state-root>`)

Anything the branch's readers need durably must be exported to a tracked path; the ledger does not travel with the branch from either root.

| File | Purpose | Written When |
|------|---------|-------------|
| `spec.yaml` | Optimization spec (fixed once the Phase 1 approval gate is cleared) | Phase 0 (CP-0) |
| `experiment-log.yaml` | Full history of all experiments, the approval record, and `run_state` | Initialized at CP-1, appended at first CP-3, updated on later samples and at CP-4 |
| `strategy-digest.md` | Compressed learnings for hypothesis generation | Written at CP-4 after each batch |
| `source-digest.md` | What experiment workers need to know about the target's material and current approach | Phase 2.1; rewritten only when a keep changes what it describes |
| `judge-cache.yaml` | Per-run judge results keyed by item content hash, so identical output is scored once (`references/experiment-log-schema.yaml`, JUDGE CACHE) | Phase 3.3, as each judge batch lands |
| `workspaces.yaml` | Run ID, verified source and original baseline, workspace ownership and creation records, disposal evidence and recovery bookmarks | Before workspace creation and as lifecycle state changes |
| `<workspace>/.tmp/rocketclaw/ce-optimize/result.yaml` | Per-experiment local crash-recovery marker, outside the candidate diff | Immediately after measurement, before CP-3 |

### Workspace ownership and lifecycle

Use [JJ's workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) from the absolute target roots. Detect existing isolation first via `jj workspace root`, the current registration, and OpenCode's workspace association. Reuse a verified dedicated workspace for the same run and role; preserve its name and bookmarks. Keep user and harness-owned isolation untouched and honor the harness's supported adoption and lifecycle controls. If the required isolation or colocation cannot be verified, stop at the affected step without resetting, renaming, or recreating existing state.

For a new run workspace (coordinator, experiment, or comparison), record the run's local date once, a meaningful lowercase kebab-case slug (for example `optimize-search-exp-003`), the chosen workspace name and absolute destination, the role, ownership, and the exact full base commit ID in `workspaces.yaml`. Use `YYYYMMDD-<slug>` as both workspace name and destination basename under the surviving source workspace's `.tmp/rocketclaw/ce-optimize/workspaces/`. Normalize a supplied name without double-prefixing. Check both JJ registrations and the destination (including dangling symlinks); suffix collisions with `-2`, `-3`, etc. Persist and read back the selection before creation, and reuse it across retries or resumes. Do not claim a colliding or partially created workspace without verifying its ownership. If a harness provides new workspace isolation, require its native path to produce the same colocated JJ workspace contract and record its lifecycle ownership; if it cannot, report a compatibility blocker.

```bash
(cd "$source_root" && jj workspace list -T 'name ++ "\t" ++ root ++ "\n"')
(cd "$source_root" && jj workspace add --colocate --name "$workspace_name" --revision "$base_commit" "$workspace_path")
(cd "$workspace_path" && jj git colocation status)
```

Verify explicit colocated status, the exact registered name and canonical path, the repo association, and that the fresh `@` is empty and its sole parent is the recorded base. Verify the local `.tmp/` path is ignored and stays under its workspace root. Then record verification before dispatch. Reproduce local `.env*` files other than `.env.example` when authorized for the measurement, without exposing them in prompts or copying them to remote workers. Copy the files or directories declared in `parallel.shared_files` as well: relative inputs retain their source-root-relative paths and absolute inputs use their basename if explicitly authorized. Resolve paths and check containment and symlinks on the destination; reject traversal, metadata, source-as-destination, or conflicting preexisting content. Record each destination for later inspection and verify copies before use. Keep local credentials and untracked shared inputs out of the candidate and result diffs; do not overwrite differing tracked files. Use approved port parameterization separately; a retry reuses verified copies and existing work instead of resetting the workspace.

**Disposal (also used at wrap-up).** Remove only explicitly disposable, authorized, run-owned JJ workspaces that no pending operation or user still references. Stop workers and measurement processes first, leave the workspace, and use native OpenCode session movement to move any attached session to a surviving workspace before removal. From that surviving absolute root, verify the exact name and recorded absolute path against both the ownership ledger and `jj workspace list`; if either cannot be proved, leave it in place. Follow the harness owner’s lifecycle authority. For kept work, verify the intended changes match the integrated commit and that it is reachable from the optimization bookmark. Preserve recovery bookmarks for candidate or rejected combination snapshots and verify them before removal. Copy/read back result markers, relevant diagnostics, and integration or disposition evidence outside the workspace and verify the log entry. In the target workspace run `jj status`, inspect `jj diff --summary` and conflicts, and compare a filesystem inventory (including hidden files outside JJ/Git metadata) with `jj file list -r @` so ignored and untracked content is accounted for. JJ snapshots tracked working-copy state at removal; files left untracked or ignored are not protected. Preserve any unrecognized or non-disposable content and block removal if it cannot be accounted for.

Only when those checks pass, run `(cd "$surviving_root" && jj workspace remove "$workspace_name")`. Verify the exact name is absent from `jj workspace list` and the absolute directory is gone (`! -e` and `! -L`). Record both observations. If either check fails, retain what remains and report the blocker; never force-delete or use another removal command. `jj workspace forget` is only for authorized unregister-only requests that preserve files. Bookmark deletion is separate; preserve best, archive and recovery bookmarks and any refs still needed.

### Describing optimization changes

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing each candidate, integration, harness, result-marker or report message, read the full guide and compare several full subjects and bodies from the verified relevant history head (the actual optimization base, candidate parent, or report parent as appropriate). For example: `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`. Compare prefixes, casing, tense, subject/body separation, wrapping, and issue-reference placement. Repository-local instructions and actual syntax win; apply compatible Go guidance to clarity and structure. If no history exists, follow explicit project/user rules and the Go guidance.

Go source guidance (illustrative, not a required repository template):

> Commit messages, also known as CL (changelist descriptions), should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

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
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

### The Approval Record

The Phase 1 approval is a user decision the log records so that a resume, including an unattended wake, does not re-ask it. Write `approval` the moment the user approves, before Phase 2 starts, with the fields the log schema names: the time, the SHA-256 of the saved `spec.yaml` bytes, and the caps in force (`stopping.*`, `metric.judge.max_total_cost_usd`, `execution.max_concurrent`). The record is valid while the spec digest and every recorded cap match the spec on disk. A record that is absent or no longer matches means the Phase 1 gate is presented again; the answer is a new record.

The baseline and every logged experiment were measured under the spec that was approved, so what changed decides what still stands. When the change leaves how those measurements were produced untouched (a cap, or a holdout or calibration added to a spec that lacked one), the measurements stand and approving the new spec continues the run. When anything that produced them differs (the metric, the measurement command, the scope, the comparison), the measurements no longer describe this spec: while the log holds no hypothesis backlog and no experiments, go back through Phase 1 so the baseline matches the new spec; once it holds either, the spec is fixed for the run, so restore the approved spec or take Fresh start (Phase 0.4). Say which of the two applies when presenting the gate.

### The Wait Record and Ticks

Phase 3 runs as ticks (`references/loop.md`). Before ending a turn with work outstanding, verify the ledger with `run_state.status: waiting` and each pending receipt's result location and on-arrival action in `run_state.pending_waits`.

Automatic resumption requires registered wakes for pending results and a timer wake at the wall deadline, even if no worker ever returns. Record the deadline timer in `pending_waits` too. The deadline is `phase3_started_at` plus `stopping.max_wall_hours`; a resume never resets it. If either result delivery or the deadline wake cannot be secured, continue an attached wait only while this session can enforce that deadline. Otherwise hand back the verified checkpoint, tell the user monitoring is paused, and print the resume invocation. Record unavailable wakes as such; do not claim automatic monitoring. Never fake a wait with a foreground sleep or an unmanaged detached process.

Write and verify `run_state` whenever a wait is registered or cleared and at CP-4. It also carries `active_seconds` (time spent inside ticks), `phase3_started_at` (the calendar anchor), the completed `tick` count, and `status` (`running`, `waiting`, `blocked`, `final`). Use `blocked` when progress needs an external change other than an outstanding result or a manual resume; report the blocker instead of spinning.

**User-runnable resume syntax.** Print `/ce-optimize <state-root>/spec.yaml` as inline code with the resolved state path.

### On Resume

A wake, a scheduler fire, or a manual re-run re-enters here. When Phase 0.4 detects an existing run:
1. Read the experiment log from `<state-root>`. It is the ground truth. Check the wall deadline before resuming work or re-registering a wait. If it has passed, persist any already-arrived results and go to Phase 4 without waiting for missing results or integrating candidates
2. Read `workspaces.yaml` and verify workspace identities before scanning recorded `.tmp/rocketclaw/ce-optimize/result.yaml` paths for missing results. Check a verified legacy workspace's top-level `result.yaml` when applicable. For legacy runs without ownership records, recover readable markers only when the experiment identity is verified; do not infer disposal authority from directory names. Reconcile an interrupted bookmark advance against its persisted expected prior tip, candidate ID and evidence. If it already landed as intended, finalize the log; if the prior tip still matches, resume the pending step; an unexpected tip is a blocker.
3. Recover any measured-but-unlogged experiments. The recovered first CP-3 entry copies `opportunity` from the hypothesis backlog as of dispatch; `result.yaml` holds metrics only, so a missing forecast stays unrecorded rather than being reconstructed from the result
4. Collect every `run_state.pending_waits` item whose result has arrived, by the shape recorded for it, and persist each at CP-3. An item whose result has not arrived stays pending; an item whose wake is gone follows The Wait Record and Ticks above, including its manual-resume fallback
5. Continue as the SKILL.md body's resume rule directs. Skip the work the log proves finished, and re-enter any gate whose record is absent or no longer matches

---
