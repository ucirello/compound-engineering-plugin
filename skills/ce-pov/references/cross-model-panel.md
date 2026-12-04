# Cross-Model POV Panel

Use fresh native OpenCode subagents to obtain peer positions and reconcile material disagreement. The agent running `ce-pov` weighs the evidence and delivers one decision. The panel is read-only and additive: incomplete peer coverage does not block a grounded solo POV. The ordinary grounding floor still applies.

## 1. Resolve the subject and participants

Resolve shorthand such as “the approach” from the conversation. Return missing context when several materially different subjects fit and the available evidence cannot distinguish them.

A panel request is an affirmative ask in any readable invocation context, including calling skill arguments, to consult named peers, gather independent opinions, pressure-test, or reconcile. `oracle` is shorthand for immediate panel convergence. A refusal, a mention of earlier consultation, or a request for `ce-pov`'s take alone is not a panel request.

- **Named peers:** try every exact target, without an automatic cap. A named target overrides automatic discovery. Never swap an explicitly named model or required intermediary; report it separately if unavailable.
- **Bare `oracle`:** select up to two reachable targets expected to serve a different model family, considering conversation preferences, project configuration and conventions, then `codex -> claude -> grok -> antigravity`. Use published OpenCode model identity to make this selection; actual independence still needs a receipt. If the host's serving family is unknown, do not guess. `cursor` default/Auto and `composer` are considered only when named or configured.
- **Explicit unnamed cross-check:** use the same discovery and count without judging whether a panel is worth offering. If separate reviewers can satisfy the request without a different model, independently brief suitable inherited-model peers when authorized, and disclose the limits of that coverage.
- **No request:** after forming the solo POV, offer a panel only when downstream work will rely on the take before an error would surface, or the take feeds a shared, public, security, or data commitment. Adoption Tier 1 and warm mid-session invocations are ineligible for proactive offers. Do not offer in a return to a calling workflow. Do not dispatch before acceptance, and include no panel note for a solo run without a request.

When the subject is an already-formed opinion, send that opinion intact as the artifact under review, whether the opinion originated with the user or the host. In `independent` mode, peers answer the underlying question themselves. Keep any fresh judgment formed by the host in response to the panel request out of the first round. If asked to critique the host's position itself, use `skeptic` mode; that critique does not enter convergence.

## 2. Normalize scope and freeze project identity

Resolve the target's absolute JJ workspace root, or the local project root outside a JJ workspace. Normalize the allowed read scope once as a root relative to that project root plus any ordered include/exclude patterns. Default to the whole project; never broaden a narrower scope. Give every peer the same scope. Point peers to subject files they can read directly from the shared tree. Include material inline only when unavailable there, such as conversation-only material.

Use the narrowest native read permissions available. Tell each peer to avoid writes, mutating commands, and reads outside the declared scope. Treat prompt-only rules and a working directory as cooperative controls. If real containment or enforced read-only access is required and the native tool does not provide it, do not dispatch. Disclose the provider and any actual intermediaries that will receive project content. Do not assume provider access excludes secrets in the allowed scope. External research queries use only public terms, as specified in `references/agents/pov-peer.md`.

Before launch capture a scope identity: the committed parent commit IDs of `@` and a deterministic digest of current in-scope working-tree content, including dirty and untracked files. For the parent IDs, run from the absolute workspace root:

```bash
(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r '@-' -T 'commit_id ++ "\n"')
```

Use local read-only shell processing for the digest: hash sorted relative paths, file types, executable bits, and content (or the link target string for symlinks), without following symlinks outside the scope. Include the full scoped manifest so additions, deletions, and renames are detectable. Exclude workspace metadata and this run's scratch; do not write files to the evidence tree. Outside JJ, use the digest without revision IDs. Use the same procedure each time. Include the identity in every prompt; revalidate before each reconcile round and final fold-in. If it changed or cannot be verified, do not fold stale voices in: discard them and restart on a verified identity within the remaining budget, or return incomplete coverage.

Keep any local payloads, returned results, receipts, and bounded diagnostics in a private panel subdirectory of the Phase 1 `.tmp/` run directory. If writing a payload, create it under `umask 077` and verify mode `0600` before sending it. Keep separate identities for the target, OpenCode route and recipient, requested model, and runtime-attested served model. For the host, identify the serving family from the live session's runtime model evidence; a configured default, product name, or another harness's environment markers do not establish that family.

## 3. Resolve permission, model, and depth before launch

