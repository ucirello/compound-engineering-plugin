# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, approaches, synthesis, and the requirements-only unified plan run in the main conversation on the orchestrator's model; nothing is dispatched for them.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Native OpenCode delegation.** Use a listed generic subagent with the supplied prompt in the absolute target workspace. Use an exposed model override or configured role only when it preserves the prompt contract. User-level delegation permission and available nesting depth determine whether dispatch is permitted; neither selects a model. Keep native task/session identifiers, wait before consuming results, and use native cancellation for superseded work where supported.

**Degradation rule.** Without a supported model override, inherit the model and preserve budgets and output caps. If native delegation is unavailable or denied, run the scan, opt-in Slack research, and claim verification inline under their original constraints. Still write the grounding dossier to the scratch path for downstream consumers.

Classify a rejected native dispatch by whether an agent launched: correct a pre-launch argument rejection once, leave capacity-limited work queued, and send any other failure to the inline degradation above.
