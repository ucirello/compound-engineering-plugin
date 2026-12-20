# Native OpenCode delegation and model selection

Use OpenCode's native subagent/task capability. This skill's expressly requested reviewer, triage, validator and finish dispatches qualify under a user-or-skill delegation policy; separate checks govern task permission, model/provider permission, and the remaining subagent depth. If a parent tool refuses one of these, report the specific limit. Never use a CLI, new session, alternate agent type, or another delegate to bypass a denial. Use bounded native collection only.

**Model selection.** Follow the live prompt or applicable user/project model instruction, then `review_subagents.opencode` in checkout config, then the stage's default. Only select an available, permitted `provider/model` via the native selector. Correctness, security, adversarial fallback, validation and finish default to inheriting the session model; other personas prefer a known suitable balanced native model, and PR triage prefers a cheap capable one. Inherit when the session model is suitable and the optional tier/model is unavailable or the native tool has no selector. Pass configured effort only when supported. A refused fixed cross-model route is incomplete coverage, never a successful inherited cross-model result. Report when a required model/effort was unavailable, refused or omitted.

If a normal reviewer launch fails because an optional model is unavailable, retry once with the suitable inherited session model if permitted, and disclose the change in Coverage. A task or model permission denial is different from availability; do not change the route to get around it. Capacity backpressure follows the dispatch queue rules.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repository files.**

- From the absolute `jj root`, read `.rocketclaw/config.local.yaml`, then `.rocketclaw/config.yaml`. Missing files are skipped; ignored files still participate.
- The first active valid value wins. An empty scalar is unset; an invalid value continues to the next layer, then the skill default. A present list or map replaces the whole key, even when empty.
- `docs_root` is resolved from `config.yaml` only.
<!-- ce-config-layers:end -->

**Setup when depth blocks review.** Use `opencode debug paths` / `opencode debug paths config` to locate the active user-level JSON/JSONC configuration. Merge `experimental.subagent_depth` of at least `3` into the existing document, preserving sibling settings and any higher integer. Do not create a competing config file; higher-precedence config must not lower the effective depth. Plugin installation alone does not set this up. In the current run, use the documented degraded outcome if depth or permissions prevent dispatch; do not mutate user configuration as part of review.
