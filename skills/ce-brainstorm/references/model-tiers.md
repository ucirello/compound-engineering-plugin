# Model Tiers

Read this when dispatching a sub-agent (the Phase 1.1 grounding scout, the Phase 2.6 claim verifier, or the opt-in Slack researcher). Sub-agent dispatch is tiered by task shape, never hardcoded to a model name:

- **Extraction tier** — the grounding scout: retrieval and quoting work. Use the platform's cheapest capable model when the current harness exposes a known override. "Capable" is part of the spec — escalate to the generation tier when the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: evidence-driven mechanical verification. Use the platform's mid-tier model when the current harness exposes a known override. If model names are unknown, omit the override and inherit rather than guessing.
- **Ceiling tier** — the dialogue itself. Questions, synthesis, and the requirements-only unified plan run in the main conversation on the orchestrator's model. Approaches also default to the main conversation, with the explicit elevation and Bake-off exceptions described in their references.

If the user's or project's active instructions or the live prompt name a model for this subagent, use that model instead of the default tier above. They can name it by the subagent's tier, by its prompt-asset name, or for the subagents being dispatched. Without such an instruction, a model configured for this subagent's role takes precedence over the default tier.

**Native dispatch.** Use the host's OpenCode subagent tool and resolve model choices against `opencode.models` or the native model catalog. These are explicit skill requests for delegation under a user-or-skill permission rule. Respect unconditional prohibitions and actual denials. Pass the optional `model` argument only if host policy permits it; when the host requires a user model request, config or tier preferences alone do not suffice.

**Degradation rule.** If overrides are unavailable or forbidden, use an inherited-model scout or verifier when it can meet the task, with the same budgets and output caps. A separate inherited-model reviewer is not cross-model coverage. Report any unmet fixed-model or independence requirement. If no reviewer can launch, do the topic scan and dossier inline at Phase 1.1 and verify claims inline before Phase 3, with the same budgets. State when verification was inline rather than delegated; keep unverifiable claims marked as such. Do not send opt-in Slack research through an undisclosed alternative route.

Check the OpenCode nesting limit separately from permission using the configuration source and precedence check in `references/reasoning-elevation.md`. Classify actual errors: correct a pre-launch argument rejection once if authorized, leave temporarily capacity-limited work queued when supported, and use the permitted inline fallback for exhausted nesting, denial, missing tools, or other failure. Do not retry a denial or bypass the limit.
