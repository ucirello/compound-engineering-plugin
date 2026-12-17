# Cross-Model POV Panel

The panel is read-only and non-blocking. ce-pov owns the judgment; peers provide independent checks or a requested skeptical critique. A settled panel is a reasoned judgment, never a vote.

## 1. Resolve the subject and participants

Resolve conversational shorthand to one unambiguous subject. When competing interpretations would change the result and available evidence cannot distinguish them, return the missing context.

- **Named peers:** preserve every exact target and model pin; named peers override discovery and its cap.
- **Bare `oracle`:** select up to two reachable, different-family candidates using conversation preference, local configuration, active project conventions, then the default order `codex → claude → grok → antigravity` (Gemini). Verify independence after service.
- **Explicit unnamed cross-check:** select reachable different-family peers using the same preferences and the user's requested count. Report when none can run.
- **No summons:** offer only when significant downstream work would rely on the result before an error surfaced, or it feeds a shared, public, security, or data commitment. Never offer on a warm invocation or for Tier 1 adoption. Do not dispatch unless the offer is accepted.

An affirmative peer request anywhere in the invocation context counts; a refusal or historical mention does not. Cursor default/Auto and Composer are distinct and never auto-selected unless configured as a preference. A harness-specific target only runs when the native route actually satisfies its identity and recipient requirements; a similarly named model is not a substitute. If the subject is an existing opinion, send that opinion intact as the subject; peers adjudicate the underlying decision. Withhold ce-pov's *new* assessment of it from the initial independent round.

## 2. Freeze scope and identity

Resolve the absolute workspace root and the allowed workspace-relative read root, with any ordered include/exclude patterns. Give every peer the same scope. Instruct peers to inspect readable subject files in place, never edit or search outside the scope, and inline only conversation material they cannot otherwise read. Treat these prompt restrictions as cooperative unless actual host controls enforce them; never represent working directory or prompt scope as a confidentiality boundary. Honor existing tool restrictions and do not dispatch if the required isolation cannot be enforced.

Capture a repository-scope identity before dispatch. For JJ, get the exact committed parent ID(s) of `@` from the absolute workspace root (for example, `(cd "$workspace_root" && jj log --no-graph -r '@-' -T 'commit_id ++ "\n"')`). Pair the sorted parent IDs with a deterministic digest of scoped working-tree changes, including untracked content. Use scoped local filesystem inspection as needed for files JJ does not track: preserve paths, file types, executable bits, symlink targets without following them outside scope, and content changes, including additions and deletions. For a non-repository project directory use the scoped filesystem identity alone. Revalidate before each reconcile dispatch and final fold-in. On change, restart all voices against the new identity or return incomplete; never fold stale responses into the new scope. If scope or identity cannot be verified, report the panel incomplete.

Use the private workspace-local scratch directory from `references/grounding.md` for any payload, response or diagnostic files. Exclude only this run's scratch and repository metadata from the identity digest in addition to the declared scope exclusions, so creating a payload cannot invalidate the round. Create payloads under `umask 077` and verify mode 600 before use. Prefer direct native prompts/results when files add no value.

## 3. Resolve and announce one fixed native route per peer

Resolve each target from explicit user requirements, then applicable project instructions and configured routes/tiers (`.rocketclaw/config.yaml` and applicable local overrides), then native availability. Preserve explicit model pins, recipient restrictions (including `CROSS_MODEL_PEERS` where set), and the requested family and reasoning tier. Discover available exact OpenCode `provider/model` IDs through the native model catalog (`opencode.models` or `opencode models`) before sending project context. Prefer the compatible native model for the selected target; do not assume a legacy CLI default, route token, or product name resolves to an installed native model. A configured required route that cannot be matched remains an unmet lane. A rejected discretionary default permits one closest advertised substitute in the same target, family, and reasoning tier on the same permitted route. Never substitute a user-named model or required configured pin.

Attest the host's served model and family from runtime evidence where available; if unknown, don't auto-discover a purported different-family peer by guessing. For each lane resolve the user-facing target, native agent and provider, requested model (or inherited/no explicit request), and actual recipients before egress. Ask before adding an unexpected provider or intermediary, or when an active instruction separately requires consent. Otherwise a named peer, explicit cross-check, or `oracle` authorizes normal read-only consultation. Announce the selected peers and the read-only task in a concise progress update before dispatch.

## 4. Dispatch and collect

**Dispatch one fresh OpenCode native subagent per selected peer** with `references/agents/pov-peer.md`, `references/pov-schema.json`, and the same complete canonical brief: framed question, subject shape, mode, scope identity, read scope, subject paths, decision-relevant user goals and conversation-only facts labeled as such. Never truncate the brief per provider; mark a lane unavailable if the identical complete brief does not fit. Start permitted independent lanes together where supported and collect results through their own native session/tool handles.

In the initial independent brief, withhold all other voices' conclusions and fresh host interpretations, risk rankings, advocacy, and evaluative labels. Include source-located facts, the user's stated needs and supporting evidence, and the whole subject. Describe options symmetrically and allow rejection of all options or the framing itself. In skeptic mode include ce-pov's position for critique; in reconciliation include the common evidence delta and already-formed positions.

