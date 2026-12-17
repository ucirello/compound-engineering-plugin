# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names the role's preferred tier. Resolve concrete model IDs through OpenCode's model catalog when native selection is allowed. The orchestrator keeps its session model.

If the user's or project's active instructions or the live prompt name a model for this subagent, that is the intended route instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Apply the model permission rule below before passing an override.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `"$workspace_root/.rocketclaw/config.local.yaml"`, then `"$workspace_root/.rocketclaw/config.yaml"`. Use the active absolute JJ workspace root, verified as described in `SKILL.md`; skip checkout configuration when there is no workspace. Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Use the `review_subagents.opencode` map for all local reviewers. Its optional string `model` and `effort` fields override the default tier; omitted fields retain their defaults. Apply effort only when native dispatch supports it; disclose unapplied configured effort in Coverage. Cross-model pins are resolved separately in `references/cross-model-review.md`.

**Model permission and fallback.** When the host reserves model overrides for an explicit user model request, omit the optional model argument unless the user made that request. Use an inherited model only if it can meet the lane's requirements. A model-argument availability rejection can be recovered once with a plain inherited dispatch for a suitable local reviewer; permission denials are never retried. In Coverage name any configured tier, model or effort that could not be applied, including the rejection when observed. Record an unmet fixed or required different-model lane as incomplete. Separate native contexts using the same model establish local reviewer independence only; they cannot satisfy a cross-model lane.
