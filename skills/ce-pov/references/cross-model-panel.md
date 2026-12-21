# Cross-Model POV Panel

Obtain independent peer POVs, reconcile material disagreement, and return one
decision. The coordinating agent owns the decision. Peers cross-check it; they
do not vote. A panel is read-only and never blocks delivery of an otherwise
grounded solo POV. Missing requested coverage must be disclosed as incomplete.

## 1. Resolve the subject and participants

Resolve conversational shorthand against the active conversation; return
missing context if competing readings would materially change the judgment.
An affirmative request for a panel, independent opinions, a cross-check, named
peers, or `oracle` enters this protocol. A decline, a reference to a prior
panel, or a request for this skill's own take does not. Consider both the user
request and the calling skill's arguments; a paraphrase in one channel does
not cancel a request still present in another.

- **Named peers:** exact and uncapped. They override oracle discovery and its
  cap. Announce and attempt every permitted named target. Never silently drop
  one, change a named model, or turn Cursor default/Auto into Composer.
- **Bare `oracle`:** choose up to two reachable targets whose advertised model
  family differs from the host's attested family. Use conversation preference,
  applicable local configuration, active project conventions, then
  `codex -> claude -> grok -> antigravity`. The final independence claim
  still requires a serving receipt.
- **Explicit unnamed cross-check:** skip the correction-cost check, run the
  selected peers under the same count rule, and announce them.
- **No explicit request:** after independently forming the POV, offer a
  panel only when meaningful downstream work would build on the result
  before an error would surface, or it informs a shared, public, security,
  or data commitment. Tier 1 adoption and warm invocations never get an
  unsolicited offer. Do not dispatch on an offer until accepted.

Cursor and Composer are not automatic defaults; use them only by name or
configured preference. If the host's actual serving family is unknown, do
not guess that an automatically selected peer would be independent. With
zero reachable peers, give the solo POV with an availability line.

An already-formed opinion explicitly submitted for peer review is the
subject, whether the opinion was the user's or the host's. Include it intact.
Peers judge the underlying question independently; withhold the host's fresh
judgment about that opinion until reconciliation. Use skeptic mode only when
the actual task is to critique the host's position.

## 2. Freeze scope and project identity

Resolve the target's absolute workspace root with `jj workspace root` from
that workspace. One normalized scope consists of a workspace-relative read
root (default `.`) and ordered optional include/exclude patterns. Give every
peer the identical scope and paths to the material. Include contents inline
only when the subject material is unavailable to peers in the workspace.
Reject paths and symlink targets that would widen the allowed scope.

