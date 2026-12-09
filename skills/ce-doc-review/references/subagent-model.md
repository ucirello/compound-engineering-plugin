# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names its default tier. For compatibility, the Codex mapping is `gpt-6.1-terra` with `high` effort for all roles. The Antigravity mapping is `inherit` for session-model roles (`pro` only when explicitly requested for complex work), `flash` for mid-tier and multi-step extraction, and `flash_lite` for trivial single-judgment checks, with no separate effort. These mappings describe tier intent; execute reviewer dispatch through OpenCode.

If the user's or project's active instructions or the live prompt name a model for this subagent, that is the desired model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two workspace files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Resolve the absolute workspace root with `jj workspace root` from the absolute target project directory. Outside JJ, use the absolute local project directory. Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with optional `model` and `effort`. Apply the `opencode` entry to local reviewers. An omitted field keeps the default tier's value; a non-string field is ignored. Resolve supported model IDs and variants through `opencode.models` or `opencode models` before passing a permitted override. Use an effort only through a supported tool argument or model variant.

**Permission and fallback.** Delegation permission does not imply model-selection permission. If the host requires a live explicit user model request, a skill, project preference, or config does not grant the override: omit model/effort and use the inherited model for a permitted reviewer when it can satisfy the review contract. When the tool rejects an unsupported optional model or effort before launch, retry once without either override for a suitable inherited-model reviewer. Do not retry a delegation denial or a depth error. Name any unapplied model or effort and the observed reason in Coverage, including advertised options when the error lists them. A separate same-model reviewer can independently cover a local persona; it cannot stand in for a required fixed model or different-model pass. Name that coverage as incomplete when an exact requirement cannot be satisfied.
