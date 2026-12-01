# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names its default tier in OpenCode. When an override is permitted, resolve exact provider/model IDs and available variants using `opencode.models`.

The user's or project's active instructions and the live prompt can specify a model by tier, prompt-asset name, or dispatch. A configured role outranks the default. These are preferences until the host permits selection: if the host requires an explicit user model request, skill and configuration preferences do not satisfy that requirement. Omit `model` (and any optional model variant/effort override) when disallowed and use a suitable inherited reviewer where the contract permits; disclose any unmet tier, pin, or required route in Coverage. Separate inherited-model reviewers are independent contexts, but cannot establish cross-model independence.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two workspace files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`, run from the absolute target workspace root). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps harness names to entries with optional `model` and `effort`; use `opencode` for native local dispatch. A missing field keeps the default tier's intent, and non-string fields are ignored. Pass an effort only when permitted and supported by the tool and model variant; otherwise report that it was not applied.

**Refused model.** When the tool specifically rejects the model argument or variant, and delegation itself is permitted, retry a local reviewer once without the override if the inherited model can satisfy the review. Say in Coverage which choice was refused and, when listed, which models the host offers. A required exact route remains incomplete without it. Permission, depth and active-agent-limit errors follow the separate dispatch rules. The cross-model pass follows its own exact-route and bounded recovery rules.
