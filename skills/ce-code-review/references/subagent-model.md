# Choosing the model for a spawned subagent

This rule decides the model and reasoning effort for every subagent this skill spawns: reviewers, the lite reviewer, checks, leaves, and validators. Read it before the first spawn. The orchestrator itself keeps the session model.

**Delegation permission.** This skill explicitly requests its specified reviewer, checker, finish and validator launches. Under a user-or-skill delegation rule those instructions satisfy the skill exception; no second approval is needed. An unconditional higher-priority prohibition, a missing tool or an actual denial still controls. Never retry a denial or use shell or another harness to bypass it.

**Model-selection permission.** A permitted launch need not permit a model override. If the host requires an explicit user model request, omit the optional `model` argument without that request, even when config or a skill names a tier. Use an inherited model for an ordinary reviewer where suitable. Record requested versus applied model and effort and disclose any unmet requirement; never claim same-model review is cross-model, or substitute an inherited model for a required fixed or different-model route.

**Nesting depth.** Verify effective OpenCode configuration independently of permissions. The user-level installation prerequisite is `experimental.subagent_depth` of at least `3`: use `opencode debug paths` (or `opencode debug paths config`) to locate the actual global configuration file; the package-local setting does not configure consumers and higher-precedence settings can lower the effective depth. Consult the active session nesting and the actual native dispatch error for a depth rejection, active-agent capacity, permission denial, model-argument rejection or missing tool; do not infer one from another. Retry capacity only as slots clear, and use fallback only where the review contract allows it.

**Model intent.** The step requesting the reviewer names its default tier. Explicit user/project instructions and the live prompt take precedence over the configured model for the role, which takes precedence over the default. Resolve available OpenCode `provider/model` identifiers and their reasoning variants with `opencode.models`; pass a model or effort only where the native subagent interface accepts it and policy permits it. A prompt cannot change which model the runtime serves.

**Configured model.** `review_subagents` in RocketClaw config supplies the model and effort intent. Read it under this rule:

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The key maps a harness name to an entry with optional `model` and `effort` strings. Use the `opencode` entry for this native workflow. An omitted or non-string field retains the role's default intent. If the native tool cannot apply configured effort or tier, say so in Coverage.

**Refused model.** When the host rejects the optional model argument or the model/effort is unavailable, an ordinary reviewer may launch once without overrides if delegation is still allowed and inheritance meets the contract. Disclose the refused request and any advertised alternatives. A required fixed/different-model route follows only its own recovery rules and remains incomplete if unmet.
