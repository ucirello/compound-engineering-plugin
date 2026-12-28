# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, synthesis, and the requirements-only unified plan run in the main conversation. Approach generation stays there unless the separate model-elevation or Bake-off route applies.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Degradation rule.** When native delegation is permitted but model selection is unsupported or forbidden, use the inherited model and keep the read budgets and output caps. If this leaves an explicit fixed model or independence requirement unmet, report that coverage as incomplete. When delegation is unavailable or forbidden, do the topic scan inline at Phase 1.1 — still writing the grounding dossier to the scratch path for the Phase 2.6 verifier and `ce-plan` — and verify claims inline before Phase 3, with the same budgets. Report inline verification as inline, not a fresh-context check.

Distinguish a rejected tool argument from an invalid model, forbidden override, denied delegation, or a nesting-depth limit. Correct a pre-launch argument error once, leave capacity-limited work queued if the host accepted it, and use the applicable degradation above for other failures. Follow host policy on whether a loaded skill request authorizes delegation.
