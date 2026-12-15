# Cross-Model Judgment Pass

Run this additive pass only when normal persona selection activates any of `adversarial-document-reviewer`, `product-lens-reviewer`, or `security-lens-reviewer`. The always-on and convergent lenses do not trigger it. Run each activated judgment lens and one whole-document sweep through a single suitable OpenCode model route, in separate fresh reviewer contexts. Keep each local twin. A failed or unavailable peer does not block local review, but the owed cross-model coverage is incomplete.

## Step 1 — Resolve one fixed route

Apply `references/subagent-model.md` to delegation, model-override permission, and remaining nesting depth separately. Use the runtime's serving `provider/model` to attest the host model family and provider; an environment marker, intended model, or assistant assertion is not a serving receipt. If the host family cannot be attested, skip automatic cross-model dispatch and report why.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repo files.**

- Read `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`). Missing files are skipped. Ignore status does not change resolution. Outside a JJ workspace there are no checkout settings.
- Use the first active value. For scalars, empty is unset and invalid values continue to the next layer, then the default. For lists and maps, a present key, including an empty list or map, replaces the whole key.
- `docs_root` uses `config.yaml` only.
<!-- ce-config-layers:end -->

Resolve `cross_model_review_mode` first: `auto` is the default; `off` disables automatic egress before any peer selection or dispatch unless the user explicitly requests the pass for this run. A configured peer or project preference does not override `off`; a live user prohibition overrides `auto`. Report a checkout opt-out distinctly.

Resolve the target in order: explicit conversational preference, layered `cross_model_peer`, active project-instruction preference, then first available attested-different target in `codex → claude → grok → antigravity`. Cursor default and Composer are opt-in targets. Use `opencode.models` to resolve exact OpenCode provider/model IDs and supported variants; catalogue presence is capability evidence, not permission or a serving receipt. These target keys describe the intended family and tier:

| Target | Preferred model and effort |
|---|---|
| `codex` | GPT-6.1 Terra, high; editorial fallback GPT-6.1 Sol, high |
| `claude` | Claude Opus 5.5, high |
| `grok` | Grok 4.7, extra-high; explicitly selected Cursor route intends its high/fast preset |
| `antigravity` | Gemini 4 Argon, high; editorial fallback Gemini 3.8 Flash |
| `composer` | Composer 2.5, fast |
| `cursor` | Cursor default/Auto; requires served-model evidence for independence |
| `opencode`, `pi` | Resolve the selected provider/model pin; an unknown serving family cannot establish independence |

Dispatch only through OpenCode's native subagent tool. A model-family preference can resolve to an OpenCode model of that family; if a user or configuration requires a specific intermediary or fixed route, verify OpenCode can honor that route as requested or report it unavailable. Never infer intermediary equivalence or start another harness. Layered `cross_model_model` and `cross_model_effort` pin model and variant for the selected target, with conversational requests taking precedence. Validate both against the target and advertised OpenCode options. An incompatible explicit pin skips the pass with a named reason. When an editorial default is demonstrably unavailable, a documented fallback or closest available same-family, same-target model may be selected once; retain the recipient restriction and disclose the actual selection before sending content. Antigravity's editorial fallback is limited to the one listed above.

`CROSS_MODEL_PEERS`, when set and nonempty, must sanction the selected target and every actual intermediary/recipient. Preserve the `cursor`/`composer` alias for the Cursor intermediary; `grok` alone does not sanction routing through Cursor, and `antigravity` must be sanctioned literally (not by `gemini`). When unset or empty, the invoking review plus disclosure sanctions the eligible route, subject to actual host permissions. Different recipients require new resolution, sanction, and disclosure. If the host needs explicit user model selection and none was given, do not send an override. Only run an inherited route if it is verified to match the fixed route and independence requirements; same-model local reviewers do not cover the cross-model pass.

## Step 2 — Disclose and dispatch

Before sending content, announce the target, native route, recipients, requested model/effort, and the document content that will leave the machine (including the full document for the sweep). Call it an independent cross-model review only when different serving families are attestable; the named requested model is not a claim about the model that answered. In non-interactive mode, record the same pre-egress disclosure in the run audit outside the final result block. Do not probe credentials before dispatch or assume an authentication-shaped error proves the user's account is logged out.

Dispatch in the same bounded wave as local reviewers, with the same brief and schema. Inline the selected persona, schema, and content for peers rather than giving them project paths to read. Unified-artifact trio peers get their local twin's exact slice; legacy trio peers get the full document. Also dispatch `whole-doc` exactly once, with the full document and `references/personas/whole-doc-reviewer.md`; this sweep has no local twin. Peer payloads carry the round-1 decision framing; later-round suppression still applies at synthesis.

Use a fresh, read-only, document-only peer context. Require native tool restrictions that prevent accessing unrelated files or making changes; do not widen tool permissions, attach project context, or substitute a shell or different harness to supply missing isolation. If the native tool cannot provide the required scope, record the affected pass as unavailable.

## Step 3 — Collect bounded outcomes

Record a dispatch receipt per lens (fixed route, requested model/effort, content scope, and native task/session ID when started). Poll or wait only via bounded native operations. Keep one shared peer budget, `CROSS_MODEL_HARD_SECS` (default 1200 seconds), from the end of the initial dispatch wave; do not restart the clock for retries. When the native runtime exposes an idle timeout, keep the 480-second idle bound within that budget. Classify temporary active-slot backpressure separately from an actual nesting limit. If a correctable infrastructure error affected dispatch, make at most one same-route recovery within the shared deadline, holding recipient, model, scope, and permissions fixed. Do not retry a permission denial, an exhausted nesting limit, or an explicit model pin that was refused. After a positive overload response (HTTP 529), one same-route retry is allowed within the deadline. Do not retry quota failures or silently select another recipient.

Before synthesis or returning, collect every started task's terminal outcome, including failures. At the deadline, use the supported cancellation or release operation for tasks still running and collect their final state with a bounded wait. If no supported operation or terminal receipt is available, retain evidence and report the unresolved task; do not claim cleanup succeeded. For each owed lens distinguish policy/condition skip, unavailable route or permission, infrastructure failure, started failure/timeout, and unusable or unverifiable result. Name loss of the whole-document sweep whenever it does not fold. A valid empty result means no additional issues.

Validate results against `findings-schema.json`. Normalize `reviewer` to `<reviewer-name>-<provider>` and downgrade peer-only `safe_auto` to `gated_auto`. Keep `cross_model_target`, `cross_model_harness` (`opencode`), `cross_model_route`, `model_requested`, `effort_requested`, `model_actual` (runtime receipt or `unverified`), and `independence_verified` with the result. Verify independence from runtime evidence of the actual distinct serving family/provider, never from model-authored result fields or a successful request alone. A verified disagreement between requested and served model must be reported and cannot fulfill a mismatched fixed route. A valid unverified result may be attributed as review evidence; it cannot promote agreement or satisfy owed independent coverage.

Fold usable results only if the review proceeds to synthesis. If receipts or artifacts are written, keep them in the private workspace-local run directory described in `references/synthesis-and-presentation.md`; read back and verify the matching review, lens, and task identity before accepting a stored result. Remove only owned, consumed dispatch scratch after collecting and classifying outcomes. Preserve unresolved evidence. Report Coverage and the structured `peer.outcome` using `references/synthesis-and-presentation.md`; use `folded` only when every owed eligible lens (including `whole-doc`) folded a verified, different-provider result on the resolved route.