Use the shell only for permitted local operations, such as computing a scope
identity and writing private scratch. Capture the baseline parent revision
IDs and a deterministic digest that detects changes to paths, file bytes,
symlink targets, executable modes, and presence or absence inside the allowed
scope, including dirty and untracked files. For JJ parent IDs, run
`(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r '@-' -T 'commit_id ++ "\n"')`;
see [JJ's CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).
Sort parent IDs and filesystem records consistently; do not traverse control
directories, inspect outside scope, or include this run's scratch. Outside
JJ, use the local project root and record the scoped filesystem digest with
no revision ID. Give every peer the same identity. Revalidate before each
reconcile round and final fold-in. A change requires restarting all voices
on the new identity within the run's remaining budget or returning an
incomplete panel; never fold stale voices into the current project.

Scope patterns and read-only instructions are binding on the peer. They are
cooperative unless native tools enforce them. A cwd or a prompt is not a
confidentiality or write sandbox. Do not dispatch if required isolation is
unavailable. Deny mutations where native permissions support it. Research
queries must follow `agents/pov-peer.md`'s restrictions on external queries.

Reuse the absolute private `.tmp/` scratch created by `grounding.md`.
Keep payloads, receipts, and raw results there. Use mode 600 for payloads and
records, private round directories, and distinct result paths per peer.

## 3. Resolve one fixed native route

Read the desired peer, model, and reasoning effort from explicit instructions
and the applicable project policy before using editorial defaults. For ordinary
peer settings, read `.rocketclaw/config.local.yaml` over `.rocketclaw/config.yaml`
key by key (`cross_model_peer`, `cross_model_model`, `cross_model_effort`).
Treat examples as examples, not active settings. A configured preference
informs selection; it never cancels an affirmative panel request or overrides
active egress policy. `cross_model_review_mode` controls the conditional code
and document review passes, not an explicit POV summons.

Keep the target, required intermediary, requested model/effort, actual
OpenCode route and recipients, and served model distinct. These targets and
defaults express intent. Resolve them against the active OpenCode model
catalog (`opencode.models`), using exact advertised `provider/model` IDs and
supported variants. A permitted `opencode models` shell capability probe may
list IDs if the native catalog is unavailable; it must not hand project
content to a provider or launch a model.
Catalog availability does not establish authentication, account entitlement,
actual service, or permission to use the model.

| Target | Desired model and reasoning tier | Route intent |
|---|---|---|
| `codex` | `gpt-6.1-sol`, high | Codex model family |
| `claude` | `claude-opus-5-5`, high | Claude model family |
| `grok` (`grok-cli`) | `grok-4.7`, xhigh | Direct Grok route preferred |
| `grok` (`grok-cursor`) | `grok-4.7`, high/fast, 256k | Cursor intermediary if explicitly required, or direct route unavailable and Cursor sanctioned |
| `cursor` | Cursor default/Auto | Cursor's selected default; distinct from Composer |
| `composer` | `composer-2.5`, fast | Composer through Cursor |
| `opencode` | OpenCode default/Auto unless pinned | Native OpenCode default |
| `antigravity` | Gemini `gemini-4-argon`, high; editorial fallback `gemini-3.8-flash` | Google Antigravity/Gemini |
| `pi` | Pi configured model unless `provider/model` is pinned | Pi-configured route |

Preserve the exact intermediary if the request or policy requires it. A
family-equivalent model in OpenCode does not fulfill an intermediary-specific
route without verified native support. Never use `cursor-agent`, a provider
CLI, ACP, a separate OpenCode process/session launch through shell, or another
harness as a replacement dispatcher. Report unavailable fixed routes as
incomplete. A named or configured model pin is exact. If an editorial default
is unavailable or refused, choose only the closest advertised same-target,
same-family, same-tier equivalent on the authorized route; prefer the
Antigravity Flash fallback when the account does not advertise Argon. Keep
explicit tier pins; when the Codex editorial high variant is rejected, one
attempt at that same model's account default is allowed only when the higher
tier was not required, and the lost tier must be disclosed.

Validate all actual recipients, including intermediaries, before sending
project material. Honor `CROSS_MODEL_PEERS` when set: `grok-cursor` requires
`grok` plus `cursor` or legacy `composer`; `grok-cli` requires `grok`;
Cursor default requires `cursor`, Composer requires `composer`, and Gemini
requires `antigravity`. The other targets require their own literal key.
Do not automatically select the host's own harness for Pi or Antigravity,
or Gemini as a different-model peer when the host already serves Gemini.
Describe the selected peers and read-only consultation in one ordinary-language
progress update. A named peer, cross-check, or `oracle` authorizes the
ordinary consultation, subject to applicable permissions. Ask only when
an active instruction gates external consultation or a retry would add an
unexpected recipient or intermediary. Never let a worker hop routes.

## 4. Dispatch and collect

**Delegation, model choice, and depth are separate.** Dispatch one fresh
generic OpenCode subagent per selected peer, in parallel before waiting.
This reference expressly requests delegation and qualifies under a user-or-skill
delegation rule. Respect unconditional higher-priority prohibitions and
actual denials. If the host permits model overrides only on an explicit
user model request, do not pass the optional `model` argument for a skill
tier or config preference alone. Use an inherited model only when suitable
under the requested route and tier. When same-model input is useful and
permitted, label it separately; it does not fulfill a required different-model
pass. Report unmet required routes, model choices, or tier coverage.

Check the active workspace's configuration sources to establish the
applicable `experimental.subagent_depth` and account for the current nesting.
Use OpenCode's authenticated `opencode api get
'/api/config?location%5Bdirectory%5D=<URL-encoded-absolute-workspace-root>'`:
it returns source entries; inspect the applicable entries in
[configuration precedence](https://opencode.ai/v2/docs/config#locations),
not the plugin package's bundled default or an assumed effective-config
response. Diagnose an actual nesting limit from the actual tool error.
Distinguish it from a missing tool, denial, model-argument rejection, and
temporary capacity. Never retry a denial, bypass nesting with shell, or
claim a failed dispatch ran. Inline read-only work can support the solo
POV but cannot replace an independent peer; an authorized parent coordinator
may dispatch only where one already owns the panel and can preserve the brief,
route, scope, and independence.

Build one complete canonical payload with the framed question, subject
shape, scope and identity, mode, subject paths, and conversation-only
material labeled as such. Include source-located facts and the user's
decision-relevant goals, preference strength, and evidence. Allow rejecting
all options or the frame. Present options symmetrically. For the initial
independent round, keep the host's frozen POV, other voices' conclusions,
interpretations, advocacy labels, and risk rankings out of context. The full
subject and its own arguments remain available, including a prior opinion
when that is the subject. In skeptic mode supply the position to critique.
Never truncate the payload per provider. Preserve the
`CROSS_MODEL_MAX_PAYLOAD_CHARS` gate (default 200000 bytes as measured on
disk), and mark routes unable to accept the payload incomplete.

Prime each fresh agent with `agents/pov-peer.md`, the canonical payload and
`pov-schema.json`. Verify it can inspect the same workspace before sending
content. Explicitly pass every input it needs; do not share the host's
conversation or resume an earlier turn as a new independent round. Collect
JSON through native task/session results. Only consume a result tied to this
run's recorded session ID, target, and round. Model prose cannot certify its
own route or serving identity.

Track a finite window using `CROSS_MODEL_HARD_SECS` (600s default) for each
peer, and collect results as they arrive, with at most ten seconds' grace
after the last start for that round's collection. Preserve the configured
60s session-start and 180s idle bounds where native lifecycle events permit
observing those states (`CROSS_MODEL_SESSION_START_SECS`,
`CROSS_MODEL_IDLE_SECS`); lack of a progress event alone does not prove idle.
Use native completion notifications, or bounded native waiting if provided,
and native cancellation on timeout or interruption when available. Do not
shell-poll, fabricate liveness, or keep waiting beyond the aggregate deadline.
If cancellation is unavailable, stop waiting, exclude late replies, report
the unresolved lifecycle state, and keep anything the live peer still needs.

Classify starts and terminal outcomes from observed diagnostics. A
recoverable pre-launch infrastructure/argument error permits a corrected
native retry on the same fixed route once per distinct cause, within the
remaining window; check first that no job launched. A model override
rejection permits an authorized inherited model only if it satisfies the
route, or the bounded default-model substitution above; never replace a
named pin. An actual missing tool, permission denial, or exhausted depth is
not a reason to try another dispatcher. Record scoped pre-egress transport
failures separately from launched provider failures. Attribute a quota or
account authentication failure only from authoritative launch/provider
evidence; an auth-shaped error in a restricted tool context does not prove
the user is logged out.

Accept only schema-valid JSON with the requested mode, non-empty position
and reasoning, and `movement: initial` for an initial round or `moved`/`held`
with rationale for reconciliation. `final: true` is required; a settled
Blocked answer counts. If the only failure is a shaped non-final answer,
retry once with a final-answer instruction on the same route, model, scope,
and payload, using only the time remaining. Keep the
`CROSS_MODEL_RETRY_MIN_SECS` floor (60s default) for this retry. A second
placeholder or insufficient time drops that voice; record the actual reason.

Attach a coordinator-owned receipt with `cross_model_target`,
`cross_model_route`, `cross_model_harness`, `model_requested`,
`model_actual`, `serving_family`, and `independence_verified`. Record the
actual route as OpenCode plus any verified provider/intermediary rather than
the historical dispatcher. Attest the host and peer families from runtime
serving metadata tied to their sessions, not requested IDs, catalog entries,
product brands, inherited environment markers, or the model's own claims.
If no serving receipt exists, record `model_actual: unverified`. Set
`independence_verified: true` only when both families are attested and
different. A mismatched receipt or unverified required cross-model pass
leaves coverage incomplete even if the judgment is useful. Keep target,
requested model, and serving caveats distinct in disclosure.

## 5. Detect dissent, verify claims, and reconcile

Only `mode: independent` voices enter convergence. Material dissent is a
different adoption grade, a different selected approach, or document bottom
lines that imply different reader actions (`proceed`, `revise-first`, or
`reject`) or disagree about a fatal risk. Wording, emphasis, confidence, or
detail with the same decision is concurrence.

The default is an independent round plus at most two reconcile exchanges.
A user pass/round limit overrides it; one pass means no reconciliation.
After initial material dissent, run at least one exchange before deciding
over it unless the user limited the run to one pass. If a necessary exchange
cannot run, disclose incomplete reconciliation.

1. Revalidate scope identity and reconsider all positions and their evidence.
2. Verify disputed project claims that could change the decision against
   allowed sources. Record `verified`, `contradicted`, or `unverifiable`
   with locations where available.
3. Send every surviving peer the identical complete evidence delta, full
   original subject, and all current surviving positions and reasoning
   (at most five succinct source-attributed evidence bullets per voice).
4. Revalidate fixed routes and dispatch fresh stateless peers. Reuse authorized
   recipients without asking again. Drop a failed voice from later rounds;
   do not pass off its older answer as participation in the current round.

Stop at the first matching outcome: `confident` (a reasoned decision after
weighing survivors), `no-movement` (all survivors held and the decision is
still uncertain), or `limit-reached` (the finite cap elapsed after initial
dissent and the decision is still uncertain). The latter two are stalemates.
Further rounds require approval unless the user already set a larger finite
cap. Recommend a specific extension only when you can name the unresolved
question, the new evidence or framing, and why it could change a position.

## 6. Decide and disclose

Lead with the grounded POV. After an affirmative summons, add a compact note:

- **Confident:** say whether voices aligned; if deciding over dissent, name
  the disagreement and why the conclusion prevailed. Credit peer agreement
  only for what was actually judged.
- **Stalemate:** state the current positions and movement, dropped voices'
  last states, and whether disagreement is an evidence gap or judgment
  difference. Recommend when the evidence warrants it; otherwise say
  "Either is viable" and explain the tradeoffs. At the cap, give a specific
  bounded extension and new evidence path, or recommend stopping.
- **Partial:** name surviving and dropped targets and the observed reasons.
  State each unmet required route, tier, or independence requirement as
  incomplete coverage even if other peers answered.
- **No survivor:** give the solo POV with "cross-model check unavailable or
  incomplete" and state which peers were attempted, or why none ran.

Identify peers by target and requested model. Add a serving caveat when the
receipt differs or no model was requested, and an independence caveat when
coverage or credibility depends on it. Never attribute a position to a
model that did not run. A skeptical critique can inform the decision once
without entering convergence; disclose whether it changed the POV. With no
panel request, omit the panel note. Apply `followup.md` for downstream
authority; the panel itself performs no project mutations.

## 7. Cleanup

On success, failure, interruption, or timeout, stop outstanding work where
native lifecycle tools permit it. After collecting and verifying the result
and keeping only the evidence needed for delivery, delete consumed payloads,
raw logs, receipts, and result files only inside this run's verified private
scratch. Do not remove files still needed by a running task or a requested
write-up. Report unresolved cleanup rather than interfering with unrelated
sessions or deleting outside the run root.
