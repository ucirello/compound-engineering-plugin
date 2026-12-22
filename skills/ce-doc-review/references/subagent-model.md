# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names the default tier. In OpenCode use `opencode.models` to resolve available chat-model IDs and variants when an override is permitted. Use the native subagent tool; model discovery is not permission to override.

The user's live request, then applicable project instructions, then role configuration, then the default tier determine the desired model. A request can name the tier, prompt asset, or all reviewers. Apply that intent only within host model-selection rules. In particular, if the host requires an explicit user model request, omit the optional `model` argument unless the user made that request. Ordinary reviewers can inherit when suitable; disclose any unmet requested model or effort in Coverage. An inherited same-model reviewer never fulfills a required different-model route.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Use the `opencode` entry for ordinary reviewers; the cross-model pass resolves its own keys in `references/cross-model-review.md`. A field the entry leaves out keeps the default tier's value. Ignore a field that is not a string. Pass effort only when the native tool can apply the exact variant; otherwise say in Coverage that the effort was not applied.

**Refused model.** If an override is rejected as unavailable or unsupported before launch, an ordinary reviewer may start once without it when inheritance satisfies its review contract. Report the rejected override and any advertised alternatives. A required fixed or different-model route remains incomplete if unmet. Do not retry a permission denial. Distinguish model-argument rejection from a denial of delegation, a missing tool, or a depth or concurrency limit.
