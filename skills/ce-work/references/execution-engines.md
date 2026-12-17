# OpenCode Implementation Routing

Resolve who authors the code before the first implementation write, even for trivial or bare-prompt work. An implementer gets no finishing authority: standalone runs resume `references/shipping-workflow.md`; return-to-caller runs follow `references/return-to-caller.md`. Knowledge work keeps its carve-out.

## Resolve the binding

Within the host instruction hierarchy, consult current task intent, still-active session intent, a typed caller binding at its recorded provenance, active project instructions, enabled workspace configuration, then ordinary OpenCode defaults. Lower authorities fill unspecified details only. Incidental references to a model or harness do not activate a route. Surface equally authoritative conflicting assignments.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two workspace files.**

- Read `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml`. Missing files are skipped, including when ignored by JJ.
- Use the first active value per key. For scalars, empty is unset and invalid values continue to the next layer, then the skill default. A present list or map, including an empty one, replaces that whole key.
- `docs_root` is shared-config-only.
<!-- ce-config-layers:end -->

Resolve `work_engine_mode` (`off | prefer | require`), ordered `work_engine_preferences` (objects with `harness` and optional `model`) and `work_engine_effort` (a map keyed by harness) independently. `off` disables only the standing route preference. A typed binding supplies exactly one candidate with `mode`, `target`, `model`, and `source`. Keep exact model pins and source provenance; apply configured effort to the selected target even when the binding is supplied by the caller. Interpret an explicit “only” or equivalent as requirement-strength. Neither strength authorizes broadening authority.

Preserve legacy request identities in receipts: `composer` denotes a Composer-family base served via Cursor, `grok`'s native route is distinct from a Grok model served through Cursor, and a harness with no model pin means that harness's configured default. Those are requested identities, not OpenCode model aliases. For example, a standing `cursor`/`composer` preference remains visible as unavailable if the exact intermediary is missing; use the next configured candidate only when authorized. An `opencode` preference with a model pin uses that exact discovered model. A malformed effort map supplies no effort; report it once. A well-formed requested effort that cannot be applied makes that route unavailable rather than silently running at another effort level.

## Qualify the route before dispatch

Use OpenCode's model discovery (`opencode.models` or the available native model catalog) and native subagents. Model and effort selectors are data. An explicit provider/model and effort are eligible only if OpenCode can deliver them as requested; a model-only request can use a verified exact native identity, but a named intermediary is not fulfilled by a similarly named provider or model. Preserve the configured ordering and record why each skipped candidate was unavailable. Never launch another harness, shell out to select a recipient, or use shell to bypass a host restriction. Shell is for the scoped checks and JJ mechanics run by the parent or worker.

Determine actual host permission from the available tool and its responses. A skill-authorized delegation suffices under a user-or-skill rule; an unconditional denial still holds. A model override can separately require explicit user selection: omit it when inherited execution is sufficient, and disclose any unfulfilled pin, effort or different-model request. Never treat model rejection, a missing tool or denial as a depth/capacity error; no retry or alternate tool to bypass a denial. Queue when actual depth or capacity is exhausted. Eligible inline or parent execution must preserve the stated coverage and independence; record incomplete work if it cannot.

Before dispatch, record the author, requested/actual route and model, effort, permitted material and unit/workspace boundary, applicable host restrictions and limits. Workspace isolation contains accidental concurrent edits; it does not enforce a security sandbox. Stop if required confinement cannot be provided. A request that resolves to the current model and native route needs no special worker solely for routing. If the authorized candidates are exhausted before dispatch, either mode reports the unavailable route and actual native fallback once; use the session model only when that still honors the task's limits. Neither mode swaps an in-flight recipient. After dispatch use `references/cross-model-execution.md` for attempt reconciliation and any authorized recovery.

For bare prompts, establish a concrete goal, bounded scope and authoritative verification in Phase 0 before any dispatch. Use a private brief with the request, goal, expected scope, acceptance and verification, constraints/exclusions and conservative P-units. Omit unrelated context and credentials. When goal, scope or verification is unclear, clarify or plan rather than delegate scope discovery as implementation.

Read `references/execution-strategy.md` before scheduling workers. Anchor progress in verified JJ changes and the task tracker throughout long runs.
