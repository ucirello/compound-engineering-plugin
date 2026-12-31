# Choosing the model for a spawned subagent

**Delegation permission.** This loaded skill explicitly requests its reviewer subagents. When the host permits delegation at the user's or loaded skill's request, proceed without a second approval. An unconditional prohibition, actual denial, or missing tool still applies. Never route around it through shell or another harness.

**Model override permission.** Delegation does not authorize passing a `model` override. If the host requires an explicit user model request and none was given, omit the override and use the inherited model for reviewers it can satisfy. Record unmet tier, fixed-model, or different-model requirements in Coverage; separate same-model sessions do not provide cross-model evidence.

**Depth and capacity.** Check the installed configuration's `experimental.subagent_depth` and applicable configuration precedence with OpenCode's config discovery, and account for the current nesting level. A package default is not proof of consumer depth. Distinguish actual depth errors, active-capacity errors, permission denials, model rejection, and missing tools. Queue capacity failures as `references/dispatch.md` describes, never retry denied operations, and never bypass nesting through another harness. Use only the contract's permitted fallback and report lost coverage.

**Model choice when permitted.** The live user choice outranks project instructions, then `review_subagents.opencode`, then the role's tier in `references/dispatch.md`. The orchestrator keeps its session model. Use the native catalog (`opencode.models` or `opencode models`) to resolve an available ID and pass an effort only if the native tool supports it. Report unapplied configured effort. Cross-model legs use the separate fixed-target precedence in `references/cross-model-review.md`.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Resolve the root with `jj workspace root` from the project's absolute directory. Missing files are skipped.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

The `review_subagents` map's `opencode` entry has optional string `model` and `effort` fields; absent or non-string fields use the role defaults. Other harness keys do not trigger a different dispatcher.

**Refused model.** If a local reviewer launch rejects the model or effort as unavailable, try once with no model or effort override if a suitable inherited model can do the work. Name the refused choice in Coverage and any available choices reported by the tool. A hard requirement remains incomplete if inheritance cannot satisfy it. Apply the fixed-route recovery rule to cross-model peers instead.
