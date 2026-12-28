# Cross-Model POV Panel

This protocol obtains independent peer POVs, reconciles material disagreement,
and returns one ce-pov decision. ce-pov remains the decision-maker: peers are
cross-checks, never substitutes or votes. The panel is read-only and
non-blocking; every branch ends in a panel POV, a solo POV with an availability
note, or the ordinary POV's explicit blocked-on-missing-context result.

## 1. Resolve the subject and participants

Resolve conversational shorthand before spending: "the approach," "these
options," and "the three options presented" mean the single unambiguous
subject identified by the active conversation. Return missing context to the caller when several possible subjects would
materially change the POV and context cannot distinguish them.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and attempt every authorized, reachable named target; record every unmet target.
  Explicit names override
  `oracle` discovery and its cap. Never rewrite named `Cursor` to Composer or
  replace an explicitly named model with another model.
- **Bare `oracle`:** select up to two reachable, attestably different-model
  targets using conversation preference, local configuration, active project
  conventions, then the default order `codex -> claude -> antigravity -> grok`;
  announce the selection and run
  it. Resolve the model through the native catalog; a legacy target name alone does not identify a native route. Invoking `oracle` authorizes this ordinary read-only consultation against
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
Cursor default and Composer are never selected automatically; consider them only when
named or configured as a preference and only if the requested route is available natively.

**Prior-opinion subjects.** When the subject is an already-formed position —
ce-pov's own prior POV or the user's stated view — that position is the subject
artifact and ships in the payload; peers answer the underlying question with
their own verdict, and those `independent` voices enter convergence (unlike
`skeptic` mode, where the critique does not). Any fresh host meta-judgment formed
after the panel request (the summons) is withheld per Section 4's round-1 sequencing. A user-supplied
position is handled identically to a host-authored one — shipped as the subject,
never capitulated to.

## 2. Normalize scope and freeze project identity

Use a canonical absolute project root and a workspace-relative read root with
optional ordered include and exclude patterns. The default is the project root;
never broaden a narrower caller restriction or follow symlinks outside scope.
Point peers to subject files they can read; inline only material they cannot read
in the workspace, such as conversation excerpts. The restrictions are cooperative
unless enforced by native tool permissions. Require read-only peers; do not call a
prompt, working directory, or read-only instruction a confidentiality boundary.
If enforceable containment is required and unavailable, leave that route unrun.

Capture one identity before the initial round. In a JJ workspace use the exact
committed parent ID(s) of the working copy (`jj --ignore-working-copy log --no-graph
-r '@-' -T 'commit_id ++ "\n"'`, from the absolute workspace root). Pair that with a
local digest of the live files within the normalized scope, including dirty and
untracked files, so the result does not depend on JJ snapshotting them. Hash sorted
relative paths, file bytes and symlink entries (including in-scope target content
when readable) without entering metadata (`.jj`, `.git`) or this skill's scratch.
Outside JJ use the same filesystem digest without a parent ID. Use the same scope,
exclusions and hashing procedure every time. Do not snapshot or mutate JJ to get
this identity. Carry it in every prompt. Revalidate it before each reconciliation
launch and final fold-in. If the identity changed or cannot be rechecked, do not
fold stale voices in: restart on the verified new identity within the authorized
budget or report an incomplete panel.

Keep payloads and locally saved results under the private run directory from
Phase 1. If serialized, use mode 600 files under `umask 077`. Only the host writes
these files. Files in the shared tree are read directly by peers where available.

## 3. Resolve and announce fixed native routes

