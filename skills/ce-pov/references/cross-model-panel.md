# Cross-Model POV Panel

The panel obtains separate peer judgments and reconciles material disagreement. ce-pov owns the decision. Each run ends with a panel POV, a solo POV with an availability note, or the ordinary blocked-on-missing-context result.

## 1. Resolve the subject, host, and participants

Resolve conversational shorthand against the active conversation. If several plausible referents would materially change the POV, return the missing context. A summons is an affirmative request to consult or reconcile peers: named peers, a cross-check, or `oracle` in the user's wording or calling skill's arguments. A refusal or mention of a past panel is not a summons, and a caller's paraphrase does not cancel a summons visible elsewhere.

Apply one branch:

- **Named peers:** announce and attempt every exact target; named targets override discovery and its cap. Distinguish a model family from a fixed external harness (for example, Composer versus Cursor default/Auto).
- **Bare `oracle`:** select up to two reachable candidates with an attestably different intended family, using conversation preference, local configuration, active project conventions, then the default family order OpenAI/Codex, Anthropic/Claude, xAI/Grok, Google/Gemini. Cursor default and Composer are never selected automatically unless configured as a preference. If the host family cannot be attested, do not guess a different one.
- **Explicit unnamed cross-check:** skip the correction-cost check and apply the same automatic count and selection rules.
- **No explicit cross-check:** after independently forming the POV, offer a panel only when meaningful downstream work will rely on it before an error would surface or it feeds a shared, public, security, or data commitment. Adoption Tier 1 and warm invocations are ineligible. An offer does not authorize dispatch.

A prior-opinion subject (the user's stated view or ce-pov's prior answer) ships intact as the artifact. In `independent` mode peers answer the underlying question for themselves. Withhold only fresh host meta-judgment formed after the summons. A `skeptic` critique does not enter convergence.

## 2. Normalize scope and freeze project identity

Resolve the absolute JJ workspace root using `jj workspace root`, or the absolute physical project directory for a confirmed non-JJ project. Normalize one read root relative to that project root and any ordered include/exclude patterns. Default to the project root and never broaden a narrower scope. Pass the identical scope to every peer, including both roots. Peers inspect existing files in the same working tree; inline only material unavailable there. Restrict peer tools to read and search where supported and tell peers not to edit or inspect outside scope. Treat prompt-only patterns, cwd, and tool declarations as cooperative unless enforced by the host; do not promise a confidentiality or write sandbox.

Capture one project-scope identity before dispatch. In JJ, from the absolute workspace root, resolve and record the working-copy parent commit IDs (`jj log -r '@-' --no-graph -T 'commit_id ++ "\n"'`, sorted for a merge). Pair this base with a deterministic digest of the actual in-scope working tree, covering dirty and untracked content, including names, file bytes, executable mode, and symlink targets without following them outside scope. Use the same ordered scope rules and traversal each time; exclude control metadata and this run's own private artifacts from the fingerprint and peer read scope. For a non-JJ project use the same working-tree digest without a revision. If the identity cannot be established, report incomplete coverage. Include it in every peer brief and revalidate before each reconcile dispatch and final fold-in; on change, restart all voices on the new identity within the authorized budget or report incomplete coverage without folding stale results.

Keep any payloads, results, and logs under the absolute Phase 1 scratch directory from `references/grounding.md`. Create round directories privately and use `umask 077` and mode `600` for payloads.

## 3. Resolve and announce fixed native routes

Check three independent gates before dispatch:

