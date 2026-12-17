# Choosing the model for an OpenCode subagent

The spawning step names its default tier: inherit for designated session-tier reviewers, use a balanced mid-tier for ordinary reviewers, and the cheapest capable tier for trivial skip judgment. Look up actual IDs in the host's model catalog. The orchestrator keeps its current model.

A live user choice or active instruction naming a model for this role wins, then configured `review_subagents.opencode`, then the default tier. Optional string `model` and `effort` fields take precedence independently; absent or invalid fields retain the role default.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Skip missing files. Ignore rules do not change resolution.
- **Win** with the first active value. Empty scalars are unset; an invalid scalar falls through. A present list or map, including an empty one, replaces the entire key.
- **Do not** apply this layering to `docs_root`, which is shared-file only.
<!-- ce-config-layers:end -->

Call the native OpenCode subagent tool. Explicit reviewer requests from this skill satisfy a user-or-skill dispatch gate; never retry unconditional denies. Model overrides have separate authorization: if the tool requires a live user request specifying a model, omit the optional argument when it is absent. Use a host-supported effort/variant only. Report configured effort, pinned model or tier when it could not be applied. For an unavailable model, retry the ordinary lens with inheritance once only when it preserves the required coverage; no alternate provider or silent substitution. Same-model review can be independent of the parent context, but does not meet a cross-model requirement. Actual depth/capacity problems, missing tools, and permission denial follow the separate handling in `dispatch-reviewers.md`.
