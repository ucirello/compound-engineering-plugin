# Reading ce-work's structured return (LFG step 2)

LFG's SKILL.md lets only a valid `status: complete` return advance; every other status or malformed return stops the pipeline. This file defines how to validate a complete return: what the route binding means, which fields are required, what the verification evidence must contain, and the one recovery invocation.

## Missing-owner blocked return

When `ce-work` cannot re-read the reference file that defines its return after it has already created partial state, it returns a reduced blocked result from its SKILL.md. Accept that reduced result as a valid terminal blocker, not as a malformed complete return. It contains `status: blocked`, `plan_path`, `run_id` when known, `changed_state`, `blockers`, and `recovery_path`. Preserve those recovery facts and stop; the complete-return field inventory below does not apply to this failure shape.

## What each route outcome means

`ce-work` resolves model intent using its `references/worker-model.md` and blocks unmet requirements. Read `implementation_model_binding` and the unit receipts. A purported complete result that cannot substantiate a required model, effort, route, or independence still stops as blocked; report the requested and actual route/model, any unverified identity, and the failure or fallback reason. A completed `prefer` fallback may continue to step 3 after disclosing those facts. Fallback alone does not warrant another implementation invocation.

## What `status: complete` must carry

Verify that implementation work was performed: files were created or modified beyond the plan. Require `status`, `plan_path`, `changed_files`, `u_ids_attempted`, `u_ids_completed`, `verification_results`, `verification_evidence`, `source_kind`, `source_digest`, `settled_decision_conflicts`, `behavior_change`, and `standalone_shipping_skipped: true`. The source fields must identify the same plan authority that entered the implementation run. `source_digest` is the digest the controller recorded, or null on a native run. On a one-pass statement, `plan_path` is null, `source_kind` is `prompt`, and `u_ids_attempted` and `u_ids_completed` are empty arrays. A recovery invocation repeats the statement unchanged in place of the plan path. Evidence and conflict fields are present on every complete return; empty arrays are valid when their conditions did not occur.

Also require the fields that record which route actually ran: `implementation_model_binding`, `requested_route`, `actual_route`, `requested_model`, `actual_model`, `requested_effort`, `fallback_reason`, `run_id`, `unit_receipts`, `plan_checkpoint`, `blockers`, and `recovery_path`. These fields are required even when native execution makes some values `null`. Together they carry where the binding came from, requested-versus-actual identity, fallback, the durable run, per-unit process/integration/verification/commit state, checkpoint disclosure, blockers, and recovery. A resumed return must carry the same `run_id`; never treat resume as permission to start a new unit or a second LFG shipping run.

## The work must be committed

Before step 3, confirm the return's `changed_files` are committed so the exact range includes all implementation-owned files. If any are not, commit only those verified paths using the scoped JJ commit and message rules in `references/review-followup.md`.

## Verification evidence

When `behavior_change: true`, `verification_evidence` must name the relevant units/tasks, existing tests inspected, tests added/changed or used unchanged, red failure or characterization evidence when applicable, verification run, and any deliberate test exception. Do NOT decide the test strategy inside LFG; the evidence is ce-work's contract.

Also read `settled_decision_conflicts` from the return: blocker-routed entries arrive as `status: blocked` and stop the pipeline. **Record any proceeded-and-flagged entries**: they must reach step 6's lasting record of unapplied findings and step 9's PR-description context, since later review may not rediscover them.

## The one recovery invocation

If `behavior_change: true` but `verification_evidence` is missing or too vague to show how behavior was protected, invoke `ce-work` once more for reconciliation. Reuse the same `implementation_model:<compact-json>` carrier when one existed and the same plan path or statement. With a safe non-null `run_id`, add `implementation_run:<safe-id>` with the exact value from the first return. For `actual_route: inline` with `run_id: null`, repeat the original invocation once without the run carrier, using `ce-work`'s same-source idempotency check. For a delegated run without a safe ID, block; do not discover or restart a worker. The recovery inspects already-implemented work and fills missing evidence without reimplementing. If it still lacks coherent evidence, stop and report the missing fields.