- **Delegation permission:** when the host permits a user **or** loaded skill to request subagents, the explicit dispatch instruction here is sufficient. Honor unconditional prohibitions, actual denials, and missing tools. Never retry a denial or route around it through shell or another harness.
- **Model permission:** if the host requires an explicit user model request to set the optional `model` argument, omit it unless that requirement is met. Inherited-model peers may run only when the lane permits that route/model; otherwise disclose the unmet configured/fixed/different-family lane. A separately prompted same-model assessment may inform ce-pov, but does not complete a required cross-model check.
- **Nesting and capacity:** inspect the workspace's OpenCode configuration sources (`opencode api get '/api/config?location%5Bdirectory%5D=<URL-encoded absolute workspace root>'`) in precedence order for `experimental.subagent_depth` and account for current nesting. Config alone does not prove launch availability. Classify the actual launch error: nesting/capacity, permission, model selection, and missing tools are distinct. An allowed parent coordinator can run an unavailable nested lane only if it can preserve the exact route, scope, withheld context, and independence under its own permissions. Inline reasoning serves the solo POV only.
- **Recovery and bounds:** confirm whether a session launched before retrying. Correct a recoverable pre-launch argument or transient infrastructure failure only on the same allowed lane with the same brief and only while failures are new and time remains; stop on repetition, denial or expiry. Keep the 600-second default hard budget per lane per round and honor a valid larger `CROSS_MODEL_HARD_SECS` or an explicit user budget supported by the host. Apply a 180-second idle limit (or a valid `CROSS_MODEL_IDLE_SECS`) only when native activity evidence makes actual idleness observable. Do not cut healthy peers short or reset the clock for retries. Wait via native completion notifications/handles and collect each settled response as it arrives. At deadline request cancellation of only this run's outstanding sessions if the host supports it; ignore late replies and report timeouts even when cancellation is unavailable.

Accept one schema-valid settled JSON answer with non-blank reasoning, matching mode, and `movement: initial` in round one or `moved`/`held` with an explanation during reconciliation. A reasoned Blocked answer marked `final: true` counts. Retry a `final: false` placeholder at most once on the same lane with a final-answer requirement inside the original budget; otherwise drop it. A completed session without a usable result is a dropped voice. Report the actual failure, e.g. timeout, quota, or a non-final position; attribute account authentication failure only when supported by provider-capable runtime evidence.

Attach a host-side receipt per lane and round, separate from the peer's JSON: target, native route and session ID, requested model, served model from runtime metadata or `unverified`, and `independence_verified`. Never use peer self-report or the request as evidence of actual service. Set `independence_verified: true` only when the served family is attestably different from ce-pov's; label same-family or unverified checks accordingly. Keep failed lanes and reasons in the coverage record.

## 5. Verify dissent and reconcile

Only usable `mode: independent` voices enter convergence. Material dissent changes the adoption grade, preferred approach, or the document's implied action (`proceed`, `revise-first`, `reject`), or whether a risk is fatal. Wording and emphasis alone are concurrence. A `mode: skeptic` voice contributes an attributed critique once; disclose whether it changed ce-pov's position.

Default to the initial round plus at most two reconcile exchanges. A user-supplied limit overrides the default; one pass means no reconcile. When initial independent voices materially dissent, attempt at least one reconcile exchange before deciding unless the user limited the run to one pass. If that exchange cannot run, disclose the missing reconciliation coverage.

In each exchange:

1. Revalidate scope identity and reconsider every current position.
2. Verify only disputed claims that could change the decision. Classify each as verified, contradicted, or unverifiable, with sources where available.
3. Send every surviving peer the identical, complete evidence delta, original subject, and all surviving positions with reasoning and up to five concise source-attributed evidence bullets per voice.
4. Revalidate fixed routes and dispatch fresh sessions. Same recipients need no additional approval; changed recipients follow Section 3. Drop failed peers from later rounds and never reuse stale votes as current.

After fold-in, stop at the first matching state: `confident` (ce-pov can justify its decision after weighing every survivor), `no-movement` (all surviving peers held and ce-pov remains unconvinced), or `limit-reached` (the authorized limit ran out without confidence). The last two are stalemate. Recommend further rounds only if a specific unresolved question and new evidence path could move a position; name a finite extension and obtain approval before starting it.

## 6. Deliver and clean up

Lead with ce-pov's judgment in the subject's shape. After a summons, report which named peers ran, their positions and movement, and which did not run or dropped with the observed reasons. Call out unmet model or independence coverage and report when no peers ran. Never credit a model without service evidence or claim agreement on a recommendation the panel did not judge.

- **Confident:** say whether voices aligned; explain who dissented and why the result prevailed. Concurrence does not eliminate correlated blind spots.
- **Stalemate:** give ce-pov's current position, surviving positions and movement, dropped voices' last states, and whether the gap is evidence or judgment. If neither option wins, say so with the material tradeoffs. State whether a bounded extension is worthwhile.
- **Partial/no survivor:** disclose incomplete lanes or reconciliation. With no survivor deliver the solo POV with “cross-model check unavailable or incomplete” and the observed reason. With no summons omit the panel note.

Keep routing receipts out of default chat unless material to attribution or coverage. Remove consumed payloads, output and logs within this run's private scratch, including after failure or timeout. Leave any requested deliverable until delivered; do not delete native session history or files outside run ownership. The panel never mutates the project. For a requested downstream action apply Phase 4 and `references/followup.md`: explicit authorization, a non-stalemated result, inherited scope, and otherwise authorized non-destructive action are all required.