1. **Delegation permission.** This applicable skill explicitly requests native OpenCode subagents for an authorized panel. If the host permits user- or skill-requested delegation, no additional delegation approval is needed. Honor unconditional prohibitions, actual denials and separately required external-consultation approval. A named peer, explicit cross-check or `oracle` authorizes the ordinary read-only panel under those boundaries.
2. **Model-selection permission.** Honor the requested target and the project's configured model/tier in its active `config.yaml` / `config.local.yaml` settings. Use `opencode.models` to resolve supported provider/model IDs and variants before sending project content. If the host requires an explicit user model request, omit the optional `model` argument unless the user made one. An unnamed request for different models or a configured tier does not grant an override. An inherited-model peer may run when it satisfies the request and can provide a useful separate review; it is not a substitute for a required different-model pass or fixed route. Record and disclose those requirements as incomplete when unmet.
3. **Runtime nesting depth.** From the actual project location, inspect the authenticated OpenCode V2 configuration sources with `opencode api get '/api/config?location%5Bdirectory%5D=<percent-encoded-absolute-project-directory>'`. This is an array of source entries; examine `info.experimental.subagent_depth` on the applicable documents and resolve precedence, including any higher-precedence config. Compare the configured limit to the current native session's nesting from its parent chain if exposed. A package-local setting does not establish the consuming project's limit, and configuration discovery alone is not live capability proof. If runtime depth is uncertain, use the actual result of the authorized native dispatch and distinguish depth/capacity from permission denial, model-argument rejection and missing tooling. Do not change configuration, retry a denial or evade a depth limit. For deep delegation, the user-level `experimental.subagent_depth` prerequisite is at least `3`; the active configuration must preserve it.

Bind a concrete OpenCode native route, requested model or explicit inherited/auto choice, provider, and any actual intermediary. Check the permitted external recipients, including any `CROSS_MODEL_PEERS` allowlist, before egress. If it is set, the target and every external intermediary must be sanctioned; an unmapped recipient is unavailable. A family alias can map to its compatible native model; a fixed external harness or intermediary without a native equivalent is unavailable. Never substitute a different harness for that route or an exact user-named model. An observed unsupported default allows one closest permitted same-family, same-tier replacement on the same route with the same recipients; record the observed reason. A changed recipient or intermediary requires disclosure and approval before launch. Do not infer authentication or runtime usability from model discovery.

Announce who will review and that the review is read-only before dispatch. Avoid internals unless they matter to the decision. Preserve target, actual route/harness, requested model, served model and serving family separately. Learn the host's served family only from trusted runtime evidence. Set `independence_verified: true` only if an OpenCode runtime receipt or session metadata attests a different served family from the host's. A catalog listing, requested ID or peer self-report is not a receipt. Keep `model_actual: unverified` when no receipt is available.

## 4. Dispatch and collect

Build one complete canonical brief with the framed question, subject shape, normalized scope, identity, mode, paths to the subject, and necessary conversation-only material labeled as such. Seed a fresh generic native OpenCode subagent for every peer with `references/agents/pov-peer.md` and `references/pov-schema.json`. Start all permitted peers before waiting. Use shell for local preparation, validation and cleanup, never to launch another dispatcher or bypass native gates. If a route cannot accept the identical complete brief, drop that route without truncating its copy.

An initial `independent` brief includes source-located facts, the user's decision-relevant goal and any evidence they supplied, and the subject itself. Withhold every other voice's conclusions and fresh host interpretations, risk rankings, advocacy, and recommendations. Frame options symmetrically and allow rejection of every option or the framing itself. If an existing position is the subject, preserve it intact as specified in Section 1. A `skeptic` brief includes ce-pov's frozen position. A reconcile brief follows Section 5.

Record the native task or session ID and start time for each launch. Collect terminal outcomes via native results/completion notifications. Bound the round by `CROSS_MODEL_HARD_SECS` (600 seconds by default, honoring an explicit larger positive value) plus up to 10 seconds to settle or cancel outstanding tasks. Use native timeout or cancellation when available and stop waiting at the deadline; if cancellation cannot be confirmed, disclose it. Use only results attributable to this run and round. A completed task alone does not establish a usable result.

Accept one schema-shaped JSON object with the expected `mode`, nonempty `position` and `reasoning`, and `final: true`. A settled `Blocked — …` with a reason counts. Initial responses require `movement: initial`; reconcile responses require `moved` or `held` with an explanation. Retry a non-final answer once with the final-answer requirement on the same route, inside the same deadline; if still non-final or out of time, report it as unavailable. Bind the schema's attribution fields to native dispatch records and runtime evidence yourself.

Use actual terminal diagnostics to distinguish prelaunch failures from launched outcomes such as quota, timeout, invalid result, provider rejection, or authentication failure. Attribute authentication failure to the user's account only when provider-capable dispatch or a provider response establishes it. Report the observed issue and remediation where proven, without inferring a logout from a generic failure. Use the bounded recovery in Section 7 for dispatch errors.

