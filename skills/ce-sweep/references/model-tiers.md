# Model Tiers

Read this when dispatching a sub-agent (a source-persona fetch subagent or a media-analyzer subagent). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** is for the source-persona fetch subagents. This is retrieval and quoting work (pulling items and their media paths out of a source connector). Use the cheapest capable OpenCode model when an override is permitted. "Capable" is part of the spec. Escalate to the generation tier when the source is large or the connector obscure.
- **Generation tier** is for the media-analyzer subagents. This is evidence-driven mechanical work that turns downloaded frames and transcripts into a bug-report-shaped finding. Use a mid-tier OpenCode model when an override is permitted.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

Use the native OpenCode subagent tool. These instructions explicitly request delegation for 2b and 2e, which satisfies a user-or-skill delegation rule without additional approval. Respect any outright prohibition or denial.

Model selection is a separate permission. The user or project can specify the intended model by tier, prompt-asset name, or dispatch; otherwise the configured role model takes precedence over the default tier. Specify a model only when host policy permits the override (including an explicit user request if required), and resolve the actual provider/model through OpenCode's model listing (`opencode models` if needed). Otherwise omit the model argument, use the inherited model if capable, and report any unmet model requirement. Keep the read budgets and output caps.

Classify dispatch failures from the actual error: a missing tool, denial, rejected model argument, exhausted nesting depth, and temporary concurrency capacity are distinct. Correct an allowed pre-launch argument error once; leave temporarily capacity-limited work queued. For unavailable delegation, run source fetch and media analysis inline with the same budgets and persona-specific unavailable-state rules. Still download media to the scratch path and write each finding to its scratch artifact. Report any analysis or fetch that could not complete. Do not retry a denial or route around it or a depth limit through shell or another harness.
