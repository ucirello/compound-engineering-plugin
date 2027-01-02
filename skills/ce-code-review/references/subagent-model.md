# OpenCode reviewer dispatch

Read this before sending any reviewer. Resolve three separate constraints:

1. **Delegation permission.** This skill explicitly requests its focused/full reviewers. If the host allows delegation on a user **or loaded skill** request, proceed on that authority without asking again. An unconditional higher-priority prohibition, actual denial, or missing native tool still applies. Do not bypass it through shell or another harness.
2. **Model selection.** A permitted native `subagents` call does not confer permission to set its optional `model` argument. If the host requires an explicit user model request, omit `model` unless the user gave one; use the inherited model when suitable. Keep configured routes, tiers and reasoning effort as intent, and name any unapplied requirement in Coverage. Separate same-model sessions do not establish cross-model independence.
3. **Nesting depth.** Use `opencode debug paths` (or `opencode debug paths config`) and the OpenCode V2 `/api/config` source list for the target workspace to check the discovered `experimental.subagent_depth` and higher-precedence overrides. A value of at least `3` is the installation prerequisite for deep delegation; the plugin's own package-local file does not set the consuming project's value. Treat current session nesting and the native tool's actual error as authoritative about remaining depth. Distinguish a depth/capacity limit from permission denial, model-argument rejection, or a missing tool. Do not modify configuration from review or retry a denial.

**Default tier.** `project` prefers a cheaper model and other ordinary readers prefer your own. Explicit user or applicable project instructions naming a model, tier or prompt-asset role take precedence over configured defaults when host model selection permits them. Otherwise, a configured model for the role takes precedence over the default tier.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw yaml keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore status does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

`review_subagents` maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to optional `model` and `effort` strings. Only the `opencode` entry applies here. Where override is permitted, use `opencode.models` to resolve the exact provider/model ID and supported reasoning variant. Use the native tool's supported arguments only. If it cannot apply effort, say so in Coverage. A missing or non-string field keeps its default.

For an ordinary reader whose optional override is rejected as unavailable, name it and retry once with inheritance where the review contract permits; a fixed route or a required different-model pass still has incomplete coverage. For a peer, follow `references/cross-model-recovery.md`. True parallel capacity may require queuing; exhausted nesting depth cannot be fixed by queuing. Use inline or parent-coordinator recovery only under the applicable review contract and report the resulting independence accurately.
