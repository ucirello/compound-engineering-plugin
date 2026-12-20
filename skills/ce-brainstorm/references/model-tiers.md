# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use OpenCode's cheapest capable model when an override is permitted. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use OpenCode's mid-tier model when an override is permitted. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, synthesis, and the requirements-only unified plan run on the orchestrator's model. Approach generation runs there by default; `references/reasoning-elevation.md` and the bake-off route govern its explicit exceptions.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

Resolve applicable model names through OpenCode's model listing (`opencode models` if needed) and use the native subagent tool. The skill requests delegation where the host permits user-or-skill requests; higher-priority restrictions still apply. Model-selection permission and remaining nesting depth are separate from delegation permission.

**Degradation rule.** When native model selection is unavailable or forbidden, use the inherited model where it satisfies the task, retaining read budgets and output caps and disclosing any unmet configured choice. If delegation is unavailable, do the topic scan inline at Phase 1.1 — still writing the grounding dossier to the scratch path, because downstream consumers (the Phase 2.6 verifier, the ce-plan handoff) receive that path — and verify claims inline before the Phase 3 write, with the same budgets. Describe inline verification as such.

Classify a rejected native dispatch from the observed tool result. Correct a permitted pre-launch argument error once, leave temporarily capacity-limited work queued within the phase budget, and fall back inline on a denial, missing tool, exhausted nesting depth, or failed run. Do not retry or bypass a denied operation.
