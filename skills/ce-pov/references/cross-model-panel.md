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

Keep the user-facing target, actual OpenCode provider route, requested model and
served model separate. The requested choice and the native tool argument are
routing intent. Only runtime-published serving metadata counts as a receipt;
an inventory listing, launch argument or a peer's self-report does not. Record
`model_actual: unverified` if the native tool furnishes no serving receipt.
Resolve the host's own serving family from runtime-published model metadata as
well. A product name or requested model is insufficient.

Independent reasoning and cross-model independence are separate. Compare
receipt-supported serving families before counting a voice as different-model
corroboration. A same-model peer can supply a separately formed opinion but
cannot fulfill a required different-model pass. If the host or peer family is
unverified, record `independence_verified: false`, disclose the incomplete
cross-model coverage, and do not present agreement as independently served.
For automatic discovery, select only candidates capable of serving a different
family given the verified host family; confirm actual serving after launch.
If the host family cannot be verified, do not auto-select; an exact named peer
may still run when its route can be honored.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and attempt every named target within the permissions and routes below.
  Explicit names override
  `oracle` discovery and its cap. Never rewrite named `Cursor` to Composer or
  replace an explicitly named model with another model.
- **Bare `oracle`:** select up to two reachable, eligible different-model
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

Pass that identical representation to every native peer prompt. The
default is the repository root. A narrower user- or host-supplied scope is
binding and is never broadened. Peers launched on the same host inspect existing
subject files and supporting evidence directly from this shared working tree;
point them to those files instead of copying their contents into the payload.
Pass material inline only when it exists solely in the conversation or is
otherwise unavailable in the workspace.

Treat include and exclude path patterns as cooperative unless the native tool
turns them into filesystem controls. Never present prompt-only patterns, a
working directory or a read-only instruction as a confidentiality boundary.
Use native read-only permissions where available. In every peer brief forbid
writes, mutating commands, escalation requests, further delegation and reads
outside scope. Allow only scoped evidence reads and public subject-level web
checks under existing permissions. If the required access controls cannot be
enforced, mark the affected route unavailable.

Before initial dispatch, capture one **repository-scope identity**. In a JJ
workspace, record the committed parents of the live working-copy change with
`(cd "$workspace_root" && jj log --no-graph -r '@-' -T 'commit_id ++ "\n"')`.
For workspaces and non-repository projects alike, use shell or local file reads
to compute a deterministic digest of scoped working-tree content, including dirty
and untracked files. Hash ordered relative paths and content with mode/type and
symlink targets; do not follow links outside scope. Exclude administrative
metadata and the current run's own scratch. Include the identity in every peer
brief and revalidate it before every reconcile dispatch and final fold-in. If
identity changed or cannot be validated, do not fold potentially stale voices
into the current project: restart all voices on a verified new identity or
return an incomplete panel result.

The caller passes this panel the resolved absolute `$SCRATCH_DIR` created in
SKILL.md Phase 1. Keep payloads, raw output, logs, and result artifacts there;
do not reconstruct the scratch root in this reference. Create each payload under
`umask 077`, then `chmod 600 "$PAYLOAD_PATH"` before dispatch; do not rely on
the ambient umask or a mode flag alone.

## 3. Resolve and announce one fixed native route

Resolve model intent from the explicit request, then active project conventions
and configuration (`.rocketclaw/config.yaml` and applicable
`.rocketclaw/config.local.yaml` settings), then these default preferences. Use
`opencode.models` to resolve exact advertised `provider/model` IDs and variants
without sending project material. A similar name alone does not establish the
same target, model or authorized recipient.

| Target | Preferred model and tier |
|---|---|
| `codex` | `gpt-6.1-sol`, high |
| `claude` | `claude-opus-5-5`, high |
| `grok` | `grok-4.7`, xhigh; through Cursor only when that distinct route is requested and natively available, high/fast with 256k context |
| `cursor` | Cursor configured default/Auto; no forced model |
| `composer` | `composer-2.5`, fast (the Composer ceiling) |
| `opencode` | OpenCode configured Auto/default or an explicit pin |
| `antigravity` | `gemini-4-argon`, high; preferred fallback `gemini-3.8-flash` if Argon is unavailable |
| `pi` | Pi configured default, or the specified provider/model pin |

Cursor default and Composer remain distinct. Preserve provider or intermediary
requirements in a named route: a Cursor or Pi default is not OpenCode's inherited
model, and Grok through Cursor is not a direct Grok route. Treat any target whose
actual route is not available through native OpenCode dispatch as unavailable.
A Gemini peer uses the `antigravity` target in selection and the allowlist. Never
select the host's own family as an automatic different-model peer.

Where an active `CROSS_MODEL_PEERS` allowlist is supplied, enforce it along with
project recipient restrictions. Grok through Cursor requires both `grok` and a
sanctioned Cursor intermediary (`cursor` or the legacy `composer` token).
Resolve the target, model/variant, actual provider and every intermediary before
sending material. A retry that adds an unexpected recipient or intermediary
requires disclosure and approval. Separate active consultation gates still apply.
An unavailable default may use one advertised closest equivalent in the same
requested target, family and tier, with unchanged recipients and recorded reason.
Never swap an explicitly requested model or silently drop its required tier.

