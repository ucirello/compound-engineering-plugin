# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, approaches, synthesis, and the requirements-only unified plan run in the main conversation on the orchestrator's model; nothing is dispatched for them.

An explicit model choice in the user's or project's active instructions or live prompt takes precedence over the default tier, followed by role configuration. Resolve model identifiers with `opencode.models`; pass a model override to the native subagent only when the host permits selection for that source. If the host requires an explicit user model request, a project instruction, role config, or tier alone does not authorize an override.

**Degradation rule.** This skill explicitly requests the scout and verifier; under a user-or-skill delegation rule no second approval is needed. Model-selection permission and remaining nesting depth are separate. When overrides are unavailable, dispatch permitted reviewers on a suitable inherited model with the same read budgets and output caps. Same-model reviewers are separate reviewers, with no proven cross-model independence; disclose an unmet fixed-model requirement as incomplete coverage. When delegation cannot run, do the topic scan inline at Phase 1.1 — still writing the grounding dossier to the scratch path, because downstream consumers (the Phase 2.6 verifier, the ce-plan handoff) receive that path — and verify claims inline before the Phase 3 write, with the same budgets.

Classify the actual dispatch error: correct a pre-launch argument rejection once, leave temporarily queued work queued, and use the inline degradation for a missing tool, a permission denial, exhausted nesting depth, or a terminal failure. Do not retry denied operations or route around the host's limits.
