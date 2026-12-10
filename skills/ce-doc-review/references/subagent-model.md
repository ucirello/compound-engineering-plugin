# Choosing the model for a spawned subagent

Read before the first reviewer dispatch. The orchestrator keeps the session model. Check delegation and depth separately as `references/dispatch.md` describes.

**Model intent and precedence.** A model or effort named in the live prompt or active user/project instructions takes precedence, then the applicable `review_subagents` entry, then the reviewer tier in `references/dispatch.md`. An instruction may name a model by tier, persona name, or for all reviewers. Model intent does not grant permission to override the model. If the host permits an override only on an explicit user model request, a skill tier or configuration entry does not satisfy that rule. For permitted delegation, omit the optional `model` and effort arguments and use the inherited model if it satisfies the review; record any unmet configured tier, effort, model, or route in Coverage. An inherited model that cannot satisfy a required different-model pass or fixed route does not complete that pass.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (resolve `<workspace-root>` with `jj workspace root`; run subsequent JJ commands in that absolute workspace root). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

`review_subagents` maps harness names (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to optional string `model` and `effort` fields. Use the `opencode` entry for native dispatch. Missing fields retain their defaults; ignore non-string fields. Existing compatibility entries remain interpretable in their original contexts: Codex's preferred default is `gpt-6.1-terra` with `high` reasoning, and Antigravity's `inherit`, `pro`, `flash`, and `flash_lite` values are tier names, not OpenCode model IDs or effort flags.

**Resolve permitted overrides** with `opencode.models`, or the native `opencode models` catalog through shell. Use the exact offered `provider/model` and the requested variant only if the dispatch tool supports it. The catalog tells you availability, not permission or which model actually served. Never guess an ID or pass an unsupported option. Report a requested effort that could not be applied.

**Refused override.** If the tool rejects an unavailable optional model or effort, name the refused selection (and offered alternatives if the error lists them). Retry once without the override only for a reviewer whose contract permits inheritance; record the change in Coverage. A fixed cross-model route follows `references/cross-model-review.md`. A permission denial, missing tool, or nesting limit is not a model rejection: do not retry a denied operation or switch dispatch mechanisms to get around it.
