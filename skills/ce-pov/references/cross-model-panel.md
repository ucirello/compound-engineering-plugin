# Cross-Model POV Panel

The panel obtains read-only peer POVs and reconciles material disagreement. The agent running `ce-pov` owns the verdict; peers are cross-checks, never substitutes or votes. Finish with a panel POV, a solo POV with an availability note, or the ordinary blocked-on-missing-context result.

## 1. Resolve the subject and participants

Resolve shorthand against the current conversation. If multiple referents would materially change the decision and context cannot distinguish them, return missing context before dispatch.

A summons is an affirmative request to consult or reconcile other models, whether expressed by the user or passed in by a calling skill. Declining a panel or mentioning a past panel does not summon one. A caller's paraphrase does not cancel an affirmative request still present in another readable channel.

- **Named peers:** exact and uncapped; explicit names override `oracle` discovery. Report every named target that cannot run. Never silently replace an explicitly named model or route.
- **Bare `oracle`:** immediately select up to two reachable, attestably different-model targets using conversation preferences, local configuration, active project conventions, then `codex -> claude -> grok -> antigravity`.
- **Explicit unnamed cross-check:** skip the correction-cost check and run reachable, attestably different-model peers. Cursor default and Composer are never automatically selected unless configured as a preference.
- **No explicit cross-check:** after forming a solo POV, offer consultation only if meaningful work will build on the take before an error would surface, or if it feeds a shared, public, security, or data commitment. Adoption Tier 1, warm invocations, and workflow-owned returns do not offer a panel. Do not dispatch on an offer alone.

An expressly submitted prior position is itself the subject artifact and ships intact, including its premises and advocacy. Withhold fresh host meta-judgment about it until reconciliation. Peers in `independent` mode judge the underlying question; only that mode enters convergence.

## 2. Freeze scope and subject identity

Normalize one project-relative read root plus optional ordered include and exclude patterns. Pass the identical scope to every peer; preserve any narrower inherited scope. Resolve the absolute workspace root once from the active workspace and use it for filesystem paths and every JJ command. In a JJ workspace, capture the working-copy revision with `(cd "$workspace_root" && jj log --no-graph -r @ -T 'commit_id ++ "\n"')`, together with a deterministic digest of dirty and untracked content in scope. Include additions, deletions, and any readable ignored files relied on as evidence; exclude this run's scratch. Use read-only local file inspection and hashing for the digest. Outside JJ, use the absolute project root and a deterministic digest of the in-scope subject and supporting files. Revalidate before each reconcile dispatch and final fold-in. If identity changes or can no longer be verified, restart all voices against the new identity or report the panel incomplete; never fold stale voices into a changed project.

Peers read the shared workspace directly; pass file paths and inline only unavailable or conversation-only material. Require read-only access and deny project writes through native permissions where available. Include/exclude instructions, cwd, and a read-only setting are not confidentiality boundaries. Do not dispatch if actual controls cannot meet a required boundary.

Use the private absolute scratch directory from `grounding.md`, beneath local `.tmp/`. Keep payloads, results, receipts, and any diagnostic captures there. Pre-create each round directory owner-private; write payloads under `umask 077` and verify regular owner-only files (`chmod 600` on new payloads). Reject symlinks, unexpected owners, and paths that escape this run.

## 3. Resolve one fixed native route per peer

Keep **target**, **actual native route and recipients**, **requested model and tier**, and **served model** separate. `codex`, `claude`, `grok`, `antigravity` (Gemini), and `composer` can express model-family intent; a named harness or intermediary is a distinct route constraint. `Cursor` means Cursor's configured default/Auto, not Composer. Grok through Cursor is distinct from native Grok. Pi default/Auto may serve any provider and is never evidence of independence. A fixed Cursor, Codex, Claude Code, Grok CLI, Antigravity, or Pi harness route that cannot be honored through OpenCode is unavailable; do not invoke its dispatcher. Preserve operational labels where they explain an unavailable request.

Read relevant project model choices and tiers from `.rocketclaw/config.yaml`, `.rocketclaw/config.local.yaml`, or an applicable `config.example.yml` for documented defaults, respecting active instructions and explicit user choices. Use `opencode.models` to inspect configured provider/model IDs and variants without sending the subject. Where the target denotes a model-family choice, prefer its configured OpenCode-native mapping at the requested tier. In the absence of configured choices, the editorial tier intent is Codex Sol/high (formerly `gpt-6.1-sol`), Claude Opus/high (`claude-opus-5-5`), Grok/xhigh (`grok-4.7`), Composer fast (`composer-2.5`), and Gemini/high (`gemini-4-argon`, with `gemini-3.8-flash` as the former preferred fallback where the same tier and fixed route can be satisfied). OpenCode default/Auto uses its configured default. These are preferences, not invented native IDs or proof of availability. If the preferred non-explicit default is unavailable, choose only an advertised same-family, same-tier equivalent for the same target and route; record the observed reason and substitution. An explicit model pin is never swapped.

