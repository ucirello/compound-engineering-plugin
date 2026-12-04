# Model Tiers

Read this when dispatching a sub-agent (a source-persona fetch subagent or a media-analyzer subagent). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** is for the source-persona fetch subagents. This is retrieval and quoting work (pulling items and their media paths out of a source connector). Prefer the cheapest capable model when overrides are allowed. "Capable" is part of the spec. Escalate to the generation tier when the source is large or the connector obscure.
- **Generation tier** is for the media-analyzer subagents. This is evidence-driven mechanical work that turns downloaded frames and transcripts into a bug-report-shaped finding. Prefer a mid-tier model when overrides are allowed.
- **Ceiling tier** is the orchestrator's judgment. The decision round and plan reconciliation run in the main conversation on the orchestrator's model. Nothing is dispatched for them.

**Delegation.** Phases 2b and 2e explicitly request native OpenCode subagents, satisfying a host rule that allows user- or skill-requested delegation. A higher-priority prohibition, denied permission, or unavailable tool still applies.

**Model selection.** If permitted, resolve the user- or project-requested model with `opencode.models` and pass its exact ID to the native subagent tool. Without such a request, a configured role model takes precedence over the default tier. If the host requires explicit user authorization for an override and it is absent, or if no model override is available, omit the model argument and inherit when capable. Keep the read budgets and output caps and report any unmet model requirement.

**Dispatch failures.** Verify the effective nesting capacity separately from permission and model selection; use the actual error to distinguish exhausted depth, transient capacity, denied delegation, unavailable tooling, or a rejected model argument. Correct a pre-launch argument rejection once if permitted. Leave transient capacity-limited work queued. If delegation cannot start, perform source fetch or media analysis inline where the contract permits, with the same budgets, scratch artifact and privacy rules; preserve any more specific source persona unavailable-state rule. Never bypass restrictions via another harness or shell dispatch. If an agent ran and media analysis failed, follow Phase 2e's `needs_analysis` path. Report any unmet coverage.