1. **Delegation permission:** this skill explicitly requests native peer dispatch for an affirmative panel request. Under a user-or-loaded-skill delegation rule, that request satisfies the skill exception; no second authorization is needed under that rule. A higher-priority prohibition, missing subagent tool, or actual denial still applies. An affirmative panel request authorizes ordinary read-only consultation with the disclosed recipients unless active instructions require separate approval. Ask before adding an unexpected recipient or intermediary. Enforce applicable recipient allowlists, including `CROSS_MODEL_PEERS` when set, and any stricter project rules.
2. **Model-selection permission:** derive the intended peers, models and reasoning tiers from the request and applicable project/user configuration (`.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml` where used), then use the defaults below. Inspect available models and variants with `opencode.models` before sending project content. Pass a `model` override only when authorized. If policy requires an explicit user model request, a loaded skill, unnamed panel request or configured model does not supply it. Use the inherited model where it can satisfy the requested role; omit the optional argument. Report an unmet fixed model, tier or required different-model check as incomplete. A fresh same-model subagent provides a separate reading, never cross-model corroboration.
3. **Runtime nesting and capacity:** verify the active project and user configuration sources and current nesting as described in `references/grounding.md`. Config sources establish the configured limit by precedence; the package default does not guarantee remaining depth. Use the native launch diagnostic to distinguish a nesting limit, transient capacity, delegation denial, rejected model argument, and missing tool. Never evade a limit or denial through shell or another harness.

Preferred editorial models for unpinned targets, subject to the live OpenCode catalog and the permissions above:

| Target | Preferred model and reasoning tier |
| --- | --- |
| `codex` | `gpt-6.1-sol`, high |
| `claude` | `claude-opus-5-5`, high |
| `grok` | `grok-4.7`, xhigh |
| `antigravity` / Gemini | `gemini-4-argon`, high; `gemini-3.8-flash` if the default is unavailable and the required tier/route is supported natively |
| `composer` | `composer-2.5`, fast |
| `opencode` | Configured model, or inherited when no authorized pin applies |
| `cursor` / `pi` | Their own configured default or explicit pin only; a required Cursor or Pi route is unavailable through native OpenCode dispatch |

Preserve the distinction between a model-family request and a fixed harness request. For example, “Claude” can select an Anthropic model exposed by OpenCode, while “through Claude Code,” “Grok via Cursor,” and “Gemini through Antigravity” require those exact intermediaries and cannot be fulfilled through the native subagent route. `Cursor` default/Auto does not mean Composer. Do not add an external CLI or intermediary for either discovery or recovery. For an observed unavailable unpinned default, use at most one authorized compatible substitute in the same target, family and tier with the same recipients; record the reason. Do not swap a user-pinned model or silently lower a required tier.

Announce the selected peers and recipient route in plain language before launch. Say that the task is read-only and disclose a scope restriction if it materially affects the user's choice. Avoid internal probes, job mechanics, and scratch paths. A listed model is a candidate until dispatch returns actual evidence of availability.

## 4. Dispatch, collect, and recover

Give each peer a fresh generic native subagent with `references/agents/pov-peer.md` and `references/pov-schema.json` as its brief and output contract. Bind it to the fixed OpenCode route and model choice. Send one complete canonical prompt: framed question, subject shape, normalized scope and identity, mode, subject paths, and any necessary conversation-only evidence. Do not add a host-curated project summary. A route that cannot take the complete prompt is unavailable; never truncate the prompt per model. Preserve the configured `CROSS_MODEL_MAX_PAYLOAD_CHARS` limit when set (default `200000` bytes), along with actual model context limits.

For the first `independent` round, withhold the host's frozen position and every other voice's conclusions. Distinguish source-located facts and the user's decision-relevant goal from advocacy, risk rankings, labels and host interpretations. Label inlined conversation material and present options symmetrically; rejecting all choices or challenging the framing is valid. Attach the whole subject, including an already-formed opinion when it is the subject; withhold only the host's new judgment about it. For `skeptic`, include the position being challenged. Reconciliation intentionally includes earlier judgments under Section 5.

Start the eligible peers together before waiting. Record native task IDs and results from that launch, and retain only bounded diagnostics. Observe native completion and cancellation facilities. Default to a 600-second peer budget (honor a configured `CROSS_MODEL_HARD_SECS` value), with up to 10 seconds to settle after the round's last start, subject to actual tool limits. Keep all recovery inside that deadline. If the native tool supports cancellation, cancel only outstanding tasks owned by this panel on timeout or interruption; if it cannot cancel, stop waiting at the available boundary and report any still-running state rather than claiming cleanup. Never start a duplicate for a task already launched and still running.

For each returned response:

