# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Delegation permission.** This loaded skill explicitly requests native subagent dispatch at the steps that call for it. If the host permits delegation requested by either the user or the loaded skill, this request suffices without further approval. A higher-priority prohibition, actual denial, or missing native tool still applies. Do not bypass it via shell or another harness.

**Model-selection permission.** The configured tier is intent; use OpenCode's `opencode.models` to discover exact provider/model IDs and supported effort variants when selection is allowed. If the host requires an explicit user model request, omit both optional model and effort overrides without that request. Use the inherited session model when it can satisfy the assignment and record any unsatisfied tier or route. A native reviewer on the inherited model is still a separate context, but cannot attest different-model coverage. Never use this fallback to satisfy a fixed route that requires a different model.

**Nesting depth.** For OpenCode, use its authenticated configuration discovery for the target workspace (`opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-root>'`). The response is a source-entry array; identify each applicable document and determine the winning `info.experimental.subagent_depth` by [configuration precedence](https://opencode.ai/v2/docs/config), without assuming that package discovery alone sets the effective depth. The deep workflows require at least `3`; the observed native tool result is authoritative about capacity actually remaining at this call site. Distinguish nesting-limit errors, temporary active capacity, model-argument rejection, delegation denial, and missing tool. Only retry when the actual cause is recoverable and the host permits it; report uncovered roles, or use the owning step's allowed inline/parent fallback with independence disclosed.

**Default tier.** The step that spawns the subagent names its default tier. In Codex (the host whose subagent tool is `spawn_agent`), the default tier for every subagent is instead `gpt-6.1-terra` with reasoning effort `high`, passed as the spawn's `model` and `reasoning_effort`. That replaces the step's tier, including a step that would otherwise run the subagent on the session model or a cheaper tier. In Antigravity (the host whose subagent tool is `invoke_subagent`), pass the tool's accepted `Model` tier for the step's role: `inherit` for session-model subagents (use `pro` only when explicitly requested for complex work), `flash` for mid-tier and multi-step extraction subagents, and `flash_lite` only for trivial single-judgment checks such as single-shot skip triage; omit `effort`, which `invoke_subagent` does not take.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Only the entry for the current harness applies, and it applies to every subagent this skill spawns. A field the entry leaves out keeps the default tier's value. A field that is not a string is ignored. On a host whose subagent tool accepts only a fixed tier enum (such as Antigravity's `inherit`, `pro`, `flash`, `flash_lite`), configure one of those values rather than a raw model ID. Pass an effort only when the spawn tool takes one; otherwise say in Coverage that the configured effort was not applied.

**Refused model.** When the native call refuses the model/effort arguments rather than delegation itself, remove those arguments once for an assignment the inherited model can satisfy. A fixed peer route follows its own recovery rules. Name the refused model and any offered choices in Coverage. The dispatch step owns active-capacity handling.
