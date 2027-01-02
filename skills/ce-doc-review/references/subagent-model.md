# Choosing the model for a native OpenCode subagent

Check the delegation rule and remaining depth in `references/readers.md` first. These checks do not grant permission to select a model. Follow the native tool's actual model-override rule; if it requires an explicit user model request and there is none, omit `model` even when the skill or project configuration names a tier.

Resolve desired behavior in this order: explicit model instructions for this reviewer, `review_subagents` for its host, then the step's default. Both local readers default to the inherited model; if a step asks for a cheaper tier, prefer a cheaper advertised review-capable variant when selection is permitted.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`, run from the workspace's absolute root). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

`review_subagents` maps harness names (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to optional `model` and `effort` strings. Apply only the `opencode` entry on this host; omitted or non-string fields keep the default. Resolve permitted overrides through `opencode.models` to an exact advertised model and variant, using the native subagent tool's supported syntax. Report unsupported effort or an unapplied preference in Coverage.

If the host rejects an override as unavailable, report the refusal and any advertised alternatives. For a local reader whose requirements inheritance can meet, send once with no override; do not retry an actual delegation denial. A fixed model or different-model requirement inheritance cannot meet remains incomplete. A same-model subagent is a fresh reader, not cross-model independence.

## Compatibility reference

These are the other hosts' tier mappings for interpreting existing configuration; they are not dispatch routes in OpenCode:

- **Codex** (the subagent tool is `spawn_agent`): every subagent runs on `gpt-6.1-terra` with reasoning effort `high`, passed as `model` and `reasoning_effort`, whatever the step says.
- **Claude Code:** own model means no override. Cheaper means Sonnet, and only when you are a larger Claude model.
- **Antigravity** (the subagent tool is `invoke_subagent`): pass `Model` as `inherit` for own model and `flash` for cheaper, never `flash_lite` for a review. It takes no effort.
- **Any other host:** own model, unless its tool offers a model you recognize as cheaper.
