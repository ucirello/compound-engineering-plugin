# Cross-model adversarial review: recovery

Use this from Stage 3d on launch failure, or during native peer collection on a terminal failure or unusable result. Keep the original captured scope, permission boundary, brief and shared deadline from `references/cross-model-review.md`. Classify from observed native diagnostics, not a peer's account or serving-model claims.

| Observed outcome | Recovery |
|---|---|
| Checkout policy, user denial, absent native tool, exhausted depth, or unenforceable read boundary | Record why the pass could not run. Do not retry or switch harnesses. Use the ordinary native reviewer only when independently permitted and available. |
| Temporary active-slot backpressure | Wait for supported native capacity within the same budget; do not classify this as nesting or model refusal. |
| Correctable invocation or transient infrastructure failure | Confirm no task started or collect its terminal failure first. Make at most one same-route recovery with the same target, model, effort, scope and permissions. Stop on an ambiguous live task or repeated failure. |
| Provider HTTP 529 overload | Allow one same-route retry within the shared deadline after terminal confirmation. If it fails, restore the ordinary reviewer. Other transient quota/rate-limit or turn exhaustion outcomes use the ordinary reviewer without repeating or changing the peer route. |
| Model or effort refused | Keep exact pins. An editorial default alone may use the one sanctioned same-family alternative described in the routing reference. Disclose it before sending the payload again. Never drop a required variant to force a successful launch. |
| Observed route-specific unavailability or authentication failure that prevented review | An unpinned automatic recipient may be replaced once with another eligible, allowlisted and attested-different recipient, under the same deadline and after a new disclosure. Never replace a fixed recipient, or route around shared infrastructure, policy, model permission or depth. Call an authentication error an account problem only when a provider response or positively established provider-capable dispatch supports that attribution. |
| Timeout, malformed result, uncertain delivery or missing terminal receipt | Report the actual failure and whether a task started. Cancel/collect as supported. Never start another reviewer on the same brief while the peer may still be running. Report unconfirmed cancellation and incomplete lens coverage if it prevents fallback. |

Allow at most one same-route retry and one eligible replacement total, always within the original deadline. Do not rerun an already usable review for a receipt gap. On prelaunch failure resolve recovery before finalizing the local roster; on postlaunch failure finish recovery before writing `finish-input.json`. A permission denial on peer model selection is distinct from a delegation denial: the ordinary native reviewer may inherit the session model when the available permissions allow it.

When no usable peer artifact exists and no peer remains active, restore one ordinary `adversarial-reviewer` with the same captured scope and the usual native role permissions. Follow the ordinary reviewer budget; no new peer budget starts. In full review put a successful fallback in `raw-returns.json`. In focused review a missing fallback makes the verdict **Not ready**; still report what could be assessed. An inherited or same-model reviewer provides a separate read, not different-model corroboration.

Preserve `peer.outcome` and `peer.coverage`:

- `in-process-fallback`: the ordinary native reviewer covered the lens. Report `adversarial lens: in-process fallback (cross-model peer not run: <reason>)` for prelaunch failures or `adversarial lens: in-process fallback (cross-model peer failed: <reason>)` for started failures.
- `not-run`: no peer launched and no usable fallback covers the lens. Distinguish disabled by checkout config, policy, scope, routing and unavailable permissions/capacity.
- `no-usable-output`: the peer ran but returned no valid result and no fallback covered the lens.
- `failed`: a launch or running task failed and no fallback covered the lens. Name the recorded error, and identify unresolved cleanup when applicable.

Record unmet required route, model/effort and independent coverage explicitly. A failure may leave the cross-model pass incomplete while other full-round lenses continue; do not count missing work as coverage.
