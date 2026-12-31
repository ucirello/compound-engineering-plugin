# Cross-Model POV Panel

This protocol obtains independent peer POVs, reconciles material disagreement,
and returns one ce-pov decision. ce-pov remains the decision-maker: peers are
cross-checks, never substitutes or votes. The panel is read-only and
non-blocking; every branch ends in a panel POV, a solo POV with an availability
note, or the ordinary POV's explicit blocked-on-missing-context result.

## 1. Resolve the subject, host, and participants

Resolve shorthand to the one unambiguous subject in the conversation. Return missing context when several possible subjects would materially change the POV.

Keep target, actual OpenCode route and any intermediary, requested model/tier, and served model separate. Attest the host's family only from serving metadata published by the runtime, not an environment marker from another harness, provider brand, or requested model. Set `independence_verified: true` only where serving receipts attest that the peer and host families differ. If the host family is unknown, automatic discovery cannot select a verifiably different family; explicitly named peers may still yield useful, unverified cross-checks. Same-model reviewers are separate reviewers without cross-model independence.

Apply exactly one participation branch:

`oracle` is shorthand for the panel behavior, not a keyword gate. An explicit
request to consult other models, gather independent peer opinions, pressure-test
with named peers, or reconcile their disagreement enters the same protocol even
when the request never says `oracle`. A request for ce-pov's take alone does not.

- **Named peers:** exact and uncapped. Announce and attempt every named target whose exact constraints can be met natively; report unavailable targets.
  Explicit names override
  `oracle` discovery and its cap. Never rewrite named `Cursor` to Composer or
  replace an explicitly named model with another model.
- **Bare `oracle`:** select up to two reachable, different-model candidates supported by the runtime
  before dispatch using conversation preference, local configuration, active project
  conventions, then the default order `codex -> claude -> antigravity -> grok`;
  announce the selection and run it. Verify actual independence from receipts afterwards. Invoking `oracle` authorizes this ordinary read-only consultation against
  the current project.
- **Explicit unnamed cross-check:** skip the correction-cost check and use the
  count rule below; announce the selected peers and run them.
- **No explicit cross-check:** after ce-pov independently forms its POV, offer
  only when meaningful downstream work will build on the take before an error
  would show up, or it feeds a shared, public, security, or data commitment.
  Adoption Tier 1 is ineligible; Tier 2/3 are eligible. A warm invocation (a
  mid-session second opinion) never offers.

For the count rule: zero eligible means solo plus one availability line. One
or more auto-selected peers means one concise progress line naming the selected
targets before dispatch. Exclude Cursor default and Composer from automatic
defaults; consider them when named or configured as a preference.

**Prior-opinion subjects.** When the subject is an already-formed position —
ce-pov's own prior POV or the user's stated view — that position is the subject
artifact and ships in the payload; peers answer the underlying question with
their own verdict, and those `independent` voices enter convergence (unlike
`skeptic` mode, where the critique does not). Any fresh host meta-judgment formed
after the panel request (the summons) is withheld per Section 4's round-1 sequencing. A user-supplied
position is handled identically to a host-authored one — shipped as the subject,
never capitulated to.

## 2. Normalize scope and freeze repository identity

Resolve the absolute JJ workspace root. Normalize the allowed read scope as one workspace-relative root plus optional ordered include/exclude patterns, defaulting to the workspace root. Pass the identical scope to each peer. Narrower scope is binding. Peers inspect existing subject files and evidence in place; inline only conversation-only or otherwise unavailable material. Tell peers not to edit the project or intentionally inspect outside scope. Use native read-only restrictions where available; do not represent cooperative path patterns, cwd, or tool instructions as a confidentiality or write sandbox.

Capture the exact committed base and a deterministic digest of scoped dirty and untracked content. In JJ, run commands with the absolute workspace as cwd, e.g. `(cd "$workspace_root" && jj log --no-graph -r '@-' -T 'commit_id ++ "\n"')`; retain the full parent set if there is more than one. Use the working-copy tree and scoped status/diff, and deterministic local path/type/mode/content hashing for changes and untracked content the JJ snapshot does not cover. Preserve deletions, binary differences, and symlink identities; exclude only this run's private scratch from the fingerprint, not subject evidence. Do not traverse symlink targets outside scope. For a non-JJ project use a deterministic local scoped snapshot without inventing a committed base. Revalidate before each reconcile dispatch and final fold-in. On change, restart all voices against the new identity or report the panel incomplete. If identity cannot be captured or verified safely, report the panel incomplete.

