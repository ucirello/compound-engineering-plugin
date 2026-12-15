# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Permission and selection.** This skill requests native OpenCode subagents for the roles it names. That satisfies a user-or-skill delegation rule. It does not override a hard prohibition, missing tool, or actual denial. Model permission is separate: if the host requires an explicit user model request, omit model and effort overrides without that request, even when repository config sets them. Use inherited-model delegation when it can perform the role. A distinct review context can supply a second reading, but an inherited or otherwise same-model read never supplies different-model corroboration.

**Default tier.** Use the spawning step's intended tier when a choice is authorized: session model for an inherited role, a balanced model for a mid-tier role, and a cheap capable model for a single trivial judgment. Use `opencode.models` to verify the provider/model and any effort setting before requesting an override. If the catalog or an applicable override is unavailable, use the inherited model when suitable. Record unmet fixed-route requirements and lost different-model independence in Coverage.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps host names to entries with optional string `model` and `effort` fields. Use the `opencode` entry for native OpenCode delegation, subject to the permission rule above. A missing field keeps the step's default. Pass effort only when the native tool accepts it; report unapplied configured effort in Coverage.

**Refused model.** When the spawn is refused because the requested model or effort is not available, spawn that subagent once more with no model or effort override, so it inherits the session model. Do not try a different model. Say in Coverage which model was refused and, when the error lists them, which models the host offers. A spawn refused because the host is at its active-agent limit is not this case; the spawning step's own capacity handling covers it.

**Denied delegation or nesting.** A nesting-depth denial is a separate access limit, not a model or concurrency failure. Check the effective OpenCode configuration; the installed plugin does not merge global settings or override a higher-precedence source. Use only the fallback the current stage allows (focused adversarial failure stays Not ready; validator infrastructure failure leaves verification gates unresolved). Never launch a different harness, shell worker, or another subagent to bypass a native denial. Record the actual error and lost coverage.
