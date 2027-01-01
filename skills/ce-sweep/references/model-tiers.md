# Model Tiers

Read this when delegating source extraction or media analysis in OpenCode. The tiers describe the workload; they do not choose an agent or set delegation depth:

- **Extraction tier** is for the source-persona fetch subagents. This is retrieval and quoting work (pulling items and their media paths out of a source connector). A low-cost capable model can handle routine extraction; large sources or obscure connectors may need generation-tier capability.
- **Generation tier** is for the media-analyzer subagents. A mid-tier model can turn downloaded frames and transcripts into a bug-report-shaped finding.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

When the user explicitly requests a model or variant for the work, check the live OpenCode models catalog for its exact ID (including a requested variant) and use that ID if the subagent tool exposes a model field. Otherwise omit the override and let OpenCode use the configured agent model or inheritance. Never guess a model ID.

**Degradation rule.** An unavailable override does not prevent delegation: keep the inherited model, read budgets, and output caps. If the native subagent tool is unavailable or the current session is at the configured `subagent.max_depth`, report that reason and run source fetch and media analysis inline with the same budgets. Still download media to the scratch path and write each analysis finding to its scratch artifact, because the wrap-up summary and plan reconciliation read those paths. Keep independent results separate and identify inline work as such.

Classify a rejected native dispatch by whether an agent launched. Correct a pre-launch argument rejection once. Leave capacity-limited work queued. Send any other failure to the inline degradation above, or to the more specific unavailable-state rule in the persona file for that source.
