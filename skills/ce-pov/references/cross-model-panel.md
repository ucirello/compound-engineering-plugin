# Cross-Model POV Panel

This protocol obtains independent peer POVs, reconciles material disagreement,
and returns one ce-pov decision. ce-pov remains the decision-maker: peers are
cross-checks, never substitutes or votes. The panel is read-only and
non-blocking; every branch ends in a panel POV, a solo POV with an availability
note, or the ordinary POV's explicit blocked-on-missing-context result.

## 1. Resolve the subject, host, and participants

Resolve conversational shorthand before spending: "the approach," "these
options," and "the three options presented" mean the single unambiguous
subject identified by the active conversation. Return missing context to the caller when several possible subjects would
materially change the POV and context cannot distinguish them.

Keep four identities separate for the host and every peer:

- **target** — the user-facing choice (`codex`, `claude`, `grok`, `cursor`,
  `composer`, `opencode`, `antigravity`, or `pi`);
- **harness/intermediary route** — the OpenCode dispatch and actual provider/intermediary;
- **requested model** — an explicit model or the route's declared default; and
- **served model** — the model the worker's receipt (OpenCode runtime
  reporting which model answered) names, otherwise `unverified`.

The requested model is a fact about the request and is always known; the served
model is a claim about the backend and is known only from a receipt. `unverified`
means no receipt exists, not that the model is unknown. In anything the user
reads, name a peer by its target and requested model. Add a serving caveat only
when a receipt disagrees with the request, or when the route requested no model
(Cursor default/Auto, OpenCode auto). A receipt-less route with a requested model
carries `model_actual: unverified` in the panel record and needs no caveat in
the chat note.

Attest the host from host-provided markers and serving evidence, never from
another installed CLI or home directory. Set `independence_verified: true` only
when the peer's served model family is attestably different from the host's.
Otherwise retain the useful cross-check but label independence unverified; do
not present it as different-model corroboration. If the host family is unknown,
automatic discovery excludes any candidate whose independence cannot be
verified rather than guessing.

Attest the host serving family from the model ID OpenCode reports for this
session. Use `unknown` when it cannot be attested; neither a requested model nor
an agent's self-report establishes what served a turn. Route labels such as
`codex`, `claude`, `grok`, `cursor`, `composer`, `antigravity`, `opencode`, and
`pi` retain their configured meanings. Cursor default/Auto and Composer are
distinct targets. An OpenCode model from the same family does not fulfill a route
that explicitly requires an unavailable intermediary or configured default.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and attempt every named target the actual host permits.
  Explicit names override
  `oracle` discovery and its cap. Never rewrite named `Cursor` to Composer or
  replace an explicitly named model with another model.
- **Bare `oracle`:** select up to two reachable, attestably different-model
  targets using conversation preference, local configuration, active project
  conventions, then the default order `codex -> claude -> antigravity -> grok`;
  announce the selection and run
  it. Invoking `oracle` authorizes this ordinary read-only consultation against
  the current project.
- **Explicit unnamed cross-check:** skip the correction-cost check and use the
  count rule below; announce the selected peers and run them.
- **No explicit cross-check:** after ce-pov independently forms its POV, offer
  only when meaningful downstream work will build on the take before an error
  would show up, or it feeds a shared, public, security, or data commitment.
  Adoption Tier 1 is ineligible; Tier 2/3 are eligible. A warm invocation (a
  mid-session second opinion) never offers.

For the count rule: zero reachable means solo plus one availability line. One
or more auto-selected peers means one concise progress line naming the selected
targets before dispatch.
Cursor default and Composer are never selected automatically; they run when
named or configured as a preference.

**Prior-opinion subjects.** When the subject is an already-formed position —
ce-pov's own prior POV or the user's stated view — that position is the subject
artifact and ships in the payload; peers answer the underlying question with
their own verdict, and those `independent` voices enter convergence (unlike
`skeptic` mode, where the critique does not). Any fresh host meta-judgment formed
after the panel request (the summons) is withheld per Section 4's round-1 sequencing. A user-supplied
position is handled identically to a host-authored one — shipped as the subject,
never capitulated to.

