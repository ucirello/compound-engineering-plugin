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

Keep the requested target, requested model/tier, actual route, and served
model separate. Use authenticated OpenCode session metadata for the host and
for each peer response when available; a prompt, model inventory, or requested
model is not a serving receipt. Set `independence_verified: true` only when
both serving families are established and demonstrably different. An inherited,
same-family, or unverified model may offer a separate opinion if allowed by the
request, but cannot satisfy required cross-model coverage.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and run every named target.
  Explicit names override
  `oracle` discovery and its cap. Never rewrite named `Cursor` to Composer or
  replace an explicitly named model with another model.
- **Bare `oracle`:** select up to two reachable, attestably different-model
  targets using conversation preference, local configuration, active project
  conventions, then the default order `codex -> claude -> grok -> antigravity`;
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

Normalize the scope once as an absolute workspace root and a root-relative
read scope with any ordered include/exclude patterns. Give every peer that same
scope. Peers read existing subject files directly; inline only material that
exists solely in the conversation or is otherwise unavailable there. Use native
read-only permissions when exposed and forbid project writes and out-of-scope
reads in every brief. Prompt rules and working directories are cooperative,
not containment; if the requested boundary requires enforcement and the native
route cannot enforce it, do not dispatch.

Before dispatch, capture a scope identity: the exact JJ working-copy parent
revision(s) plus a digest of the scoped checkout, including dirty and untracked
content. Resolve the parent IDs with
`(cd "$workspace_root" && jj log --no-graph -r 'parents(@)' -T 'commit_id ++ "\n"')`
and build a deterministic manifest of scoped paths, bytes,
executable bits and symlink targets through local file inspection without
following escaping symlinks. Exclude only scratch and repository metadata that
cannot be peer evidence. In a non-JJ project, use the scoped filesystem digest
alone. Recheck the same identity before each reconcile dispatch and final
fold-in. On change, restart all voices against the new identity within the
remaining budget or return incomplete; never fold stale voices into the result.
See [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

Use the private absolute Phase 1 `$SCRATCH_DIR` for any payloads, receipts and
results. Restrict each file to its owner (umask 077, mode 600), and do not use
those files as project evidence.

## 3. Resolve and announce one fixed native route

Use `opencode.models` to inventory available `provider/model` IDs and variants
before sending any subject. Resolve the target/model from the invocation, then
applicable project instructions and `.rocketclaw/config.local.yaml`,
`.rocketclaw/config.yaml`, or the project's `config.example.yml` when it
explicitly defines the project's defaults. Preserve configured model/tier
choices and `CROSS_MODEL_MODEL_OVERRIDE_TARGET` / `CROSS_MODEL_MODEL_OVERRIDE`
for the matching target; they express desired execution, not permission to
select a model. Enforce any `CROSS_MODEL_PEERS` allowlist; confirm actual provider
and intermediaries before egress. `antigravity` is the allowlist token for the
Gemini target. The legacy Grok-through-Cursor route requires both `grok` and
`cursor` (or `composer`) and is unavailable if that intermediary is required.

| Target | Preferred model and reasoning intent |
|---|---|
| `codex` | `gpt-6.1-sol`, high |
| `claude` | `claude-opus-5-5`, high |
| `grok` | `grok-4.7`, xhigh; the Cursor-mediated preference was `grok-4.7`, 256k/high/fast |
| `composer` | `composer-2.5`, fast |
| `antigravity` | `gemini-4-argon`, high; `gemini-3.8-flash`, high is the editorial fallback |
| `cursor`, `opencode`, `pi` | The named target's configured default/Auto, unless pinned |

A model-family target can resolve to its equivalent model on OpenCode. An exact
model, tier or intermediary required by the user or authoritative configuration
must be honored or reported unavailable. Cursor and Composer are distinct;
OpenCode's default is not evidence of Cursor or Pi Auto. Where only the editorial
default was refused or is obsolete, select at most one observed, closest
compatible same-target, same-family, same-tier substitute, disclosing the
rejection and recording both choices. Ask before any unexpected new recipient
or intermediary and respect any separate project approval gate.

Dispatch the peers through native OpenCode subagents, subject to three independent
checks:

1. **Delegation:** This protocol explicitly requests peer subagents. Under a
   user-or-applicable-skill rule that is sufficient, with no extra approval.
   A missing tool, unconditional prohibition or actual denial still applies.
2. **Model selection:** Pass `model` only when permitted. If the host requires
   an explicit user model request for an override, configuration, a tier, and
   bare `oracle` do not grant that permission. Use an inherited model only for
   a peer whose requirements it can satisfy; a required different model or fixed
   route is incomplete when it cannot be reached.
3. **Remaining depth:** Inspect the discovered config sources using
   `opencode api get '/api/config?location%5Bdirectory%5D=<encoded-absolute-workspace-root>'`
   and determine the effective `experimental.subagent_depth` by precedence.
   This is a top-level array of sources; inspect the applicable document
   entries' `info.experimental.subagent_depth`, not a runtime depth counter.
   The package's setting is not automatically inherited by the project, and
   configured depth does not establish remaining nesting capacity. Classify an
   actual rejection from its diagnostic: depth/capacity, permission, unsupported
   model argument, or unavailable tool. Never evade a denial or nesting limit
   with shell launches or another harness.

Announce the selected peers and read-only scope in plain language before
dispatch. Name blocked exact targets with the observed reason rather than
silently dropping them.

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
option" waits for reconcile). Label inlined conversation-only material as such.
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
it per provider. A route that cannot accept it is unavailable under the ordinary
partial-panel degradation rule.

Start one fresh native subagent per eligible peer in parallel before
waiting, supplying `references/agents/pov-peer.md`, the identical canonical
payload, and `references/pov-schema.json`. Shell may prepare or validate local
artifacts; it must not launch a peer, another harness, or a command that bypasses
native limits. Record each run ID, session/job ID, target, fixed route, requested
model, round, deadline, and terminal state. Start with fresh prompt context;
if native delegation automatically exposes earlier judgments, that pass cannot
satisfy a blind initial round. Check actual ownership against those
IDs before accepting results or cancelling jobs.

Use `CROSS_MODEL_MAX_PAYLOAD_CHARS` (default 200000) as the payload ceiling, and
also respect observed model context limits. Use the native wait/status interface
in bounded slices (up to 30 seconds where supported). Use the configured
`CROSS_MODEL_HARD_SECS` (default 600 seconds) as the shared round window, including
retries, with up to 10 seconds for cancellation/collection. Honor a larger
configured cap; do not shorten it for convenience. Preserve
`CROSS_MODEL_SESSION_START_SECS` (default 60) and `CROSS_MODEL_IDLE_SECS`
(default 180) as start/stall thresholds when native state provides evidence for
them; silence alone is not proof of a stall. If the native interface cannot keep
starts/waits bounded, report that limitation instead of starting unbounded work.
At the deadline or interruption, cancel outstanding owned jobs via native
controls where available, check terminal states once, and ignore late results.
Report if a native job could not be confirmed stopped. Do not poll indefinitely.

Validate each matching return against the schema, expected mode, and round's
movement values (`initial`, or `moved`/`held` with explanation). Accept a settled
`Blocked` position marked `final: true`; never accept a placeholder. Retry a
non-final result once with a final-answer instruction on the same fixed route
when at least `CROSS_MODEL_RETRY_MIN_SECS` (default 60) remain. Keep the same
scope and blind-first rules. A second non-final response, malformed artifact,
or insufficient time leaves that target unavailable; `done` alone is not a POV.

Record target, actual native route, requested model, served model, and
`independence_verified` separately. Bind serving evidence to the owned session
and response; peer-authored receipt fields cannot establish identity. Preserve a
bounded diagnostic for each failure, distinguishing never launched from started
and failed. Quota, provider rejection, or authentication must be supported by
observed diagnostics. Attribute an account failure only with evidence from a
provider-capable launch; otherwise describe the execution context's failure.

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
  position that survived the bounded retry). Use this disclosure whenever
  required independence or a required reconciliation exchange is unavailable.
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

If native dispatch errors unexpectedly, first verify whether a peer launched.
For a genuinely recoverable pre-launch argument error, correct it once within
the round deadline while keeping the requested target, model requirements,
scope, and blind-first brief fixed. A model-argument rejection can be corrected
by omitting the override only if a suitable inherited reviewer is allowed.
Use remaining native capacity for queued peers within the same deadline. Do not
retry permission denials or evade exhausted nesting. No inline or parent
assessment stands in for a required peer; the solo verdict is still available
and its cross-model coverage is incomplete. Where a survivor lacks verified
independence, disclose that gap even if its findings informed the verdict.

## 8. Cleanup

Remove every consumed job directory, round output directory, payload, raw log,
and result beneath this run's private scratch root on success, failure, timeout,
and interruption, after the owning jobs have stopped. Never delete outside the
current run root or remove user sessions. Use native lifecycle controls for any
run-owned session cleanup they support; disclose unresolved cleanup without
claiming native transcripts were erased.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