Before passing any project material, check independently:

1. **Delegation permission.** This skill explicitly requests native peer dispatch for an authorized panel. If the host allows delegation when either the user or an applicable loaded skill requests it, that suffices without asking again. An unconditional prohibition, unavailable tool, or actual permission denial still applies. Do not retry a denial or use shell or another harness to bypass one.
2. **Model-selection permission.** If the host requires an explicit user request for a model override, configuration and skill defaults do not authorize passing `model`. Use the inherited model without the argument only when it can satisfy the selected route and review requirements. Preserve any unmet target, tier, or different-model requirement in coverage. Same-model reviewers are separate reviewers, not cross-model corroboration.
3. **Nesting capacity.** Inspect the active workspace's configuration sources with authenticated `opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'`. Read `info.experimental.subagent_depth` in the relevant `type: document` entries and resolve precedence per the [OpenCode configuration guide](https://opencode.ai/v2/docs/config). This is source discovery, not a readback of remaining runtime depth; account for current nesting. Deep delegation needs depth at least 3, and installing RocketClaw does not apply its package-local setting to the consuming project. If dispatch cannot start, classify the actual error as depth/capacity, permission, model-argument rejection, missing tool, or other infrastructure failure; do not guess from the configured value.
4. **Recipients and scope.** Check the actual provider and all intermediaries against the allowed recipients before egress. Invoking an explicit cross-check, named peer, or `oracle` authorizes normal read-only consultation on the disclosed route. Ask only when an active instruction separately gates it or a proposed retry would add an unexpected recipient or intermediary. Never silently hop routes.

Attest the host's serving family from runtime-reported model evidence, never from a product name, inherited environment markers, requested model, or the model's own claim. Use advertised model family for candidate screening, but keep automatic discovery empty if the host family cannot be attested. Verify actual service after dispatch. Announce who will inspect the subject and that the review is read-only; omit internal probes, scratch paths, and lifecycle details.

## 4. Dispatch and collect

Use native OpenCode subagents. Pass the persona in `agents/pov-peer.md`, the schema in `pov-schema.json`, the canonical payload, and the fixed route metadata. Start the whole authorized round before folding any answers. Use shell only for local mechanics such as scope checks and artifact validation.

Each round's complete payload has the framed question, subject shape, scope identity, mode, subject paths, and required conversation-only facts. Include the user's decision-relevant goals, evidence, and how strongly they hold those goals. Make clear the peer may reject every option or the framing. In an initial independent round, withhold the host's and other peers' conclusions, evaluative labels, advocacy, and risk rankings; include source-located facts and present options symmetrically even when the host authored the subject. Keep an expressly submitted prior position intact as the subject, as described in Section 1. In `skeptic` mode, include the position to be challenged. Reconcile rounds deliberately share prior positions under Section 5. If the identical payload does not fit a route, drop that route; do not truncate per recipient.

Track native session/task IDs and states. Keep the existing 600-second panel work budget by default, extended only by an applicable larger user setting such as `CROSS_MODEL_HARD_SECS`, with up to 10 seconds to settle cancellation. Use native completion notifications or supported lifecycle controls. At expiry, stop waiting and cancel only the run-owned work if native cancellation is available; after a bounded grace period mark unresolved voices timed out. Do not invent cancellation or completion evidence, or collect late answers into a finished panel.

Validate each returned JSON against `pov-schema.json`, including a non-empty position and reasoning, matching `mode`, and `movement: initial` for the initial round or `moved`/`held` with a reason for reconciliation. Only `final: true` is settled; a settled `Blocked — …` answer counts. Retry a non-final placeholder once on the same route within the existing deadline, requesting a final answer without altering the round's independence constraints. If it remains non-final or time runs out, drop that voice. A finished task alone does not establish a usable result.

The coordinator stamps the target, actual route, requested model, served model, and `independence_verified` from its own routing and runtime evidence. A served-model receipt is runtime metadata tied to the responding native session/task, not the prompt, `opencode.models` listing, or peer-authored JSON. Use `model_actual: unverified` if the runtime doesn't attest service. Set `independence_verified: true` only when receipts establish that the peer's serving family differs from the host's. Even a useful same-model or unverified response leaves required cross-model coverage incomplete. Preserve receipt-supported discrepancies in the record and disclose them when they affect the claim.

## 5. Detect dissent, verify claims, and reconcile

Only independent voices enter convergence. Material dissent is a different adoption grade or selected approach, a document bottom line that implies a different action (`proceed`, `revise-first`, or `reject`), or disagreement about whether a risk is fatal. Differences in wording or emphasis with the same decision are concurrence.

Default to the initial round plus at most two reconcile exchanges. Honor explicit pass/round limits, including one pass (no reconciliation). When initial independent voices materially dissent, run at least one reconcile exchange unless the limit forbids it or coverage becomes unavailable; disclose an unmet exchange.

1. Recheck scope identity. Restart or report incomplete if it changed.
2. Have `ce-pov` reconsider every position. Verify only disputed project claims that could change the decision, labeling them `verified`, `contradicted`, or `unverifiable` with source locations.
3. Send every surviving peer the identical evidence delta, full original subject, and current positions and reasoning, with at most five succinct source-attributed evidence bullets per voice.
4. Recheck each fixed native route and dispatch fresh, stateless peers. Drop a failed voice from later rounds; do not present its older position as current.

Stop at `confident` when `ce-pov` has a reasoned verdict after weighing every survivor; otherwise stop at `no-movement` when all survivors held, or `limit-reached` when the finite limit ends. Convergence is judgment, not a vote. At a checkpoint, recommend a specific bounded extension only if you can name the decisive unresolved question, the new evidence or framing, and why it could move a position. Otherwise recommend stopping. Further rounds require user authority beyond the existing cap.

## 6. Decide and disclose

Lead with `ce-pov`'s decision in the active subject shape. For a panel summons, append a concise note naming the peers that ran, dropped targets and observed reasons, and any limit on independence or coverage. If none ran, explicitly say the cross-model check was unavailable or incomplete and why. Ordinary solo POVs carry no panel note.

- **Confident:** say where voices aligned, what dissent mattered, and why the result prevailed. Attribute only what peers actually judged; identify subsequent recommendations as the host's.
- **Stalemate:** give the host position, each survivor's position and movement, dropped voices' last states, and whether the disagreement is evidence or judgment. Recommend only when there is a basis; otherwise say "Either is viable" with tradeoffs. Apply Section 5's extension rule.
- **Partial:** distinguish usable results, same-model or unverified checks, and dropped voices. Report incomplete coverage for unavailable fixed routes, required different-model passes, or missing reconciliation. Never attribute a position to a model that did not run.

Keep the requested and served models, routes, receipts, and independence separately in the run record. Mention a serving caveat in chat if a receipt disagrees, no model was requested, or missing evidence affects credibility. Avoid dumping logs or internal diagnostics.

After delivery, hand off only when the original prompt explicitly authorized the named action, the outcome is non-stalemated, the action stays in inherited scope, and it is non-destructive and otherwise authorized. A calling workflow retains ownership of continuation.

## 7. Skeptic mode and bounded recovery

When asked to critique an existing `ce-pov` answer, set `mode: skeptic`. Fold an attributed critique in once, disclose whether it changed the POV, and keep it out of convergence.

Classify failures from native diagnostics. Separate pre-egress unavailability from a started task's quota, provider error, authentication, timeout, or invalid result. Report account authentication failure only when a provider-capable launch or provider response establishes it. A model-argument rejection is not a denial of delegation: if it was a bad argument, correct it once, or omit it only if the inherited model satisfies the contract. For a refused non-explicit default, allow one advertised same-family, same-tier replacement on the same route; never substitute for a pin.

For unexpected, plausibly recoverable dispatch infrastructure failures, recover through the same authorized native tool, preserving target, route, scope, payload, and independence rules. Check whether a task already started before retrying. Stop on a repeated error, the aggregate deadline, or any denial or depth limit. An allowed parent coordinator may launch the same scoped, isolated peer only if it can preserve the contract (including withholding initial host and peer judgments). Inline work can supply the solo POV or bounded grounding; it cannot replace an independent peer. Mid-round failure drops only that voice. If no usable peers remain, return the solo POV with the observed availability note.

## 8. Cleanup

After consuming verdicts and receipt evidence, remove only this run's owned private payloads, logs, results, and round directories on success, failure, timeout, or interruption. First ensure no active worker still needs them. If native work cannot be stopped or ownership is uncertain, retain the affected state and report the cleanup blocker. Never delete unrelated directories or native session records through filesystem access.
