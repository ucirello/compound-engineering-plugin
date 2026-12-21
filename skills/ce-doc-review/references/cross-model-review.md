# Cross-model judgment pass

For a full review with any activated judgment-trio lens, dispatch one native peer per activated trio lens and one `whole-doc` peer per document. The sweep uses `references/personas/whole-doc-reviewer.md` and the full document; the lens peers use the same slices and persona briefs as their primary reviewers. Start them in the same bounded dispatch wave under `references/dispatch.md`. Give each peer just the document scope and review instructions it needs, tell it to use no tools and make no edits, and provide its slice or full text, template, and schema inline. Never give it prior reviewers' findings.

## Resolve a single route

1. Check actual delegation permission and `cross_model_review_mode` before any peer dispatch. `auto` is the default; `off` skips unless the user explicitly asks for a cross-model pass this run. A live prohibition or actual denial takes precedence. Read checkout settings as in `references/subagent-model.md`.
2. Select a target in this order: user's live request, `cross_model_peer` in checkout config, active project instructions, then the first usable different-provider target in `codex → claude → grok → antigravity`. Cursor and Composer are opt-in. Preserve configured route names as recipient constraints: Codex targets OpenAI, Claude targets Anthropic, Grok targets xAI, Antigravity targets Gemini, and Cursor and Composer require a matching attested route. `opencode` can resolve to a concrete native model; a legacy route such as `pi` that requires an intermediary unavailable in OpenCode cannot be satisfied by launching its harness. Never silently swap an explicitly selected target, required intermediary, or recipient.
3. Discover available models with OpenCode's native model discovery (`opencode.models` when exposed). Verify the serving model of the session from runtime evidence; never infer it from the product name or a child's self-report. Apply `cross_model_model` and `cross_model_effort` exactly when pinned, with live user choices taking precedence. Keep one concrete model per route, with the editorial preference of high reasoning, extra-high for native Grok, and the highest applicable preset for Cursor/Composer. Pass model and effort only when the host permits those arguments and exposes support. A preference or configuration alone is not permission to override; an inherited model qualifies only if it demonstrably satisfies the resolved route and differs from the primary model and provider. If no permitted route fits, record why and mark a required pass incomplete.
4. If `CROSS_MODEL_PEERS` is set and nonempty, apply it as a recipient allowlist to the target and every intermediary. `cursor` or `composer` sanctions the Cursor intermediary, but a Cursor-default target requires `cursor`; `grok` alone does not sanction Grok via Cursor, and Gemini does not alias `antigravity` for this allowlist. An unset or empty value imposes no filter. Before sending document contents, disclose the resolved target, model, reasoning preference or requirement, and route in the team announcement or the non-interactive audit output. Skip with an observed reason if the route cannot be attested, allowed, or supplied.

Editorial model preferences, resolved to real native catalog IDs only:

| Target | Preferred model | Reasoning |
| --- | --- | --- |
| `codex` | `gpt-6.1-terra`, then `gpt-6.1-sol` | `high` |
| `claude` | `claude-opus-5-5` | `high` |
| `grok` | `grok-4.7` | `xhigh`; the Cursor route, where attested and permitted, uses its high/fast preset |
| `antigravity` | `gemini-4-argon`, then `gemini-3.8-flash` | `high` |
| `composer` | `composer-2.5` | fast preset |
| `cursor`, `opencode`, `pi` | route default, only with a concrete attested serving model | route default |

Resolve any editorial fallback once before sending contents, or once on an actual pre-dispatch model rejection, within the same approved recipient and route. Disclose any change before sending and keep one concrete selection across the wave. A user or checkout pin runs exactly or is unmet.

## Collect and fold

Use OpenCode subagent lifecycle and actual errors. Queue concurrency rejections rather than treating them as nesting exhaustion. Before the wave, set one wall-clock deadline from valid positive `CROSS_MODEL_HARD_SECS` (default 1200 seconds), capped by any shorter host or caller deadline; do not reset it on retries. One corrected invocation or recoverable same-route retry may run within that deadline; stop on repeated failure, denial, exhausted depth, timeout, or unavailable required model. Never shell out to another harness to recover. Before cleanup, record the actual provider or native dispatch errors and distinguish a pre-dispatch skip from a started or indeterminate failure. Collect started workers before synthesis and use supported termination or release only for this run's workers. Keep primary lenses when a peer fails and explicitly report missing whole-document coverage; there is no primary whole-doc twin.

Validate each native return against `references/findings-schema.json` before folding. Preserve the lens and actual native model/route with the return; set `independence_verified: true` only in coordinator metadata when runtime evidence confirms a separate context and different serving model and provider. A requested model, an unverified default, a same-model context, or inline work cannot establish cross-model corroboration. Keep any saved result or diagnostic in the private local `.tmp/` review run directory. Follow `references/synthesis-and-presentation.md` for peer Coverage and independent corroboration. An optional peer loss remains non-blocking; unmet explicit cross-model or fixed-route requirements leave the review incomplete and rule out a success handoff.
