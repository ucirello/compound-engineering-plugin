# Choosing the model for a spawned subagent

The coordinator keeps the session model. Resolve a worker's desired model or tier in order: live user/model instructions, active project instructions, checkout `review_subagents`, then the dispatch step's editorial tier. `review_subagents.opencode` is the checkout entry for native reviewers, with optional string `model` and `effort` fields. Preserve the other harness entries as configuration data; they do not dispatch a native primary reviewer. Discover actual supported models with OpenCode's model catalog; do not guess IDs or effort arguments.

<!-- ce-config-layers:start -->
**Resolve ordinary checkout YAML keys from the two repo files.**

- **Read** `.rocketclaw/config.local.yaml`, then `.rocketclaw/config.yaml` from the verified absolute target workspace root (`jj workspace root`). Skip missing files. Outside a workspace, skip checkout configuration.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Delegation and model-override permission are separate. Where a host requires an explicit user request to pass `model`, a tier, project instruction, or configured route alone does not authorize it. Omit unsupported or unauthorized arguments and inherit the session model only if it can satisfy the review. Record any unapplied tier, model or effort in Coverage; required choices that cannot be met leave coverage incomplete.

If a native spawn rejects a preferred model or effort, report the actual rejection and available alternatives if the runtime lists them. Retry once without those arguments only when inheritance still meets the review's requirements. Do not substitute a different model for a required pin or treat same-model reviews as cross-model evidence. Follow the separate handling in `references/dispatch.md` for permission, concurrency, nesting, and tool availability.
