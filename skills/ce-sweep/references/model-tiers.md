# Model Tiers

Read this when dispatching a sub-agent (a source-persona fetch subagent or a media-analyzer subagent). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** is for the source-persona fetch subagents. This is retrieval and quoting work (pulling items and their media paths out of a source connector). Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec. Escalate to the generation tier when the source is large or the connector obscure.
- **Generation tier** is for the media-analyzer subagents. This is evidence-driven mechanical work that turns downloaded frames and transcripts into a bug-report-shaped finding. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

If the user's or project's active instructions or the live prompt name a model for this subagent, honor that choice when model selection is permitted. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier. Use OpenCode's native subagent tool; when permitted to select a model, resolve the configured model or tier with `opencode.models` and pass an exact returned model identifier.

**Degradation rule.** When delegation is allowed but per-agent model selection is unsupported or forbidden, omit the model override and dispatch on the inherited model if capable. Keep the read budgets and output caps and disclose any unmet configured choice. If delegation is unavailable or prohibited, run the source fetch and media analysis inline only if permitted, with the same budgets. Still download media to scratch and write each analysis finding to its scratch artifact, because the wrap-up summary and plan reconciliation read those paths.

Classify a rejected native dispatch using the actual error. Correct a pre-launch argument rejection once. Leave transient capacity-limited work queued. For exhausted nesting depth, a permission denial, or a missing tool, use the permitted inline path or the more specific unavailable-state rule in the persona file. Do not retry a denial or route dispatch through shell or another harness.
