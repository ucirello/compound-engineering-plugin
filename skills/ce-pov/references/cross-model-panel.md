# Cross-Model POV Panel

## 1. Select participation and attest the host

A summons is an affirmative request from the user or a calling workflow to consult or reconcile other models. A panel, `oracle`, a named peer, or a cross-check qualifies; merely mentioning or declining one does not. An affirmative request still present in any readable invocation context counts.

- **Named peers:** exact and uncapped, including within an `oracle` request. Attempt each exact target subject to §3; report each unmet target. Never replace an explicitly named model, Cursor default/Auto with Composer, or a fixed intermediary with another route.
- **Bare `oracle`:** select up to two reachable targets whose intended families differ from the host's, using conversation preference, local configuration, active project conventions, then `codex -> claude -> grok -> antigravity`. Verify actual independence from receipts after dispatch.
- **Explicit unnamed cross-check:** skip the correction-cost check and use available eligible peers. Cursor default and Composer are never auto-selected unless configured as preferences.
- **No explicit panel:** offer one only after forming the POV and only when meaningful downstream work will build on it before an error would surface, or it feeds a shared, public, security, or data commitment. Adoption Tier 1, warm invocations, and ordinary returns to calling workflows do not offer. Do not dispatch without acceptance.

Resolve the OpenCode host's serving family from runtime-reported session model metadata. The harness name, a configured default, a requested model, and a model's self-report do not attest its serving family. Use `unknown` when runtime evidence is absent. A peer has verified cross-model independence only if runtime evidence establishes that its served family differs from the host's; separate contexts on the same model are separate reviewers, never independent model corroboration. For auto-selection, do not guess that a family differs from an unknown host. An exact named peer can still run with independence unverified.

A prior host or user opinion may itself be the subject. Send that position and its reasoning as the subject artifact, and ask peers for their own verdict on the underlying question. Withhold the host's fresh judgment of that opinion. These voices enter convergence; a requested critique of the host's position uses `skeptic` mode instead.

## 2. Freeze scope and workspace identity

Normalize one repository-relative read root and optional ordered include/exclude patterns. Use the same scope for every peer, never broader than what the user or host allowed. Pass the absolute project workspace root and the normalized relative scope separately. Point peers at subject files they may read in the shared working tree; inline only otherwise unavailable material. No project material is needed for model discovery.

Set available read-only/tool restrictions in the native subagent launch. Require peers to use read-only tools, honor scope and avoid opening symlink targets outside it, and never edit or run mutating commands. A working directory, prompt, or read-only instruction is not filesystem enforcement. Treat scope as cooperative unless the native tool actually enforces it. If the required boundary cannot be met, skip the route. External research uses public subject-level terms only; never send repository-derived terms, fragments, paths, identifiers, or secrets in public queries.

Capture one workspace-scope identity before dispatch: the complete set of committed parent IDs (from the absolute JJ workspace root, use `jj --ignore-working-copy log --no-graph -r '@-' -T 'commit_id ++ "\n"'` and sort the IDs), plus a deterministic local digest of in-scope working-tree paths and current contents. Outside JJ, use the scoped content digest alone. Compute the digest from sorted relative paths with unambiguous framing, including untracked content, file modes, and symlink entries without following links. Exclude metadata and this run's scratch files so dispatch artifacts cannot invalidate the capture. Do not equate a clean revision ID or a tracked diff with the current scope. Revalidate before each later dispatch and final fold-in. On any change or inability to verify, do not fold stale voices into a result: restart all voices within the authorized budget on a newly captured identity or report an incomplete panel.

Use the absolute private scratch directory from `references/grounding.md` for payloads, logs, receipts, and results, including errors and recovery. If writing a payload, create it under `umask 077` and verify mode `600` before dispatch. Keep spare copies to a minimum.

## 3. Resolve permission, model, depth, and one fixed route