## 2. Normalize scope and freeze repository identity

Normalize the allowed read scope once as:

- one repository-relative workspace root; and
- optional ordered include and exclude path patterns.

Pass that identical representation to every native peer prompt. The
default is the repository root. A narrower user- or host-supplied scope is
binding and is never broadened. Peers launched on the same host inspect existing
subject files and supporting evidence directly from this shared working tree;
point them to those files instead of copying their contents into the payload.
Pass material inline only when it exists solely in the conversation or is
otherwise unavailable in the workspace.

Treat include and exclude patterns as cooperative unless the runtime enforces
filesystem controls. Dispatch a read-only reviewer with only the permitted tools
where supported, and explicitly forbid edits and reads outside the scope. Neither
a prompt nor a working directory establishes a confidentiality boundary. If the
scope requires access controls the runtime cannot enforce, mark that route unavailable.

Before initial dispatch, capture one **repository-scope identity**: the committed
revision (`jj log -r @- --no-graph -T 'commit_id ++ "\n"'` from the absolute
workspace root, including all parents) plus a digest of dirty and untracked content
inside the normalized scope. Use JJ and a deterministic filesystem inventory: hash
relative paths, entry types, executable mode, symlink targets, and file bytes, with
stable ordering and unambiguous boundaries. Exclude this run's scratch and repository metadata.
Outside a JJ workspace there is no revision, so the identity is a
digest of the scope's content, and the panel runs as usual. Include the identity
in every peer payload. Revalidate it before every reconcile
dispatch and before final fold-in. If it changed, never reconcile or fold stale
voices into the current project: disclose the change and either restart all
voices on the new identity or return an incomplete panel result.

The caller passes this panel the resolved absolute `$SCRATCH_DIR` created in
SKILL.md Phase 1. Keep payloads, raw output, logs, and result artifacts there;
do not reconstruct the scratch root in this reference. Create each payload under
`umask 077`, then `chmod 600 "$PAYLOAD_PATH"` before dispatch; do not rely on
the ambient umask or a mode flag alone.

## 3. Resolve and announce one fixed route

Resolve each fixed route against the user's request and the applicable
configuration (`config.yaml`, `config.local.yaml`, and `config.example.yml` for
configuration guidance); keep configured targets, models and reasoning tiers as
routing intent. The panel uses one model per route at its editorial tier (high;
native Grok xhigh). Use OpenCode's native model inventory (`opencode.models`, or
`opencode models`) to verify provider, exact model ID and variant availability;
an inventory listing is neither permission nor proof that a turn ran. Map a
named target to OpenCode only when it preserves the requested model, provider and
any fixed intermediary. Never invoke an external harness dispatcher. For an
implicit tier, use a compatible same-target, same-family equivalent only if the
configured route and user request allow it. Never replace an explicit model.

When configuration does not specify a model, preserve these preferences where
OpenCode can actually serve them on the required route:

| Target | Model preference and tier |
| --- | --- |
| Codex | `gpt-6.1-sol`, high |
| Claude | `claude-opus-5-6`, then `claude-opus-5-5` if unavailable, high |
| Grok | `grok-4.7`, xhigh on its native route; an explicitly requested or sanctioned Cursor route uses high/fast |
| Composer | `composer-2.5`, fast |
| Antigravity | `gemini-4-neon`, then `gemini-helium` if unavailable, high |
| Cursor / OpenCode / Pi | Respective configured default unless pinned; never treat an unattested default as independent |

An observed unavailable or incompatible preferred model may be replaced only
within the allowed implicit tier; record the evidence and announce the choice.
Inventory discovery receives no project payload. Authentication and actual
serving identity come from the permitted attempt and its diagnostics.

