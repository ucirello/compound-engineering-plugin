# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, synthesis, and the requirements-only unified plan run on the orchestrator's model. Approach generation also runs there unless model elevation or Bake-off selects a separate route.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**OpenCode dispatch.** Use the native subagent tool. Resolve configured models or tier selections through `opencode.models` or the native model catalog when overrides are permitted. Under a user-or-skill permission rule, the explicit dispatch instructions in this skill suffice. An unconditional deny, missing tool, or actual refusal still applies. Model override is separate: omit the optional `model` argument if the host requires an explicit user model request and there is none. Use the inherited model when sufficient for the role, keep its budgets and output caps, and disclose any unmet configured model or tier. A fresh same-model verifier is independent of the dialogue, but provides no cross-model coverage.

**Degradation rule.** Distinguish an actual nesting/capacity error from a denied dispatch, model-argument rejection, or missing tool. Never bypass or retry a denial. If delegation is unavailable, do the topic scan inline at Phase 1.1, still writing the grounding dossier to the scratch path (the verifier and `ce-plan` handoff receive that path). Verify claims inline before the Phase 3 write with the same budgets and report the missing independent verifier.

Correct a malformed pre-launch invocation once. If OpenCode has already queued a worker, keep its handle and wait for its outcome; a rejected depth/capacity request has no queued worker. If the only rejected argument is a model override and the host still permits delegation, dispatch on the inherited model only when it can take the role and disclose the unmet tier or model.
