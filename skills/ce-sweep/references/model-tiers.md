# Model Tiers

Read this when dispatching a sub-agent (a source-persona fetch subagent or a media-analyzer subagent). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** is for source retrieval and quoting. Prefer the configured inexpensive capable model; the generation tier may be appropriate for a large source or obscure connector.
- **Generation tier** is for media analysis, turning downloaded frames and transcripts into a bug-report-shaped finding. Prefer the configured mid-tier model.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Degradation rule.** When the native OpenCode subagent tool does not expose a supported model override, use its configured or inherited model and keep the read budgets and output caps. Never guess a model name. When delegation is unavailable (including user permissions or depth), run source fetch and media analysis inline with the same budgets. Still use the scratch paths for media and findings, because wrap-up and plan reconciliation read those paths.

Classify a rejected native dispatch by whether an agent launched. Correct a pre-launch argument rejection once. Leave capacity-limited work queued. Send any other failure to the inline degradation above, or to the more specific unavailable-state rule in the persona file for that source.
