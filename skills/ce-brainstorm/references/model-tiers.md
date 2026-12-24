# Model Tiers

This skill requests native OpenCode subagents for the Phase 1.1 grounding scout, the Phase 2.6 claim verifier when its trigger applies, and the Slack researcher only after the user opts in. Use the generic subagent with the phase brief.

- **Extraction tier** — the grounding scout and opt-in Slack researcher: use the cheapest capable model; use the generation tier if the repo is large or the stack obscure.
- **Generation tier** — the claim verifier: use a capable mid-tier model.
- **Ceiling tier** — the session model for dialogue, synthesis, and writing the Product Contract. Approach generation may separately elevate under `references/reasoning-elevation.md`.

When authorized to set a model, use an explicit user or project selection ahead of the role's configured model and then the task tier. Discover enabled provider/model IDs with `opencode.models` or `opencode models`; never guess. If overrides are forbidden (including hosts that require an explicit user model request), omit the model argument; inherit when the session model can cover the task, and report any unmet fixed model requirement. Record a selection as requested and unverified if the native task provides no serving receipt.

The host's actual delegation rule controls. An explicit request in this skill qualifies when the host permits either user- or skill-requested delegation. A prohibition or denial still applies, and remaining nesting capacity is separate. Inspect effective OpenCode configuration through `opencode debug paths` / `opencode debug paths config` when diagnosing depth; use the actual tool error to distinguish depth/capacity, denial, override rejection, and missing tool. Correct an invocation error once if authorized (for example, omit a rejected optional override when inheritance is suitable). Never retry a denial or use shell to bypass native dispatch. Keep a running or queued task's identity and await it only when the phase needs its result.

When delegation cannot proceed, report why and run the required topic scan or claim checks inline with the same budgets and dossier path. Mark a missing independent check or fixed model requirement as incomplete; inline work verifies claims but cannot substitute for independence. Keep the Slack opt-in and tool-access boundaries in `references/dialogue.md`.
