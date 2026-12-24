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

Keep the user-facing target, native OpenCode route (including provider and any
intermediary), requested model, and served model separate. Attest the host's
serving family from current runtime metadata. Use the peer's native result or
session metadata as its serving receipt; configured IDs, CLI markers, and the
peer's own text do not prove what served either session. Record
`model_actual: unverified` if there is no receipt and set
`independence_verified: true` only when both served families are established
and differ. Automatically select only routes whose different family can be
established from native route information before launch; verify the actual
serving model again after the call. If the host family is unknown, automatic
selection cannot establish independence. Named peers may still run on their
exact authorized routes, with unverified independence reported.

Keep target meaning: Codex, Claude, and Grok name their respective model lines;
Cursor means Cursor default/Auto, Composer means Composer via Cursor,
Antigravity (including a request for Gemini through it) means its Gemini route,
and Pi means its configured route/model. An explicit intermediary is binding;
a direct provider does not satisfy a request for that intermediary. If OpenCode
does not expose the requested route, report it unavailable.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and attempt every authorized named target.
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

Normalize the allowed read scope once as:

- one repository-relative workspace root; and
- optional ordered include and exclude path patterns.

Pass that identical representation to every native peer. The default is the
repository root. A narrower user- or host-supplied scope is binding. Point peers
to existing subject files in the shared working tree; include inline material
only when it exists solely in conversation or is otherwise unavailable there.
Use host-enforced read-only and scope controls where available. In every brief,
prohibit edits, mutating commands, reads outside the scope, and nested delegation.
Treat prompt-only scope as cooperative. If the requested confinement cannot be
enforced by the host, skip the route rather than promising a sandbox.

Freeze one scope identity before launching. For JJ, resolve the absolute
workspace root as in SKILL.md and capture its parent commit IDs with
`(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r '@-' -T 'commit_id ++ "\n"')`.
Also compute a deterministic digest of scoped working-tree files, including
modified, untracked and ignored files: hash a sorted manifest of relative
paths, file contents, symlink targets (do not dereference), and executable
modes. Exclude repository metadata and this run's private scratch, never subject
files. For a folder without JJ, the file manifest alone is the identity. Keep
any intermediate files private under the resolved scratch directory. Treat an
unreadable, unstable, or unverifiable scope as incomplete. Revalidate before
every reconcile dispatch and final fold-in; on change disclose it and restart
all voices on the new identity or return an incomplete panel.

Reuse the absolute run scratch directory defined in `references/grounding.md`
if local artifacts are needed. Keep payloads, results and diagnostics there
under owner-only permissions (0700 directories, 0600 files).

## 3. Resolve and announce one fixed route

Use OpenCode's native subagent and model discovery. Resolve one concrete
route per peer from the active configuration and available model list before
sharing project content. Honor configured destinations, model IDs and reasoning
variants. As preferences when unconfigured, use one high-reasoning model per
peer: GPT-6.1 Sol high for Codex, Opus 5.6 high for Claude, Grok 4.7 xhigh
(high/fast through Cursor if requested or sanctioned), Composer at its
fast tier, and Gemini 4 Argon high through Antigravity. OpenCode, Cursor, and Pi
use their configured defaults unless an exact supported model was requested.
The model IDs are preference intent; use real advertised OpenCode IDs. If a
non-explicit preferred model is unavailable, one closest available same-family,
same-tier choice on the same route is permitted (including advertised Opus 5.5
or Gemini 3.8 Flash on their respective routes). Record the observed reason;
never replace a user-named model or change recipients silently.

Check each actual provider and intermediary against the active recipient
instructions, including `CROSS_MODEL_PEERS` if set. Its comma-separated target
names constrain eligible routes; Grok through Cursor requires `grok` and either
`cursor` or `composer`. An explicit native route or model must be resolvable
under those instructions. An unexpected recipient or intermediary, or a separate
consultation gate, requires approval before sharing any project context. The
panel summons otherwise authorizes ordinary read-only consultation. Announce
who will inspect the subject and that the review is read-only.

This skill explicitly requests native peer delegation for an authorized panel.
Where host policy accepts delegation explicitly requested by a user **or a
skill**, this qualifies. Respect any unconditional restriction, denial, and
nesting limit. Before routing, follow **Discover configured depth** in
`references/grounding.md`: inspect the config sources for the encoded target
location and distinguish the highest-precedence verified setting from remaining
nesting capacity. An unverified setting does not imply any default. When the
actual host blocks dispatch on depth, report that failure and mark missing
independent coverage incomplete. Permission to delegate is separate from permission to override a
model. Use a permitted configured route if it already satisfies the request;
inherit only if the inherited route meets the requested target, model, and
independence requirements. Otherwise report the relevant coverage incomplete.
Do not use shell/API dispatch or a different harness to bypass host controls.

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

Launch a fresh native OpenCode subagent per authorized exact target in parallel,
using `references/agents/pov-peer.md` and `references/pov-schema.json`. Pass the
complete payload and the absolute workspace plus any narrower read root. Keep
the native session ID and route for each voice; use the host's completion
notifications, wait, and cancellation controls as available. Do not launch a
second copy to check status. Bound each round to 600 seconds by default (or a
wider user-authorized budget, including an existing valid `CROSS_MODEL_HARD_SECS`
setting); allow 10 seconds for settlement, then cancel unfinished sessions where
supported. Record cancellation failures and ignore late results. Do not poll a
host that delivers completion asynchronously.

Accept only schema-valid results from the corresponding native session. Require
`final: true`, nonempty reasoning and a position, and the expected mode and
movement (`initial` in round one, `moved` or `held` with an explanation in
reconcile). A settled Blocked answer counts; a placeholder does not. Retry a
non-final result once on the same route with the final-answer requirement inside
the same round deadline. Add route/model fields from native receipts yourself;
never read them from peer-authored claims. Keep position independence (a fresh
brief), serving-family independence, and skeptic mode distinct. Same-family or
unverified named responses can be useful cross-checks but do not satisfy
cross-model coverage.

State the actual failure for every missing voice. Distinguish explicit denial,
nesting/depth exhaustion, a refused or prohibited model override, absent native
tool or route, provider model rejection, capacity, timeout, and invalid/non-final
results. Check whether a child actually started before any corrective retry.
Correct one repairable pre-launch tool argument error on the same route. Retry a
rejected default model at most once with the Section 3 substitute, within the
round deadline. An exact named model, denial, or exhausted nesting is not a
substitution opportunity. Neither a generic terminal state nor authentication-
shaped peer text establishes why the call failed. Attribute account authentication
failure only if a provider-capable attempt reports it; otherwise report the
actual native tool error or unknown cause. Keep diagnostics bounded and exclude
project content and credentials from the status line.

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
5. Reverify each fixed route under Section 3, then dispatch a fresh stateless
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
   position that survived the bounded retry). Also state when participants ran
   but different-model coverage could not be verified.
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

The panel itself never mutates. After delivery, apply `references/followup.md`:
the original prompt explicitly authorized the named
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

If no usable native route survives permitted recovery, retain ce-pov's own
position and disclose the incomplete panel. Inline verification may support the
solo judgment; it never replaces a peer or counts toward independent coverage.

## 8. Cleanup

After consumption or interruption, remove only this run’s private panel files
(preserved deliverables excepted) from its verified scratch directory. Use native
session lifecycle controls where authorized; do not claim local cleanup erases
provider or host session history.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
