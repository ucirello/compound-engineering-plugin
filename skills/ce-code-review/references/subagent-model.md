# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Delegation permission.** This loaded skill explicitly requests native subagents for its reviewer, peer, check, validator, and finish-leaf dispatches. Where the host allows delegation when the user or a loaded skill requests it, these dispatches qualify without another user approval. An unconditional higher-priority prohibition, unavailable tool, or actual denial still applies. Never bypass it through shell, a different harness, or a retry.

**Model-selection permission.** The spawn step names the default tier. Explicit user/project model intent and the applicable configuration take precedence over the tier, subject to actual permissions. Discover supported models with `opencode.models` or `opencode models`. When the host forbids override absent an explicit user model request, omit the native `model` argument unless that user request exists. Omit unsupported arguments. A suitable inherited model can cover a permitted reviewer; report unmet tier, effort, or fixed-model requirements in Coverage. A separate inherited reviewer does not establish cross-model independence. Never silently substitute for a required different-model or fixed-route review.

**Nesting depth.** Deep workflows require `experimental.subagent_depth` of at least `3` in the user-level OpenCode configuration and no higher-precedence setting lowering it. The package's config does not apply automatically to consumers. Use `opencode debug paths config` to locate the user directory and inspect the existing `opencode.json(c)`; inspect active configuration sources at the workspace location via `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'`. Check remaining nested depth for this session. Classify an actual depth/capacity error separately from denial, missing tool, or model-argument rejection. Use only the fallback allowed by the review contract; state lost independence or incomplete coverage explicitly.

**Configured model.** `review_subagents` in RocketClaw config is the model configured for this subagent's role. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two workspace files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped; ignored configuration files still count.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to an entry with an optional `model` and an optional `effort`. Only the entry for the current harness applies, and it applies to every subagent this skill spawns. A field the entry leaves out keeps the default tier's value. A field that is not a string is ignored. On a host whose subagent tool accepts only a fixed tier enum (such as Antigravity's `inherit`, `pro`, `flash`, `flash_lite`), configure one of those values rather than a raw model ID. Pass an effort only when the spawn tool takes one; otherwise say in Coverage that the configured effort was not applied.

**Unavailable model.** If an optional argument is rejected as unsupported or unavailable (not a permission denial), one inherited-model launch is allowed where inheritance can satisfy the review. State the actual error and unmet requirements in Coverage. Keep a mandatory fixed/different-model pass incomplete if the required route cannot run. Ordinary active-agent capacity backpressure follows the dispatch reference.