Gate each native dispatch on three separate facts:

1. **Delegation permission.** This skill explicitly requests native subagent
   dispatch on the selected panel branch. If the host permits delegation when
   either the user or a loaded skill requests it, proceed without a second
   approval. Respect unconditional higher-priority prohibitions and actual denials.
2. **Model-selection permission.** If the host permits the optional `model`
   argument only for an explicitly requested user model, a configured tier, route
   label or bare `oracle` does not suffice. Omit `model` when forbidden. An
   inherited reviewer can only satisfy a route if the inherited serving model
   meets it; same-model review is not cross-model coverage. Report an unavailable
   required model or variant as incomplete coverage.
3. **Nesting capacity.** Inspect the active OpenCode project configuration sources
   and precedence (`opencode debug paths config`; V2 `/api/config` for the target
   directory) for `experimental.subagent_depth` and account for the current nesting
   level. Package defaults do not apply to an installed plugin's consumer. When
   dispatch fails, classify depth/capacity, delegation refusal, model override
   rejection or missing tool from the actual failure, not from configuration alone.

Before egress, honor the applicable `CROSS_MODEL_PEERS` allowlist (including the
literal `antigravity` token for that fixed route), active project constraints and
user scope. Confirm each actual recipient, including intermediaries, is allowed.
Identify the actual route, requested model and content scope before dispatch.
Announce in ordinary language who will inspect the subject and that it is a
read-only review; describe a cooperative restriction if it changes the choice.
Ask before adding an unexpected recipient or intermediary. Without a permitted
native route, report the observed blocker and continue to the remaining peers.

## 4. Dispatch, wait, reap, and collect

Prepare one complete canonical payload containing the framed question, subject
shape, normalized read scope, repository-scope identity, mode, paths to subject
material already in the workspace, and required conversational material that is
not available there. Let peers inspect and ground against the shared working
tree. Do not duplicate readable files or add a host-curated architecture summary
merely to brief the peer.