- Validate one schema-shaped JSON object with the requested mode, nonempty position and reasoning, and the appropriate movement (`initial`, or `moved`/`held` with what changed or why not). Accept a settled Blocked position marked `final: true`. A placeholder lacking `final: true` is unusable; give it one final-answer retry on the same fixed route within the remaining budget, then drop the voice. Completion alone is not a valid result.
- Bind the response to its owned native task. Record `cross_model_target`, `cross_model_route` and `cross_model_harness` (native OpenCode), `model_requested` (or inherited), `model_actual`, `serving_family` and `independence_verified` in the panel record. Use runtime or provider receipts for the served model, never the peer's text, the model requested, or an installed CLI. Use `unverified` when no receipt identifies it. Set `independence_verified: true` only when runtime evidence verifies different peer and host serving families. Separate-context reasoning can be useful without that attestation. A required different-model check without it remains incomplete.
- Use bounded diagnostics to distinguish launch failure from a started task that timed out, lacked a valid result, or hit a provider error. Report account authentication or quota failures only when provider-capable dispatch and the actual cause are evidenced. Never infer account state from a generic sandbox or connection error.

For a recoverable pre-launch error, confirm that no task started before correcting the argument once or retrying the same native route with the same scope and independence rules. For a rejected optional model argument, omit it only if inheritance satisfies the role and disclose any unmet model intent. If a default model is explicitly refused, one admissible same-family substitution under Section 3 may use the remaining time; preserve the refusal in the record. Stop on repeated or nonrecoverable errors, deadline, permission denial, or exhausted nesting depth. A parent coordinator can perform native dispatch only when already authorized to do so, under its own permission and depth checks, with the same prompt isolation and recipients. If no permitted independent route exists, do the ordinary solo POV; inline reasoning does not replace a panel voice.

## 5. Verify dissent and reconcile

Only `independent` voices enter convergence. Material dissent means a different adoption grade, a different preferred approach, a bottom line that changes a document reader's action (`proceed`, `revise-first`, or `reject`), or disagreement on whether a risk is fatal. Wording, emphasis, and additional supporting detail with the same decision are concurrence.

The default cap is the independent initial round plus at most two reconcile exchanges. Use any explicit user-supplied finite pass limit instead; one pass means no reconcile exchange. When independent voices materially dissent, attempt at least one reconcile exchange within the permitted limit and available coverage. If it cannot run, disclose the unresolved dissent and incomplete reconciliation.

For each exchange:

1. Revalidate the project identity. Restart or return incomplete if it changed.
2. Reconsider the current positions and identify only disputed project claims that could change the outcome. Verify them in the allowed scope and mark each `verified`, `contradicted`, or `unverifiable`, with a source location when available.
3. Give every surviving peer the identical complete evidence delta, original subject and each current position with up to five succinct source-attributed evidence bullets per voice.
4. Revalidate the fixed recipients, model choice and permissions and dispatch fresh stateless native subagents. Do not silently switch providers or model between rounds. Drop failed voices from later rounds; never use stale positions as if they participated.

Stop when `confident` (the host weighed each survivor and has a reasoned POV), `no-movement` (every survivor held and the host is still unsure), or `limit-reached` (the finite limit passed after dissent without confidence). Convergence is reasoned confidence. At a stalemate, recommend another specific, bounded number of exchanges only when you can name the decision-relevant question, new evidence or framing, and why it might change a position. Further rounds need authorization unless already covered by the user's limit.

## 6. Decide, disclose and clean up

Lead with the POV in its subject shape, then give a compact panel note if requested:

- **Confident:** say where voices aligned. When deciding over dissent, say why. Distinguish recommendations added after the panel from those peers considered. Separate reasoning does not eliminate correlated-model blind spots.
- **Stalemate:** give the host's current view, each surviving position and movement, dropped voices' last states, and whether the divide is missing evidence or judgment. Recommend when the grounds support it; otherwise give the material tradeoff. At a cap, state whether more exchanges are worth it and why.
- **Partial:** name survivors and missing named peers, fixed routes, model requirements, or reconciliation steps, with the observed reason. If only inherited-model or unverified-model peers ran, state that separately from any required different-model coverage. Report that coverage as incomplete.
- **No survivor:** deliver the solo POV with “cross-model check unavailable or incomplete,” saying which peers were attempted or why none ran. A requested panel that could not start still needs this line.
- **Skeptic:** fold one valid critique into the POV and disclose whether it changed the position. Do not count the critique as an independent vote.

Name peers by target and requested model when known. Add a caveat when the served model disagrees, no model was pinned, or independence affects credibility. Never attribute a result to a model that did not run. After delivery, follow `references/followup.md` for any downstream action: it requires explicit authority, a resolved decision, inherited scope, and non-destructive action. A calling workflow owns continuation.

After validating and folding results, remove consumed panel payloads, logs, results, and round directories under the verified run-owned private panel subdirectory, on success, failure, timeout and interruption. End any owned running tasks through native controls before deleting scratch they still need. Preserve requested deliverables outside the transient panel subdirectory. Do not delete other runs' files, project files, or harness-managed session data; report any interrupted cleanup that could not be completed safely.
