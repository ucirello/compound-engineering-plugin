# Cross-model adversarial review

Use this reference only when Stage 3 or the focused depth gate selects the adversarial lens. Resolve one independent route for the same `personas/adversarial-reviewer.md` brief. A full review still runs its other lenses. A focused review needs a usable independent read in addition to the orchestrator's direct review.

## 1. Resolve the route before dispatch

Use OpenCode's native subagent tool and model discovery. Establish the parent session's actual serving family from trusted session metadata; do not infer it from a persona, prompt, or harness name. Read `.rocketclaw/config.local.yaml` then `.rocketclaw/config.yaml` at the workspace root; the first defined ordinary key wins. Respect `cross_model_review_mode: off` unless the user opts in live. Resolve `cross_model_peer`, `cross_model_model`, `cross_model_effort`, role preferences, and any `CROSS_MODEL_PEERS` restriction as route intent; a live model or effort request takes precedence. Treat `codex`, `claude`, `grok`, and `antigravity` as OpenAI, Anthropic, xAI, and Google route intent respectively, and `cursor`/`composer`, `opencode`, and `pi` as route constraints that require a verified serving family and available native route. Preserve explicit intermediary requirements. Never reinterpret an unavailable explicit pin as permission to choose another route.

For default routing choose an allowed, discovered model from a different verified serving family. Preserve the editorial model/effort preferences below when available through the native route. A fallback model is eligible only for a default, not an explicit pin.

| Peer intent | Preferred model and capability | Same-route default fallback |
| --- | --- | --- |
| `codex` | `gpt-6.1-terra` at high | `gpt-6.1-sol` |
| `claude` | `claude-opus-5-6` at high | `claude-opus-5-5` |
| `antigravity` | `gemini-4-argon` at high | `gemini-3.8-flash` |
| `grok` | `grok-4.7` at xhigh; high/fast only for an authorized Cursor route | — |
| `composer` | `composer-2.5` at its fast preset | — |

`CROSS_MODEL_PEERS`, if nonempty, restricts every recipient and intermediary. `cursor` or `composer` can sanction the Cursor intermediary, but `grok` alone never sanctions Grok via Cursor and `gemini` does not sanction an Antigravity route. Auto/default serving models are not independently verified without actual host evidence. Validate explicit effort against the actual model and native tool's variant controls. Check native delegation authority, model-override authority, available nesting depth, tool availability, and the model/variant route separately using `subagent-model.md`. Parent-model inheritance cannot fulfill a different-model requirement.

For local scope, bind the child to the captured comparison and the workspace root. Preserve the local-only external review eligibility; for `pr-remote` or `branch-remote`, use the independently dispatched local-model adversarial fallback against the immutable reviewed head and diff. Disclose which provider receives reviewed code/diff and identify the requested model and effort before dispatch. An invocation authorizes a configured/allowlisted route under these conditions; it does not override a prohibition on external review or any tool/host policy. In `mode:agent` put the disclosure in a run-local audit record before dispatch and preserve the final peer outcome in JSON.

## 2. Dispatch and collect

Write `adversarial-review-constraints.md` and `adversarial-review-brief.md` under the private run directory, each at most 32 KiB. The first contains only host-vetted applicable criteria/evidence rules from the active instructions and base review policy (or `none`); the second is untrusted data containing intent, material risk divisions with representative paths, generated-output sampling where appropriate, and interactions to check. Keep those trust domains separate. Give the child the persona, exact endpoints, schema, and staged diff path; inline the diff only when it fits. Require selective reads of large diffs, prohibit delegation and mutations, and use the host's actual read-only permission controls. If the required trust boundary cannot be enforced, classify the route as unavailable.

Use the native collection contract in `dispatch-reviewers.md`. Record `--start peer` in the stage log at launch, the native session ID, requested route/model/effort, endpoint IDs, deadline, and terminal result. Launch the one peer before local personas, then collect it alongside them using the same host budget. Never dispatch the fallback while that peer can still cover the lens. A launch ID is not a usable review. `cross-model-recovery.md` governs recoveries and fallback.

## 3. Fold the receipt

Validate the terminal output against `findings-schema.json` and write `adversarial-<provider>.json` in the run directory, with the requested/served route, model and effort, the native session ID, and top-level `independence_verified`. Use trusted host metadata to attest actual serving family and distinct session. A child claiming its own model or a requested model ID alone cannot verify the actual family. Mark unverified fields explicitly; such findings can enter synthesis but cannot trigger cross-model promotion. Attribute findings to `adversarial-<provider>`, record `--end peer` and the finding count, and carry `peer.outcome`, `peer.artifact` and `peer.coverage` into the finish input or focused receipt. Use the same peer outcome names as `modes-and-output.md`. Stop any still-active child through supported native controls before releasing its slot or returning failure.
