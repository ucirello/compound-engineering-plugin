# Return to Caller

Read this when input triage enters Return-to-Caller Mode. Read it again immediately before returning only if its full text is no longer in context, as after a compaction. Input triage owns and validates the invocation grammar (`references/input-triage.md` parses the mode token and carriers). This file defines every field of the summary you return, the evidence rule for `status: complete`, how a repeated run recovers without reimplementing, and the standalone work you must not do here: simplify, review, PR, CI, and babysitting.

In this mode `ce-work` performs implementation and local verification only — including mid-implementation Phase 2 "Simplify as You Go" — then returns a structured summary instead of running the standalone shipping tail (final simplify, review, PR, CI). It still makes the canonical commit for each completed unit, as Phase 2 directs; the caller commits only what remains. A work statement counts as one unit, so commit it before returning. When the plan ships as several PRs, build every unit on one branch anyway; the caller splits the work into PRs, so `references/multi-pr-delivery.md` does not apply here. The summary is the last thing this mode writes. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the summary.

Return:

- `status`: `complete`, `blocked`, or `failed`
- `plan_path`: the plan's path, or `null` for a work statement. For a work statement, read "the plan" in this file as the statement.
- `changed_files`
- `u_ids_attempted`
- `u_ids_completed`
- `verification_results`
- `verification_evidence`: one entry per attempted behavior-bearing unit, plus any non-behavioral unit where tests were intentionally skipped. Each entry states the unit/task, `behavior_changed`, `existing_tests_inspected`, `tests_added_or_changed`, tests used unchanged, red failure or characterization observed when applicable, verification commands/results, and any exception reason. For units executed by subagents, this entry is assembled from each worker's returned evidence, not reconstructed from the diff — the red-before-implementation observation exists only in the worker's report.
- `implementation_model_binding`: the resolved one-run model intent and provenance, or `null` when there was no binding
- `requested_route` and `actual_route`: intended route and actual native path (`inline` or `subagent`), kept separate when fallback occurred
- `requested_model` and `actual_model`: the model that was requested and the model identity the route's receipt reports as served (`unverified` when the route supplies no trustworthy receipt)
- `requested_effort`: the reasoning effort requested for the native worker, or `null` when none was requested
- `fallback_reason`: `null` when none, otherwise the observed route-unavailable or substitution reason
- `run_id`: durable run identifier, or `null` only if no run was created
- `source_kind` and `source_digest`: receipt's exact implementation source (`plan` for a plan; `prompt` for a bare prompt or work statement)
- `unit_receipts`: route, model, native attempt state, integration, verification, canonical-commit and cleanup state for each attempted unit
- `plan_checkpoint`: disclosed accepted plan checkpoint if authorized and recorded, otherwise `null`
- `blockers`: every named blocker, or an empty list when none remain. Stop before every in-scope unit is complete only for a named blocker; a finished intake or a progress point is not one.
- `recovery_path`: the verified run/workspace location when recovery remains; otherwise `null`
- `settled_decision_conflicts`: conflicts with `session-settled:`-labeled KTDs or Key Decisions encountered during implementation — each entry names the labeled entry, the evidence, and how it was routed (proceeded-and-flagged vs blocker); empty when none
- `behavior_change`: whether behavior-bearing code changed
- `simplified_through`: present only when a phase-boundary `ce-simplify-code` pass ran; the commit SHA its latest pass covered, as `references/implementation-loop.md` records it. Omit the field otherwise.
- `standalone_shipping_skipped: true`

Read the stored run and unit receipts before reporting completion. When native execution had no binding or fallback, leave `implementation_model_binding`, `requested_route`, `requested_model`, `requested_effort` and `fallback_reason` null; still record the actual route, run and verification evidence. Unknown serving identity is `unverified`, never guessed. Required model, route, or independence an attempt did not satisfy keeps status incomplete.

Return `status: complete` only when behavior-bearing work has verification evidence or a deliberate exception. Before returning it, re-open the plan and re-check its active units, Verification Contract, and Definition of Done against the diff, because context may have been compacted to a summary that dropped detail. Remove code left over from approaches that did not pan out. If a previous return-to-caller run implemented code but omitted evidence, a later same-plan return-to-caller run should use the idempotency check to inspect the existing work, complete the evidence, and return without reimplementing.

Model routing (`references/execution-engines.md`) applies only to implementation. Neither the host nor workers open a PR, run standalone shipping, or skip required local checks.
