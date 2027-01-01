# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Prefer a lower-cost capable model; use generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Prefer a capable mid-tier model.
- **Ceiling tier** — the dialogue itself. Questions, approaches, synthesis, and the requirements-only unified plan run in the main conversation on the orchestrator's model; nothing is dispatched for them.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

Use OpenCode's native general subagent. Look up available models before passing an exact `providerID/modelID` when an override is explicitly permitted by the tool and request. Otherwise inherit the session model or active role config rather than guessing. A requested model does not grant delegation permission or change depth.

**Degradation rule.** When native delegation is unavailable, denied, or blocked by depth, do the topic scan inline at Phase 1.1 — still writing the grounding dossier to the scratch path for the Phase 2.6 verifier and `ce-plan` handoff — and verify claims inline before the Phase 3 write, with the same budgets. Report inline verification as inline, not independent. For launched work, retain the session ID, terminal state, and evidence coverage; a session ID alone does not prove work completed.

Classify a rejected native dispatch by whether an agent launched: correct a pre-launch argument rejection once, leave capacity-limited work queued, and send any other failure to the inline degradation above.
