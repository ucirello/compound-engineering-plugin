# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Default tier.** The dispatch step names its intended tier. Resolve permitted overrides to exact provider/model IDs and advertised variants with `opencode.models`.

**Delegation.** This skill explicitly requests the reviewers it selects. Under a rule allowing user- or skill-requested subagents, proceed without a second approval. An unconditional prohibition, absent tool, or actual permission denial still applies.

**Model permission.** A preferred tier or configured model does not grant permission to override the session model. If the host requires an explicit user model request and there is none, omit optional model and effort arguments. Use suitable inherited-model reviewers for permitted local review and disclose unmet model or effort requirements in Coverage. Separate inherited-model contexts are independent local reviewers, but cannot prove cross-model independence.

**Depth.** A permitted spawn can still exceed runtime nesting depth. When diagnosing, inspect the applicable OpenCode config source documents using the authenticated `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'`; apply discovery precedence to `experimental.subagent_depth` and check whether a higher-precedence source lowers it. The package config does not set consumer depth, and configured depth is not remaining capacity. Classify the actual tool error as nesting depth, temporary active slots, permission denial, model-argument rejection, or missing tool. Use only the fallback permitted for that review stage. Do not retry a denial or evade depth through another harness.

When an override is permitted, an explicit user or active project model request takes precedence over role configuration, which takes precedence over the dispatch step's default. Requests can name the reviewer's tier, prompt asset, or the subagents being dispatched. A project preference does not satisfy a host rule requiring an explicit user request.

**Configured model.** `review_subagents` is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore status does not change resolution. Outside a JJ workspace there are no checkout settings.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps harness names (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with optional `model` and `effort` strings. Only `opencode` applies to native review. Omitted or non-string fields keep the dispatch step's preferred default. Pass effort only when the tool takes it and actual permission allows it; report unapplied configured effort in Coverage.

**Refused model.** If a local reviewer spawn rejects the model or effort argument, dispatch once without the override only if delegation remains allowed and inheritance meets the review contract. Say in Coverage which request was refused and, when the error lists them, which models the host offers. This fallback cannot fulfill an unavailable fixed route or required cross-model pass. For peers follow the bounded, fixed-route recovery in `references/cross-model-review.md`.