Reuse the absolute private `$SCRATCH_DIR` from `references/grounding.md`. Keep all payloads, logs and artifacts under its run root, create private round directories, and create payloads under `umask 077` with mode 600 before dispatch. Do not use scratch as a route to broaden the evidence scope.

## 3. Resolve and announce one fixed native route

Use the user's exact request and the applicable `.rocketclaw/config.yaml` / `config.local.yaml` model, tier, and route settings as desired behavior. Resolve supported IDs and capabilities through `opencode.models` or `opencode models` via shell, without sending project content during discovery. Defaults express model and tier intent; they do not authorize dispatch through their historical harnesses:

| Target | Default model intent |
| --- | --- |
| `codex` | `gpt-6.1-sol`, high |
| `claude` | `claude-opus-5-6`, high; `claude-opus-5-5` is the preferred compatible fallback |
| `grok` | `grok-4.7`, xhigh; an explicitly requested Cursor route historically uses high/fast with 256k context |
| `antigravity` / Gemini | `gemini-4-neon`, high; `gemini-helium` is the preferred compatible fallback |
| `composer` | `composer-2.5`, fast; distinct from Cursor default/Auto |
| `cursor` | Cursor default/Auto, no forced model |
| `opencode` | configured OpenCode default/auto unless pinned |
| `pi` | Pi's configured default unless pinned by provider/model |

A model-family request can run through OpenCode when OpenCode can satisfy it; an explicitly fixed harness, recipient or intermediary is binding. If Cursor, Composer, Pi, Antigravity, or another fixed target/route cannot be provided natively as requested, report it unavailable rather than switching dispatchers or relabeling another peer. When a configured/default model (not a user-pinned model) is unavailable, a compatible same-target, same-family, same-tier substitute is allowed only on the same route with the same recipients. Record the observed reason and substitution. Keep all actual recipients within the applicable policy and allowlist, including `CROSS_MODEL_PEERS` if configured. Do not infer reachability or authentication from a listed model alone. Announce the selected peers and their read-only consultation before dispatch. Ask before adding a permissible but unexpected recipient/intermediary or when an active instruction independently requires approval. An affirmative panel request otherwise authorizes the ordinary read-only consultation.

When checking the configured target allowlist, the Gemini preference uses the literal `antigravity` token; an unavailable or unsanctioned target is reported by its configured name. Do not use another alias to evade the allowlist. State who will inspect the project in progress updates; keep detailed model, receipt, and launch diagnostics in the panel record unless they affect the user's choice.

Apply the delegation, model-override and depth checks in `references/grounding.md` independently. This skill explicitly requests native peer dispatch when a panel runs, satisfying a user-or-loaded-skill delegation rule without further approval. An unconditional prohibition or actual denial still applies. Omit `model` when host rules disallow overriding it; inherit only for a permitted peer whose identity and requirements that model can satisfy. With authorization, a suitable inherited-model critique can be reported as supplementary, never as the missing fixed-route or cross-model pass. Diagnose launch failures from the native error, distinguishing rejected model arguments, exhausted depth/capacity, missing tools and denied permission. Do not bypass any of these with a different harness or shell dispatcher.

## 4. Dispatch, wait, and collect

Prepare one canonical payload containing the framed question, subject shape, normalized read scope, repository-scope identity, mode, paths to existing subject material, and required conversation-only material. Use `references/agents/pov-peer.md` and pass the schema from `references/pov-schema.json`.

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

Launch one native subagent per resolved peer, in parallel before waiting on any one, and retain its native session/job ID when exposed. Carry the same absolute workspace and normalized scope into each dispatch. Use the native completion notifications or supported status/wait facilities; never replace a pending native run with another worker or shell dispatcher. Keep the default round budget of 600 seconds with 10 seconds of settlement grace, measured from the last launch, or honor a larger explicitly configured `CROSS_MODEL_HARD_SECS` budget. Observe the host's actual hard limits, collect completed results as they arrive, and stop/cancel overdue run-owned peers through native controls where supported. If cancellation or termination cannot be verified, stop waiting at the deadline, exclude late output, and report the unresolved state. Do not remove scratch that a live worker may still be using.

