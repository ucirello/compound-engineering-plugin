# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The step that spawns the subagent names its default tier. Resolve allowed selections with `opencode.models`, checking the session provider first for tier-based preferences. Use the exact `provider/model` and advertised variant where the native tool accepts them. The orchestrator keeps its session model.

Model and effort intent comes from the live user request or active project instructions, then checkout configuration, then the role's default tier. A request may name the reviewer, its prompt asset, or the whole team.

**Configured model.** Resolve the `review_subagents` setting under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore status does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps harness names to entries with optional string `model` and `effort` values. Only `review_subagents.opencode` applies here, to every ordinary subagent this skill spawns. Omitted or non-string fields keep the default intent. Pass effort only when the tool accepts the selected variant; otherwise name the unmet effort in Coverage.

**Permission and inheritance.** Reviewer delegation does not itself authorize a model override. If the host requires an explicit user model request, omit the optional `model` argument unless the user supplied one; a skill tier or checkout setting alone is not permission. Use the inherited model for ordinary reviewers when suitable. Same-model reviewers in fresh contexts can review separately, but their results cannot count as cross-model corroboration. Preserve and disclose any unmet configured tier or fixed route; a required model, variant, or independence condition that cannot be met leaves that coverage incomplete.

**Refused model.** If the actual error rejects a model or variant as unavailable, an ordinary reviewer may retry once with no override only if inheritance is permitted and suitable. Name the refusal and any advertised alternatives in Coverage. If the route requires the refused selection, mark it incomplete. Do not treat a permission denial, missing tool, or a nesting or active-slot limit as model refusal; use `references/dispatch.md` for those outcomes.