Use OpenCode's native general-purpose subagent with the peer brief. Discover exact
eligible `provider/model` IDs and variants with `opencode.models` and the host's
effective OpenCode configuration. Read `opencode debug paths` / `opencode debug paths
config` where available to identify active layers; honor the effective provider,
agent and model settings. Read relevant project preference and pin settings in
`.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml` (local keys override
tracked keys where supported; don't invent a pin from an unrelated review mode).
Honor `CROSS_MODEL_PEERS` when set as an egress allowlist. Resolve the actual native
provider and every intermediary, and require authorization for each before sharing
subject material. Never route through additional CLIs, transport shims, or a
permission escalation. If an expressly named intermediary (for example Cursor or
Pi) cannot be reproduced by the native tool, mark that exact route unmet. A family
request such as Gemini can use an authorized native provider serving that family;
an explicit model ID or intermediary stays fixed.

Respect configured or explicitly named pins and effort. For an unpinned target,
prefer the matching native editorial tier: GPT-6.1 Sol high, Claude Opus 5.6 high,
Grok 4.7 xhigh, Composer 2.5 fast, and Gemini Neon high, where advertised. Resolve
actual catalog IDs and variants; these names are preferences, not tool arguments.
If an unpinned default is observably refused or missing, allow one closest
same-family, same-tier alternative through the same already-authorized recipient
(e.g. Opus 5.5 or Gemini Helium where compatible). Preserve explicit model and
effort pins. Change neither provider nor intermediary without authorization;
never treat the catalog as proof of account entitlement. For Cursor default,
OpenCode default, or Pi default preserve the requested route and default-selection
semantics if the native host can carry them.

Check these separately before launch:

- **Delegation permission:** a user or this loaded skill can request delegation
  where host policy recognizes that authority. An explicit prohibition or denied
  permission takes precedence. Do not use another tool to bypass it.
- **Nesting depth:** check the effective `experimental.subagent_depth` and current
  nesting; if capacity is exhausted, report that condition rather than assuming a
  permission denial or inventing a model problem.
- **Model selection permission:** use an override only when the host permits it.
  Where an explicit user model request is required, a skill preference or
  project pin alone does not satisfy that rule.
  If it does not, use a suitable inherited-model reviewer within authorization for
  checks where the model is flexible. Keep this review separate from any unmet
  fixed-model or route request; it never fills that slot or proves cross-model
  independence. A refusal of a supported override by the host differs from a
  provider refusing a particular model after dispatch.

Announce selected peers and who will receive material before launch, saying the
review is read-only. Preflight through metadata only, without project content.
Explicit panel requests authorize normal read-only consultation; ask before any
unexpected recipient or intermediary, or when a separate active instruction
requires consent. For a bare oracle, select only credibly distinct configured
candidates; if receipts do not establish independence, report it as incomplete.

## 4. Launch, collect, and validate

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

Read `references/agents/pov-peer.md` and `references/pov-schema.json`. Seed one
fresh native subagent per eligible target with the same full canonical round
payload, the peer brief, and the schema. Use the native tool's read-only profile
when available. Launch independent calls together before awaiting responses and
record each target, round, requested model and variant, selected provider/route,
launch receipt, and native session ID. Native completion events or supported
status/wait APIs are authoritative. A background acknowledgment is not a result.
Do not poll a host that reports completion by event only.

Use the host lifecycle within a finite round budget (600 seconds by default;
honor a valid positive `CROSS_MODEL_HARD_SECS` or a user-authorized limit where the
host permits it). Honor shorter host limits as capability limits. At the deadline,
use native cancellation where supported; otherwise report outstanding sessions
and ignore late results. Do not claim a stop you could not verify. Distinguish
pre-launch errors, tool or capacity problems, permission and depth limits, model
refusal, and started-session failures. Attribute auth/quota only when the native
provider diagnostic establishes it. Give the same complete payload to every peer;
if it does not fit a route, mark that voice unavailable, without truncating.
Preserve the common payload limit (200,000 bytes by default, overridable by a
valid `CROSS_MODEL_MAX_PAYLOAD_CHARS`); individual native context limits can
be tighter.

On a recoverable launch error, confirm no session started and retry the same
route once after correcting the observed cause. Respect queued work and do not
launch duplicates. On an unpinned model refusal apply the single same-recipient
fallback in Section 3. On a malformed or non-final reply ask once more for the
complete final JSON within the same deadline and on the same fixed route. Never
broaden scope, change recipients silently, or expose another voice's position in
an initial-round recovery. Drop a failed voice after applicable bounded recovery
and retain its observed cause. Track every requested or selected voice through
every applicable round, including unavailable, timed-out and dropped voices.

Read results only from the matching native session/completion. Validate one JSON
object against the schema: nonempty position and reasoning, source-attributed
evidence items, matching mode, `movement: initial` initially or `moved` / `held`
with explanation during reconciliation, and `final: true`. A settled `Blocked`
answer counts; a placeholder does not. Record peer evidence separately from native
execution receipts. Save, per voice, the requested target, native route, provider,
intermediary if any, requested model and variant, served model and family, and
`independence_verified`. Use `unverified` for an absent serving receipt. Never
infer served identity from the requested model, an installed CLI, the persona's
voice label, or the peer's self-report. Determine the host's served family from
host-provided serving metadata under the same rule. Set `independence_verified`
only when authoritative host and peer receipts establish different families.
Withholding the host's position protects independent reasoning but does not prove
cross-model independence. A same-family or unverified peer can be useful, with
its status disclosed and without counting it as verified cross-model coverage.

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
5. Revalidate each fixed route under Section 3, then launch a fresh native
   round. The same recipients need no question; an unexpected new recipient or
   intermediary does. A failed peer is dropped for later rounds; do not reuse its
   older position as if it participated.

When the initial independent voices materially dissent, run at least one
reconcile exchange before any stop, unless the user limited the run to one
pass. If the exchange cannot run, disclose incomplete reconciliation. Deciding over a dissenter who never saw the counter-evidence is not a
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
failure, and a serving or independence caveat only where a receipt disagreed, no
model was requested, or independence affects credibility. Do not dump route or model diagnostics unless they
materially change the conclusion or the user asks. Never attribute a position to
a model that did not run. Explicitly flag incomplete cross-model coverage even
if a same-model or unverified peer supplied a useful opinion.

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

## 8. Cleanup

Once native peers finish or stop, remove only consumed panel payloads, logs, and
results beneath this run's private scratch directory. Verify ownership and path
containment first. Preserve any separately requested report. Do not claim deletion
of native session records you cannot remove; use authorized native cleanup if
available. Follow the same cleanup on failure, timeout, or interruption.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
