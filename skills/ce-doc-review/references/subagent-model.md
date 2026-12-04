# Choosing the model for a spawned subagent

This rule resolves the desired model and reasoning effort for local reviewers, the lite reviewer, checks, leaves, and validators. Cross-model reviewers also follow the fixed-route rules in `references/cross-model-review.md`. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The step that spawns the subagent names its default tier. Legacy compatibility mappings: Codex's `spawn_agent` default is `gpt-6.1-terra` with `reasoning_effort: high` for every tier; Antigravity's `invoke_subagent` uses `inherit` for session-model subagents (`pro` only when explicitly requested for complex work), `flash` for mid-tier and multi-step extraction, and `flash_lite` only for trivial single-judgment checks, with no `effort` argument. OpenCode uses its native subagent tool and the step's tier.

Resolve desired behavior from the live user request and active project instructions first, then the configured role below, then the default tier. A model can be named by tier, prompt asset, or for the subagents being dispatched. Resolve actual OpenCode IDs and available variants with `opencode.models` (or the read-only `opencode models` listing); prefer the current provider when it has a suitable model for a tier preference. Never guess an ID or variant.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root` from the target project directory). Missing files are skipped. Ignore rules do not change resolution. Without a JJ workspace, skip checkout configuration.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Use the `opencode` entry for local reviewers; never import another harness's settings as an active route. A missing or non-string field keeps the default tier's value. Antigravity's fixed tier enum is retained for compatibility.

**Override permission is separate from delegation.** If the host requires an explicit user model request for an override, omit the optional `model` argument and any unauthorized effort selection unless that request exists. A skill, configured tier, or project preference does not supply that permission. If the native tool has no per-dispatch model or effort field, use an already-configured generic subagent whose native selection is permitted and matches the request, or use a suitable inherited model for local reviewers. Do not improvise a field or change OpenCode configuration during review. Name any unmet requested model, tier, or effort in Coverage. Separate same-model contexts may count as separate local reviewers. They do not satisfy a required different-model pass or a fixed model/route; report those requirements as incomplete when unmet.

**Rejected model argument.** If an allowed override is rejected as unavailable or unsupported, a local reviewer may start once with no override if a suitable inherited model is sufficient. Name the rejected model/effort and any alternatives the error listed in Coverage; do not silently swap a pin. Do not treat permission denial, active-slot backpressure, nesting depth, or missing tools as model rejection. A fixed cross-model route follows the separate recovery contract in `references/cross-model-review.md`.
