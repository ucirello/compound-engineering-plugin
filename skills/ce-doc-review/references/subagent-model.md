# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names the default tier. Use `opencode.models` to resolve authorized model choices to exact available `provider/model` IDs and check supported reasoning variants; discovery itself does not grant override permission.

Resolve intent from the live user request or active project instructions, then the configured model for the role, then its default tier. A model can be named by tier or prompt-asset name. Host permission is separate: if overrides require an explicit user model request, configuration, project instructions and skill-defined tiers do not suffice. Omit the optional `model` argument and use suitable inherited-model reviewers. Report any unapplied model or effort in Coverage; a fixed route or required different-model review that cannot be satisfied is incomplete, not verified.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (discover the absolute root with `jj workspace root` from the target workspace). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Use the `review_subagents.opencode` entry for every OpenCode subagent. The optional string `model` and `effort` fields override their respective defaults as intent. Ignore non-string fields. Pass only supported, permitted model and effort arguments; otherwise say in Coverage what was not applied.

**Refused model argument.** When the tool rejects an unsupported model or effort argument before dispatch, retry once without overrides only when inheritance meets the review contract. This is a corrected invocation, not a retry of an actual permission denial. Report the rejected model/effort and any available choices named by the runtime. Do not substitute for an explicit fixed model or treat inherited same-model reviewers as cross-model evidence. Classify depth and concurrency separately under `references/dispatch.md`.
