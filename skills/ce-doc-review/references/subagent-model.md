# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The step that requests the subagent names its default tier. Resolve a permitted override through `opencode.models` to a currently advertised `provider/model` and supported variant. The catalog describes model availability; it does not grant override permission or prove which model served a response.

If the user's or project's active instructions or the live prompt name a model for this subagent, that model takes precedence over the default tier. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. This determines the requested model, subject to the host's separate override permission.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Resolve `<repo-root>` with `jj workspace root` from the absolute project directory; skip the config layers when no JJ workspace exists. Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Only `review_subagents.opencode` applies in OpenCode, and it applies to every local subagent this skill spawns. Cross-model peers use their separate fixed-route config. A field the entry leaves out keeps the default tier's value; ignore fields that are not strings. Pass a variant or effort only when the native tool supports it and the catalog advertises it for the requested model. If the configured effort was not applied, say so in Coverage.

**Permission and fallback.** `references/dispatch.md` checks delegation permission and depth separately. If model override is forbidden without an explicit user model request and none exists, omit `model` and any variant override; use inheritance for a permitted local reviewer when it satisfies the lens. If an allowed model or effort is rejected as unavailable, retry that local reviewer once with inheritance only if the lens can still be covered and no fixed model is required. Do not substitute another model. Record the refused or unapplied choice and any resulting coverage gap; distinguish model rejection from delegation denial or capacity. A configured or requested fixed model that cannot be used remains unsatisfied; never count inherited review as a distinct model or as satisfying the fixed route.
