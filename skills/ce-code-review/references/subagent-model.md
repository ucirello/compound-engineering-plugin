# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Delegation, model selection, and remaining nesting depth are separate.** This skill explicitly requests native subagents for its selected reviewers, trivial-PR judgment, cross-model peer, validator and finish leaves. If the host permits delegation when the user or an applicable skill explicitly asks, this request qualifies without another approval. An unconditional prohibition, unavailable tool, or permission denial applies. Never bypass it through shell or another harness.

Use `opencode.models` to check available model IDs and variants only as allowed. If a host requires a live explicit user model request to pass the optional `model` argument, omit it without such a request even when a skill, project instruction, or config suggests a tier. Use the inherited model where suitable, and disclose unmet fixed tiers or distinct-model requirements. Same-model separate reviewers preserve reviewer separation, not cross-model independence. Any model directive below is subject to these rules.

Check effective depth and its configuration sources with `opencode debug paths` (or `opencode debug paths config` for the config directory) and the runtime config inspection for the consuming project, including higher-precedence sources. Deep delegation needs `experimental.subagent_depth` at least 3 in the user's actual OpenCode configuration; package installation alone does not apply that setting. Check the remaining nesting at the dispatch site: configuration does not prove a given launch has capacity. Use the tool error to distinguish nesting exhaustion, active concurrency, model rejection, forbidden delegation, and missing tool. Only retry an available and permitted dispatch within its normal bound. Use allowed inline or parent-coordinator fallback only when the workflow permits it; record missing independence and required coverage.

**Default tier.** The step that spawns the subagent names its default tier. In Codex (the host whose subagent tool is `spawn_agent`), the default tier for every subagent is instead `gpt-6.1-terra` with reasoning effort `high`, passed as the spawn's `model` and `reasoning_effort`. That replaces the step's tier, including a step that would otherwise run the subagent on the session model or a cheaper tier. In Antigravity (the host whose subagent tool is `invoke_subagent`), pass the tool's accepted `Model` tier for the step's role: `inherit` for session-model subagents (use `pro` only when explicitly requested for complex work), `flash` for mid-tier and multi-step extraction subagents, and `flash_lite` only for trivial single-judgment checks such as single-shot skip triage; omit `effort`, which `invoke_subagent` does not take.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Only the entry for the current harness applies, and it applies to every subagent this skill spawns. A field the entry leaves out keeps the default tier's value. A field that is not a string is ignored. On a host whose subagent tool accepts only a fixed tier enum (such as Antigravity's `inherit`, `pro`, `flash`, `flash_lite`), configure one of those values rather than a raw model ID. Pass an effort only when the spawn tool takes one; otherwise say in Coverage that the configured effort was not applied.

**Refused model.** When the spawn is refused because the requested model or effort is not available, spawn that subagent once more with no model or effort override only when delegation is allowed and the inherited model satisfies the role. Do not try a different model. Say in Coverage which model was refused and, when the error lists them, which models the host offers. A spawn refused because the host is at its active-agent limit is not this case; the spawning step's own capacity handling covers it.