## 5. Detect dissent, verify claims, and reconcile

Only `independent` voices enter convergence. Material dissent changes the adoption grade, selected approach, reader action (`proceed`, `revise-first`, `reject`), or whether a risk is fatal. Differences in wording, emphasis, confidence, or details with the same decision do not count.

Default to one initial round plus at most two reconcile exchanges. Follow an explicit user limit instead; one pass means no reconciliation. If material dissent remains after the initial round, run at least one authorized reconcile exchange before stopping where dispatch and scope identity allow it. If that exchange cannot run, disclose incomplete reconciliation.

1. Revalidate scope identity and reconsider every current position.
2. Verify disputed project claims that could change the decision. Classify each as `verified`, `contradicted`, or `unverifiable` with source locations when available.
3. Send the same complete evidence delta, original subject and every surviving voice's current position and reasoning, with at most five succinct source-attributed evidence bullets per voice, to each survivor.
4. Re-resolve fixed routes and dispatch fresh stateless sessions. Same recipients require no new approval; unexpected recipients or intermediaries do. Drop failed voices from later rounds and do not reuse older positions as current.

Stop at `confident` when ce-pov has a reasoned judgment after weighing every survivor; `no-movement` when all survivors held and ce-pov is still unsure; or `limit-reached` when the authorized exchanges are exhausted without confidence. Convergence is not a vote. For `no-movement` or `limit-reached`, recommend a bounded extension only if you can state the unresolved decision-relevant question, new evidence or framing, and why it could move a position. Additional rounds require approval unless already within the user's explicit finite limit.

## 6. Decide and disclose

Lead with ce-pov's judgment in the requested shape. After a summons, always include a compact panel note naming who ran and who did not, with observed reasons. Name peers by target and requested model; mention serving differences or lack of verification when no model was requested, a receipt disagrees, or independence matters. A receipt-less result is a separate voice but cannot complete required cross-model coverage. If a required different-model pass, fixed route, or reconcile step was unmet, say coverage is incomplete even when a useful solo or partial judgment survives.

- **Confident:** state where voices aligned, name material dissent and why it did not prevail, and distinguish the peers' judgments from any recommendation ce-pov added later.
- **Stalemate:** state ce-pov's current position, each survivor's position and movement, each dropped voice's last state, and whether the split is in evidence or judgment. Recommend when supported; otherwise give the viable options and tradeoffs. At the cap, state whether to stop or add a specific authorized extension.
- **Partial or no survivors:** report the useful judgment and the surviving or dropped targets with their actual outcomes. With no survivors, state “cross-model check unavailable or incomplete,” including when no dispatch could start. A solo POV without a summons needs no panel note.

Follow Phase 4 and `references/followup.md`: hand off only if the original prompt authorizes the named action, the result is non-stalemated, the action stays in scope, and it is non-destructive and otherwise authorized. The calling workflow owns continuation.

## 7. Skeptic mode and bounded recovery

Fold a valid attributed `skeptic` critique into ce-pov once and disclose whether it changed the decision. Exclude it from convergence. A peer failure drops only that voice; it does not block the ordinary POV.

If the native dispatch fails before launch, correct a new recoverable tool argument once or retry an observed transient infrastructure failure on the same permitted native route while the round has time. Stop on repeated failure, a missing tool, a permission denial, exhausted nesting capacity, or the deadline. If a rejected optional `model` argument can be omitted, do so only if inheritance still satisfies the route; report fixed-model or independence gaps. A parent coordinator may perform the dispatch only when the existing review contract permits that handoff and its session meets all gates and can preserve the blind brief and scope. Inline analysis can support the solo POV but is not peer coverage.

## 8. Cleanup

Settle or cancel native tasks where supported. Clean up this run's scratch payloads, results and raw logs on success, failure, timeout and interruption; retain an explicitly requested deliverable. Remove only verified files and directories beneath the private run root. Follow the host's session lifecycle for native records; do not promise that local cleanup erases host-managed transcripts.