1. **Delegation permission.** This skill explicitly requests native peer subagents when a panel is authorized. That meets a host rule allowing user- or skill-requested delegation; no second delegation approval is needed. Respect an unconditional prohibition, missing tool, or actual denial. A panel request authorizes the ordinary read-only consultation, subject to any separately required user, project, or organization approval for external recipients.
2. **Route and model intent.** Use the project's active RocketClaw configuration (`.rocketclaw/config.yaml` and applicable `config.local.yaml` overrides) and active user instructions to resolve the desired target, model and tier. Discover available OpenCode provider/model IDs with `opencode.models`; native OpenCode subagents are the only dispatch route. Keep provider and intermediary identities distinct from target names. Confirm every actual recipient against applicable policy and any `CROSS_MODEL_PEERS` allowlist, preserving its target restrictions. A provider model reachable natively can serve a model target, but cannot stand in for an explicitly required external intermediary (such as Grok through Cursor). If configured mapping is obsolete or rejected, a single closest compatible available alternative within the same target, family, reasoning tier, and already approved recipient path is allowed for a default mapping only. Record the rejected mapping and observed reason. Never choose a replacement for an exact model or fixed route; ask before adding an unexpected provider or intermediary.
3. **Model-selection permission.** Use the native optional `model` argument only when host policy permits it. If the host requires an explicit user model request, a skill, project configuration, or bare `oracle` does not grant an override. Omit the argument and inherit only when the inherited model can satisfy the task; never count it as fulfilling a different-model pass or an unmet fixed route. When cross-model coverage cannot be met, report it as incomplete. A generic reviewer whose model can suitably be inherited may contribute as a reviewer, with independence coverage disclosed separately.
4. **Nesting capacity.** Verify resolved `experimental.subagent_depth` in the active OpenCode runtime and account for the current session's nesting. Use authenticated `opencode api get /api/config` where available to inspect active configuration sources and their precedence; do not assume the plugin package's default is the effective value. A model being available and a launch being permitted do not establish nesting capacity. If capacity is uncertain, classify any launch failure from the native tool's actual error.

Absent a configured model, the following are preferred mappings to resolve against OpenCode's live catalog. These are model/tier intents, not CLI aliases or proof of availability:

| Target | Preferred model and tier |
| --- | --- |
| `codex` | `gpt-6.1-sol`, high |
| `claude` | `claude-opus-5-5`, high |
| `grok` | `grok-4.7`, xhigh; a fixed Cursor route requested high/fast and is unavailable without that intermediary |
| `composer` | `composer-2.5`, fast |
| `antigravity` | `gemini-4-argon`, high, with `gemini-3.8-flash` as the declared default fallback |
| `opencode` | OpenCode default/Auto unless pinned |
| `cursor`, `pi` | Their own configured default unless pinned where applicable; report unavailable if the named route cannot be honored |

Where active configuration still supplies `CROSS_MODEL_MODEL_OVERRIDE_TARGET` and `CROSS_MODEL_MODEL_OVERRIDE`, apply the pin only to the matching target and never reinterpret Cursor default as a pinned Composer model. Resolve all variants through capabilities native OpenCode actually exposes; disclose a missing required tier rather than claiming it was used.

Use fresh generic subagents, with no inherited host conversation or access to other voices' material. If the available native launch cannot isolate the briefing as required, disclose unmet independence and drop that independent voice. Do not use a shell launch of another OpenCode session, another harness, or a parent coordinator to evade an explicit denial or depth limit.

Announce the selected peers in plain words and say they will inspect the project read-only. Don't promise inaccessible secrets, or recite model probes, scratch paths, job details, or scope mechanics. Announce a narrower cooperative scope only if it materially affects the user's decision.

## 4. Dispatch, wait, and collect

Compose one canonical brief with the framed question and subject shape, normalized scope and identity, mode, accessible subject paths, and necessary conversation-only material labeled by provenance. Append `references/agents/pov-peer.md` and `references/pov-schema.json`. Use the same complete content across peers; drop a route that cannot accept it instead of truncating it. Honor `CROSS_MODEL_MAX_PAYLOAD_CHARS` (default 200,000 characters for the subject payload) and any smaller route limit.

Initial `independent` briefs withhold the host's frozen POV, other voices' conclusions, advocacy, risk rankings, disputed interpretations, and evaluative option labels. Include cited facts and the user's decision-relevant needs, strength of preference, and evidence. State that rejecting all options or the framing is valid. Present host-authored options symmetrically; the complete subject artifact stays available, including a prior opinion when that opinion is itself the subject. In `skeptic` mode, include the host position being critiqued. Reconciliation briefs intentionally include formed positions under §5.

Start all eligible native peers in parallel before waiting. Track each native task/session ID, target, fixed route, requested model (or inherited/default), and start time. Collect responses as they finish and account for every started task. Use native task status, completion, and cancel/stop when exposed; never poll shell processes or launch duplicate peers while an existing task may still be running. Allow the configured `CROSS_MODEL_HARD_SECS` budget (default 600 seconds, with 10 seconds for final collection after the last start in a round); honor an explicitly larger budget, and retain the round deadline through any retry. Where native status exposes reliable progress, honor `CROSS_MODEL_IDLE_SECS` (default 180 seconds); silence in the parent is not proof of inactivity. At the deadline stop outstanding tasks where supported and report timeout and any unresolved cleanup. Do not tighten the deadline to shorten healthy runs.

Accept one schema-valid object, with nonempty position and reasoning, appropriate mode and movement (`initial`, or `moved`/`held` with an explanation in reconciliation), and `final: true`. A settled `Blocked` position qualifies. For a schema-shaped non-final placeholder, retry once on the same route within the remaining deadline with a final-answer instruction; otherwise report it and drop the voice. Read results only from the recorded task and verify any result paths are owned by this run before consuming them. Task completion alone is not a usable artifact.