Associate results and diagnostics only with the dispatched native job and its private round output. Accept only schema-shaped, `final: true` artifacts with nonempty position and reasoning. A settled blocked verdict is usable. Retry a non-final result once on the same permitted route within the same deadline, explicitly requiring a final answer; drop a repeated placeholder or one without time left. Initial movement is `initial`; reconciliations require `moved` or `held` plus the reason. A terminal native status alone proves no usable result.

Record `cross_model_target`, `cross_model_route`, `cross_model_harness`, `model_requested`, `model_actual`, `serving_family`, and `independence_verified` from the selected route and native serving receipt. Do not trust model self-report as serving evidence; use `model_actual: unverified` and `serving_family: unknown` where metadata is absent, without converting the requested model into a served one. Record inherited or auto selection as such if no fixed model was requested. Verify each fixed model/route and required independence before claiming coverage; receipt mismatches and absent required verification leave that coverage incomplete.

Classify each failure from the actual native error or bounded diagnostic. Shared infrastructure failure can affect every route; one peer's quota, rejected model, or timeout does not automatically affect the others. Retry a rejected default model at most once with the compatible native substitute allowed in Section 3; never swap an explicit model. Attribute an authentication failure to the account and suggest credential refresh only when provider-capable dispatch or a provider response establishes it. A sandbox or permission error is not evidence of logout.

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
reasoned convergence. If a required exchange cannot run, report incomplete
reconciliation rather than claiming convergence.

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
- **Coverage incomplete:** say so whenever a required different-model pass or fixed route is missing, even if a same-model critique or other survivor was useful.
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

The panel itself never mutates. After delivery, apply `references/followup.md`'s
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

Distinguish transient native dispatch failures from started-peer failures. For a plausibly recoverable prelaunch failure, confirm no duplicate was started, then retry the same authorized native route with unchanged model intent, scope and independence rules. Stop when a failure repeats or the aggregate deadline expires. Do not retry permission denials or bypass unavailable native dispatch or exhausted depth. Drop failed voices and preserve any usable panel; when none survive, return the grounded solo POV with the observed availability reason and incomplete panel coverage. The inline host may finish its own POV but cannot supply an independent peer voice.

## 8. Cleanup

Once peer work is settled, remove consumed panel payloads, logs, results and round directories beneath the current private run root on success, failure, timeout or interruption. Verify containment and ownership before reading or deleting files; do not follow symlinks outside the root. Keep the decision-relevant receipt facts in the panel record; do not retain raw peer context beyond its use. Do not delete a separately requested write-up or evidence a live worker still needs.

## Participation, announcement, and disclosure (relocated from the body)

A summons (a panel request) is an **affirmative** request to consult or reconcile peers, detected by reasoning over the invocation context — the user's wording or a calling skill's args. Wording that declines consultation ("solo POV, do not cross-check") or merely recounts a past cross-check names the same terms without asking for one, and is not a summons: peers are not dispatched and no project context leaves the run. For an affirmative request, a caller's paraphrase in one channel never cancels a summons still present in another; only a summons erased from every readable channel upstream is unrecoverable here.
Invoking a named peer, an explicit cross-check, or `oracle` authorizes the panel protocol's normal read-only consultation against this project. Announce the selected peers before dispatch; ask only when a retry adds an unexpected recipient or intermediary, or an active instruction requires separate approval. Peers inspect the shared working tree directly and are told not to edit it. The panel protocol preserves an unbiased initial round, bounds evidence-based reconciliation while honoring user-supplied pass limits, and attributes only receipt-supported independence.
Any POV delivered after a summons states which peers ran, or that none did and the observed reason; if no panel runs after a summons, keep the verdict content unchanged but add that panel-status line rather than shipping a bare solo verdict. A POV with no summons keeps the solo result unchanged with no panel note.
Keep the host's own frozen position out of an independent peer's initial context; expose it only when the requested task is to critique that position or when a later reconciliation round compares already-formed views.