For an initial `independent` round, exclude ce-pov's position and every other
voice's conclusion. The proposal, document, or approach set being judged is the
subject and remains fully available; independence means withholding prior
judgments about it, not withholding the artifact. The host's own argument —
candidate-risk enumerations, decisive premises stated as fact, advocacy framing,
and evaluative option labels — is reconcile-round material, not round-1 material;
the independent round carries only the framed question, the subject, the read
scope, and the evidence. Define round-1 evidence by provenance: source-located
facts and the user's decision-relevant need are round-1 material, while host
interpretations, risk rankings, and recommended consequences are not (for
example, "the file at PATH contains X" is round-1 evidence, while "X is the risky
option" waits for reconcile). A matched Compound Pack rule is round-1 evidence:
include its text and citation, because its file may be outside the peer's read
scope. Label inlined conversation-only material as such.
When the user's goal bears on the decision, include the goal, how strongly they
hold it, and any evidence they gave for it. State in the payload that rejecting every supplied option, or the
framing itself, is a valid position. When ce-pov authored the subject in-session,
present the options symmetrically in the payload's own words even though the full
subject document remains attached. When the subject is itself an already-formed
position (Section 1), the list of material to withhold above applies only to fresh
host framing generated in response to the panel request: the position's own
premises, labels, and advocacy ship intact as the subject artifact, and only host
meta-judgment formed about it after the panel request waits for reconcile — peers still return their own
independent verdict. For `skeptic` mode, include
ce-pov's position because critiquing it is the task. Reconciliation payloads
follow Section 5 and deliberately include already-formed positions.

Verify that the same complete payload fits every selected route; never truncate
it per provider. Dispatch one fresh native subagent per peer in parallel with
`references/agents/pov-peer.md`, the canonical payload, and
`references/pov-schema.json`. Start a 600-second per-peer deadline (or the active
`CROSS_MODEL_HARD_SECS` budget) at initial launch, including readiness and any
recovery. Honor a longer configured hard budget; don't shorten it to finish
sooner. Allow up to ten seconds of completion-delivery grace at the deadline,
not a new attempt. Use native completion notifications or the native wait interface; do
not poll a notification-only tool. Cancel overdue pending peers with the native
lifecycle capability if available and ignore late results. When cancellation is
unavailable do not claim the worker was reaped. Do not launch duplicates while
an earlier launch is unresolved. Never use shell to bypass tool policy or depth.

Accept only matching schema-shaped responses whose `final` is true, whose
position and reasoning are non-empty and which carry the proper movement
(`initial`, or `moved`/`held` on reconciliation). A settled `Blocked` verdict is
valid. Retry a non-final response once on the same route with a final-answer
requirement, within the original deadline. Drop a second non-final response or
an exhausted budget and state the reason. Confirm the native session identity
matches the launched job before accepting its result.

Record the target, actual OpenCode dispatch and provider, requested model,
served model from the runtime receipt (or `unverified`) and independence
separately. A receipt-less or mismatched result cannot prove cross-model
coverage. Report model rejection distinctly from ordinary route failure; only
an implicit tier may use a verified, permitted equivalent on the same fixed
route within the same deadline. Never substitute the default for a rejected pin.
If no usable response arrives, use bounded native diagnostics for the observed
cause; distinguish a pre-dispatch failure with no egress from a confirmed provider
rejection. Attribute authentication failure to the account only with evidence
that dispatch reached the provider. Treat a shared native tool failure as common
to all routes that require it.

## 5. Detect dissent, verify claims, and reconcile

Only `mode: independent` voices enter convergence. Material dissent means a
different adoption grade, a different selected approach, or document bottom
lines that imply different reader actions (`proceed`, `revise-first`, or
`reject`) or disagree on whether a risk is fatal. Wording, emphasis, confidence,
or supporting detail with the same decision is concurrence.

The default limit is the independent initial round plus at most two reconcile
exchanges. A user-supplied pass or round limit overrides it: "one pass" or "one
round" means no reconcile exchange, while a larger explicit limit replaces the
default cap. Never reinterpret a smaller user limit as a suggestion.

For each reconcile exchange:

1. Revalidate repository-scope identity. Restart or return incomplete on change.
2. Have ce-pov reconsider every current position and its evidence.
3. Identify only disputed project claims that could change the decision. Verify
   them against the allowed scope and classify each as `verified`,
   `contradicted`, or `unverifiable`, with source locations when available.
4. Build one common evidence delta. Send the identical complete delta to every
   surviving peer—never route-specific truncation—along with the full original
   subject and every surviving voice's current position and reasoning, capped at
   five succinct source-attributed evidence bullets per voice.
5. Re-resolve every fixed route under Section 3, then dispatch a fresh stateless
   round. The same recipients need no question; an unexpected new recipient or
   intermediary does. A failed peer is dropped for later rounds; do not reuse its
   older position as if it participated.

When the initial independent voices materially dissent, run at least one
reconcile exchange before any stop, unless the user limited the run to one
pass. Deciding over a dissenter who never saw the counter-evidence is not a
reasoned convergence.

After fold-in, stop on the first matching enum:

- **`confident`** — ce-pov has a reasoned POV after weighing every survivor;
- **`no-movement`** — every surviving peer returned `held` and ce-pov is still
  not confident; or
- **`limit-reached`** — the effective user-authorized finite limit completed
  after initial dissent and ce-pov is still not confident.

Convergence is ce-pov's reasoned confidence, not a vote. A three-way split still
ends in a confident decision or the stalemate disclosure. Route `confident` to
the **Confident** disclosure below. Route `no-movement` and `limit-reached` to
the **Stalemate** disclosure; those stops mean bounded reconciliation ended
without confident convergence, never that ce-pov should infer a settled result.

The cap stops automatic dispatch; it is a checkpoint, not proof that another
round would be useless. At the checkpoint, decide whether a bounded extension is
likely to change the result. Recommend a specific number of additional exchanges
only when ce-pov can name the unresolved decision-relevant question, the new
evidence or framing the extension would introduce, and why it could move a
position. Otherwise recommend stopping. Further rounds require user approval
unless the user supplied the larger limit in advance; each approval establishes
a new finite cap, never an open-ended loop.

## 6. Decide and disclose

Lead with ce-pov's POV in the active subject shape, followed by a compact panel
note:

- **Confident:** state whether voices aligned. Concurrence raises confidence but
  does not eliminate correlated-model blind spots. If ce-pov decided over
  dissent, name the disagreement and why its result prevailed. Claim peer
  agreement only for what the peers judged; name any recommendation you added
  after the panel as your own.
- **Stalemate:** state ce-pov's current position, each surviving peer's position
  and movement, every dropped voice's last state, and whether the disagreement
  is an evidence gap or judgment difference. Recommend when there is a real
  basis; otherwise say "Either is viable" with the material tradeoffs. At a cap,
  add **Further rounds:** recommend a specific bounded extension with its new
  evidence path, or recommend stopping because no additional exchange is likely
  to change the result.
- **Partial:** name surviving and dropped targets and the observed failure state
  (for example quota, authentication, timeout, or a non-final placeholder
  position that survived the bounded retry). If a required fixed route or
  different-model pass did not run or cannot be verified, explicitly mark that
  coverage incomplete even when useful peer feedback survives.
- **No survivor:** deliver the solo POV with "cross-model check unavailable or
  incomplete." When a summons was present but the panel branch never entered
  (no reachable peers, or the branch was never entered), still state that panel status —
  which peers were attempted, or that none ran and the observed reason — rather
  than shipping a bare solo verdict.

Retain target, route, requested model, served model, and independence receipts in
the panel record, but keep the default chat note decision-relevant: name the
peer by target and requested model, its position and movement, any observed
failure, and a serving or independence caveat only where a receipt disagreed, no
model was requested, or independence affects credibility. Do not dump route or model diagnostics unless they
materially change the conclusion or the user asks. Never attribute a position to
a model that did not run.

The panel itself never mutates. After delivery, apply SKILL.md Phase 4's
four-part conjunction: the original prompt explicitly authorized the named
downstream action, the result is non-stalemated, the action stays in inherited
scope, and it is non-destructive and otherwise authorized. All four must pass
for handoff; otherwise return the judgment without starting downstream work. A calling workflow retains ownership of continuation.

## 7. Skeptic mode and degradation

When asked to challenge ce-pov rather than form an independent POV, set
`mode: skeptic`. Fold a valid attributed critique into ce-pov once, but do not
put that voice into convergence. Disclose whether it changed the POV. A failed
skeptic degrades like any unavailable peer.

A peer never blocks a POV. Mid-round failure drops only that voice; an
oversized canonical payload drops routes that cannot accept the identical
payload; no surviving peer yields the solo POV plus the availability note.

Distinguish route-level failure from native dispatch infrastructure failure.
If dispatch did not start and a new, recoverable transient or malformed argument
is evidenced, correct it and reattempt the same fixed native route within the
original deadline. Stop when a failure repeats, capacity is exhausted, or the
deadline passes. Never retry actual denials, evade nesting limits, widen scope,
change recipients or expose a withheld position. A parent coordinator may run
the same contract only if it already owns the panel and has the actual permission
and remaining depth; otherwise deliver the solo/partial POV and mark requested
coverage incomplete. An inline check cannot replace an independent peer.

## 8. Cleanup

Remove every consumed job directory, round output directory, payload, raw log,
and result beneath this run's private scratch root on success, failure, timeout,
interruption, and reap. Never delete outside the current run root. Peer reasoning
and project context must not outlive their use.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
