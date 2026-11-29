# Choosing the model for a spawned subagent

This rule applies to every native OpenCode subagent in this skill: skip triage, reviewers, peers, finish leaves, and validators. The orchestrator keeps its own session model.

**Delegation permission.** This skill explicitly requests the listed subagents. When the host permits delegation requested by the user **or a loaded skill**, this request qualifies; do not require the user to repeat it. An unconditional prohibition, actual permission denial, or missing tool still applies. Leave the host's permission settings in force. Never retry a denied operation or substitute a shell launch, another harness, or an unrelated session.

**Nesting and parallel capacity.** Query OpenCode V2 with `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'` against the running service. The response is an array of configuration sources. Inspect document `path` and `info.experimental.subagent_depth` and resolve precedence for the target workspace; the response is not a merged effective-depth readback. Account for the current session's nesting before dispatch. Deep delegation requires an effective integer `experimental.subagent_depth` of at least 3; installing the plugin alone does not set it in a consuming project. `opencode debug paths` or `opencode debug paths config` identifies the global configuration location when needed. Diagnose the observed runtime error: an exhausted nesting limit, a temporary active-agent cap, an actual permission denial, a rejected model argument, and a missing native tool or bounded collector are distinct. Wait for slots only for temporary backpressure. Do not change configuration or bypass a nesting limit; use only the workflow's declared fallback and disclose any missing independent or validation coverage.

**Model permission and tier.** A permitted launch does not authorize overriding its model. When the host requires an explicit user model request and none exists, omit native `model` and variant arguments and inherit. Use a suitable inherited reviewer for the lens; a separate context using the same serving family cannot satisfy cross-model independence. Name any fixed route, model, variant or different-family requirement that remains unmet. When model overrides are allowed, use a named live request or governing instruction, then applicable `review_subagents` configuration, then the stage's default tier. `opencode.models` resolves an exact available provider/model and advertised variant; use only arguments the native subagent tool exposes. Prompt text cannot set a serving model.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

`review_subagents` maps harness names to optional string `model` and `effort` settings. Use the `opencode` entry; leave other harness entries intact. Unset fields keep the default. Ordinary roles use their stated session, balanced mid-tier, or lightweight tier; a cross-model peer uses its bound target/model/variant instead of this ordinary model mapping.

If the tool rejects the requested model or effort as unavailable, an ordinary reviewer may launch once without the override when the inherited model is suitable and policy still permits delegation. Name the unavailable choice and any supported alternatives reported by the host in Coverage. Do not silently substitute an inherited model for a required fixed cross-model route; follow the peer recovery reference instead.
