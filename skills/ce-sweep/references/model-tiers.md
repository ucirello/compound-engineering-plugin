# Model Tiers

Read this when dispatching a sub-agent (a source-persona fetch subagent or a media-analyzer subagent). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** is for the source-persona fetch subagents. This is retrieval and quoting work (pulling items and their media paths out of a source connector). Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec. Escalate to the generation tier when the source is large or the connector obscure.
- **Generation tier** is for the media-analyzer subagents. This is evidence-driven mechanical work that turns downloaded frames and transcripts into a bug-report-shaped finding. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

User/project instructions and configured role models determine the desired route before tier defaults. Use `opencode.models` to verify exact available model and variant identifiers. Then check these separately before invoking the native OpenCode subagent tool:

1. **Delegation permission:** if the host permits dispatch requested by either the user or the skill, Phases 2b and 2e explicitly request it. Respect an actual denial or higher-priority prohibition.
2. **Model-override permission:** the model catalog and role configuration do not grant an override. Pass an exact verified identifier only if permitted by the tool and instructions. Otherwise omit the model option, inherit when capable, and report any unmet configured route.
3. **Remaining depth and capacity:** check the effective OpenCode configuration sources and current nesting separately from permissions. Use the setup prerequisite in `interview.md`. Distinguish depth exhaustion, temporary capacity, a missing tool, a permission denial, and a rejected model argument by the actual evidence.

**Degradation rule.** When delegation cannot launch, perform extraction or analysis inline with the same budgets if allowed; report why delegation was unavailable. Keep media downloads and findings in the same scratch paths. Respect the persona's more specific source skip/degrade rules and report incomplete work when a required route or capability remains unavailable. Correct a pre-launch argument rejection once if a permitted route exists. Keep capacity-limited work queued within the run's lease; do not retry a denial or bypass exhausted depth through shell or another dispatcher. A launched media-analysis failure follows Phase 2e's `needs_analysis` path.