Record the target, actual route/intermediary, requested model, `model_actual` and `independence_verified` separately. Attach serving model evidence from OpenCode's runtime-reported task/session metadata only when it attests the model that answered; a request, discovery list, or peer-authored field is not a serving receipt. Use `model_actual: unverified` and `independence_verified: false` when serving evidence is missing. If the receipt disagrees with a mandatory fixed model or route, mark that coverage incomplete and do not count the result for it.

Classify missing coverage from actual diagnostics: pre-dispatch tool absence, depth/capacity exhaustion, permission denial, or model-argument rejection; after launch, record observed quota, provider/model rejection, authentication failure, timeout, invalid output, or other actual failure. Treat authentication as an account issue only when a provider-capable dispatch or provider response establishes it; sandbox/network failures are not logout evidence. Retry a recoverable launch-argument or transient native-tool failure only after confirming no task started, within the deadline, retaining scope, target, model rules, and the round's context isolation. An optional model argument rejected by policy may be omitted only when a suitable inherited model can satisfy the task. Stop on repeated errors, denials, depth exhaustion, or deadline; never switch harnesses. A shared infrastructure failure may affect all targets; a route failure drops only that voice. Inline grounding is available under Phase 1, but an inline self-check or same-model reviewer cannot restore a missing different-model pass.

## 5. Detect dissent, verify claims, and reconcile

Only usable `independent` voices enter convergence. Material dissent is a different adoption grade, a different selected approach, or different document actions (`proceed`, `revise-first`, `reject`) or assessment of a fatal risk. Wording, emphasis or confidence with the same decision is concurrence.

The default is one initial round plus at most two reconciliation exchanges. An explicit user round limit replaces that cap; one pass means no reconciliation. When initial voices materially dissent, run at least one reconciliation exchange before stopping unless limited to one pass or no dissenting voice can run. Disclose an exchange that could not run.

For each exchange:

1. Revalidate the scope identity and reconsider all current positions.
2. Verify only disputed facts that could change the decision, with citations, and mark each `verified`, `contradicted`, or `unverifiable`.
3. Send every surviving voice the same complete evidence delta, original subject, and every surviving position and reasoning, capped at five succinct source-attributed evidence bullets per voice.
4. Recheck each existing fixed route and dispatch a fresh native task with this explicit briefing. The same recipient needs no new approval; unexpected recipients do. Drop a failed voice rather than treating its old position as current participation.

Stop when ce-pov reaches a reasoned position after weighing each survivor (`confident`), all survivors hold and confidence is still lacking (`no-movement`), or the authorized finite limit expires after dissent without confidence (`limit-reached`). Convergence is reasoned judgment, not a vote. At the cap, recommend a bounded extension only when a specific unresolved question and new evidence or framing could still change a position; otherwise recommend stopping. Further exchanges need user approval unless already covered by the supplied limit.

## 6. Decide and disclose

Lead with the active subject's judgment, followed by a compact panel note if summoned:

- **Confident:** say whether voices aligned. If deciding over dissent, explain why. Claim agreement only on what peers judged and label recommendations added afterward as the host's.
- **Stalemate:** give the host's current position, each survivor's position and movement, each dropped voice's last state, and whether the split is about evidence or judgment. Recommend when justified; otherwise state the viable options and tradeoffs. At a cap, give a specific, bounded evidence path for further rounds or the reason to stop.
- **Partial:** name survivors, unavailable or dropped targets, and the observed reasons. Explicitly identify unmet fixed-route or cross-model independence coverage, even if useful reviewers contributed.
- **No survivor:** deliver the solo result with “cross-model check unavailable or incomplete,” saying which peers were attempted or why none ran. A summons always receives a status line.

Name peers by target and requested model, and explain serving caveats when a receipt differs, the route had no explicit model, or independence matters. Do not attribute a position to a model that did not run. If nobody requested a panel, omit the panel note.

For a requested challenge, fold a valid `skeptic` critique into the POV once, outside convergence, and disclose whether it changed the result. An unavailable peer never blocks delivery of the grounded solo POV.

## 7. Cleanup and return

After collection, stop or cancel any outstanding native task where supported. Remove only this run's consumed scratch payloads, raw logs, and peer results on success, failure, timeout, or interruption; never remove outside the verified run directory. Keep only the needed outcome/receipt details for disclosure. Native session transcripts may be retained by OpenCode; do not claim deleting local scratch removes them or manipulate host session storage.

The panel does not mutate the project. Apply `references/followup.md` before any handoff: the original prompt authorized the named action, the POV is non-stalemated, and the action is in scope, non-destructive, and otherwise authorized. A calling workflow owns continuation.
