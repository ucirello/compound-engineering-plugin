# Choosing the model for a reviewer

The orchestrator keeps the session model. Native delegation and model override have separate permissions. Discover OpenCode's native model search (`opencode.models` where exposed) and the live subagent tool signature. Use the catalog's exact provider/model IDs and advertised variants, formatted as the tool documents (for example, `provider/model#variant` for a `model` field that accepts that form). Do not guess options or use another interface to bypass tool policy.

Use an explicit user or active project instruction first, then the configured `review_subagents.opencode` route, then the role's default tier in `dispatch.md`. The route map's optional string fields are `model` and `effort`; leave preferences for other hosts untouched. A missing field keeps the corresponding default preference.

<!-- ce-config-layers:start -->
Resolve ordinary RocketClaw YAML keys from `.rocketclaw/config.local.yaml`, then `.rocketclaw/config.yaml` under the enclosing JJ workspace (`jj root`, from that workspace's absolute root). Missing files are skipped. Ignore status does not affect resolution. The first active value wins: empty or invalid scalars fall through, while a present list or map, including an empty one, replaces the whole key. `docs_root` is `config.yaml` only. Outside JJ, skip checkout settings.
<!-- ce-config-layers:end -->

If the API does not accept overrides, the host prohibits them, or no suitable default-tier ID is advertised, omit the override and use the inherited session model only where that satisfies the review. If a preferred default model or variant is refused before start, try once with inheritance when allowed and suitable. Record the observed refusal and effective route or any unapplied effort in Coverage. If an explicit or required model or effort cannot be used, report the missing route and incomplete coverage. Never switch a cross-model peer to inheritance and call it independent; its route and recovery follow `cross-model-review.md`.