Apply the three separate checks in `references/grounding.md`: this skill
explicitly requests native delegation for the authorized panel; a user-or-skill
permission rule allows it, but a prohibition or denial controls. Only pass a
`model` override if separately authorized under host policy; bare `oracle` or
project configuration alone does not satisfy a host rule requiring an explicit
user model request. An inherited model can supply a separately formed opinion
only where the request permits it. If the fixed route, tier, or different-model
coverage cannot be satisfied, disclose it as incomplete. Check discovered
`experimental.subagent_depth`, source precedence and actual remaining capacity
separately. Use actual errors to distinguish depth/capacity, tool availability,
permission and model rejection. Do not bypass any of them through shell, an
alternate harness, or improvised dispatch.

Announce who will inspect the subject and that the review is read-only before
dispatch. Do not recite probes, repository identity, scratch paths or job
mechanics. Do not promise that repository secrets are inaccessible. Mention a
cooperative scope restriction only when it affects the user's choice.

## 4. Dispatch, wait, and collect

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

Apply the canonical payload size gate (200,000 bytes by default, or a valid
`CROSS_MODEL_MAX_PAYLOAD_CHARS` setting). Verify that the same complete payload
fits every selected route's context; never truncate it per provider. A route that
cannot accept it is unavailable under the ordinary partial-panel degradation rule.

Dispatch one fresh generic OpenCode native subagent per eligible peer. Pass the
canonical payload, `references/agents/pov-peer.md` and `references/pov-schema.json`
with the declared absolute workspace and read scope. Bind each native task/session
ID to the fixed route and round. Start peers together before waiting, and collect
completed peers while others run. Never open or reuse an unrelated session.

Use the native tool's supported wait/status and cancellation facilities when
background dispatch is available. Preserve the aggregate wait window measured
from the last initial launch: 600 seconds by default, or a valid larger user-set
`CROSS_MODEL_HARD_SECS`, plus at most 10 seconds of grace. Continue a pending native
wait rather than launching another peer. Where native progress metadata exposes
actual inactivity, preserve the 180-second peer idle window or a valid
`CROSS_MODEL_IDLE_SECS` setting; a silent or unsupported progress interface does
not establish inactivity. On deadline or interruption, cancel
outstanding run-owned jobs when the tool permits it and make a final bounded
status check. If cancellation is unavailable or incomplete, report that fact;
exclude late or unsettled results and never claim they were stopped.

Classify each peer using the observed native outcome. A completed task alone
proves neither an answer nor the requested serving route. Accept only a usable
schema-shaped response with non-empty position and reasoning, the expected mode,
and valid movement (`initial` for the initial round; `moved` or `held` with an
explanation for reconciliation). `final: true` declares a settled response,
including a reasoned `Blocked` verdict. Retry a non-final response once on the
same route and within the same window; if it recurs or time runs out, drop the
voice and record the non-final response. Read only outputs belonging to the
recorded native tasks. If materializing results, keep them under the private run
scratch with one target-specific file per round.

Bind the response to the task's known target and OpenCode route; record requested
model, receipt-supported served model, and `independence_verified` separately.
Use `unverified` when there is no serving receipt. A reply from a different
model than a required fixed model is not completed coverage. If the native tool
rejects an eligible default model before launch, apply the single same-route
substitution rule in Section 3 within the remaining window. Never retry a denied
operation or replace an explicit model. Report observed quota, authentication,
provider and dispatch errors at the scope they actually affect. Attribute an
account authentication failure or offer login remediation only when provider
metadata or a provider response establishes it. Generic errors and peer text do
not establish account state.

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
  position that survived the bounded retry).
- **No survivor:** deliver the solo POV with "cross-model check unavailable or
  incomplete." When a summons was present but the panel branch never entered
  (no reachable peers, or the branch was never entered), still state that panel status —
  which peers were attempted, or that none ran and the observed reason — rather
  than shipping a bare solo verdict.

Retain target, route, requested model, served model, and independence receipts in
the panel record, but keep the default chat note decision-relevant: name the
peer by target and requested model, its position and movement, any observed
failure, and a serving or independence caveat where a receipt disagreed, no
model was requested, or independence is unverified for requested cross-model
coverage. Do not dump route or model diagnostics unless they
materially change the conclusion or the user asks. Never attribute a position to
a model that did not run.

The panel itself never mutates the project. After delivery, apply `references/followup.md`'s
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

Distinguish returned route failures from pre-launch native dispatch failures.
For a plausibly recoverable pre-launch error, verify that no task began; correct
the actual error and retry the same fixed route only within the aggregate deadline
and only while failures are new and recoverable. Never retry a denial, evade a
depth limit, duplicate a running session, widen scope, or reveal a withheld
position. Drop the affected voice on repeated failure, an unavailable route, or
expiry. Continue with the remaining voices and disclose incomplete coverage.

## 8. Cleanup

After peer work has settled or been cancelled, remove consumed panel payloads,
raw logs, and result files owned by this run under its private scratch directory,
on success, failure, timeout, or interruption. Preserve deliverable write-ups and
files still in use; never delete outside the verified run directory. Native
session retention follows the host's lifecycle; do not modify its internal storage
or claim deleting local scratch deletes native session records.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
