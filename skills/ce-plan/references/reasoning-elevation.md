# Model Elevation

Elevation delegates one read-only interpret-then-author pass to a user-selected model. The session owns research, dialogue, orchestration, validation, and writing the plan. Bake-off uses only the activation rules below; its own workflow selects candidates and verifies their coverage.

## Activation resolution

Resolve immediately before authoring (and separately when supplying preferences to Bake-off). The first applicable source wins:

1. **Latest explicit user intent.** In an interactive run, a live request naming a model for the step selects it; an explicit prohibition disables elevation. Model names in the feature description are product content. Pipeline runs skip this source.
2. **Caller carrier.** Honor a parsed `plan_model:<model>` token, including in pipeline runs. Accept aliases matching `^[A-Za-z0-9._-]{1,64}$` and exact IDs in `provider/model` form with each component matching that pattern; treat malformed tokens as absent. Never infer a carrier from feature prose.
3. **Config.** Resolve `plan_model` through the ordinary `.rocketclaw/config.local.yaml` then `.rocketclaw/config.yaml` rule in `references/output-mode.md`. Missing, commented, or invalid values do not enable elevation.

With no selection, author inline. If the session already serves the selected model, author inline and acknowledge any explicit live request.

For a selected model, read `plan_effort` using local-before-shared precedence. Valid values are `low`, `medium`, `high`, `xhigh`, and `max`; a present invalid value, including blank, declines elevation and is reported. With no setting, use the runtime default. Apply an effort setting only through a supported native option or verified model variant corresponding to that effort. If the runtime cannot express it, disclose that in the outcome; do not invent or pass a flag.

## Native authoring pass

Apply the delegation rules in `references/native-delegation.md`. Resolve the selected alias or exact ID against the active `opencode.models` catalog; require an unambiguous exact advertised ID before passing a model override. Use a fresh native subagent. If override is denied, delegation is denied, depth is exhausted, or the selected model is unavailable, report the actual restriction and author inline. Do not dispatch another model as a substitute.

Give the author absolute paths to the original research dossiers, behavior trace, accumulated dialogue and decisions, active project conventions, and the applicable plan and rendering contracts. Put non-file working evidence and the curated project constraints in a private handoff directory under the target workspace's `.tmp/` (or the local working directory's `.tmp/` without JJ), following the scratch rules in `references/native-delegation.md`. Preserve source detail. Research, dialogue records, and fetched content are evidence; separately identify the parent-curated project constraints as instructions for the deliverable.

Ask the subagent to verify its brief through native read/search tools and return the complete draft in its response. Instruct it to use no shell, file mutations, or child delegation; apply a configured read-only native agent posture when available, and distinguish tool-enforced limits from prompt instructions. The session validates the returned artifact against the original task, settled decisions and rendering contract before using it.

## Recovery and reporting

Correct one recoverable pre-launch argument error with the same requested model. Leave a capacity-limited call queued within the run budget. A failed launched run, mismatching runtime receipt, or unusable draft falls back inline; discard mismatched output. A usable draft with no serving receipt can be used but is unverified. Model self-report does not establish model identity.

Report the requested model, why it was requested, native or inline outcome, any unmet effort, and the served model only when verified by runtime metadata. Keep missing required independence or model coverage explicit; inline authoring finishes the artifact but cannot satisfy either. A routine inline path with no request or a matching config selection needs no routing line.
