# Cross-model POV panel

The panel obtains independent POVs and reconciles material disagreement. `ce-pov`
owns the decision; peers are cross-checks. The panel is read-only and
non-blocking: return a panel POV, a solo POV with an availability note, or the
ordinary blocked-on-missing-context result.

## 1. Resolve the subject and participants

Resolve conversational shorthand against the active conversation. Return
missing context to the caller when several possible subjects would materially
change the judgment and the context cannot distinguish them.

A panel request is an affirmative request to consult or reconcile peers from
any readable invocation channel, including a calling skill's arguments.
Declining one or recounting a past cross-check is not a request. `oracle` is
shorthand for the panel, not a keyword gate.

- **Named peers:** honor every exact target without an automatic cap. Named
  peers override `oracle` discovery. Run those that can be reached as requested
  and account for every unavailable named peer.
- **Bare `oracle`:** select up to two reachable targets known to be candidates
  for different-model coverage. Prefer conversation preference, local
  configuration, project conventions, then `codex → claude → grok → antigravity`
  (Gemini). Confirm actual independence from receipts after dispatch.
- **Explicit unnamed cross-check:** use the same selection rule without applying
  the correction-cost check below.
- **No explicit cross-check:** after forming your own POV, offer a panel only
  on eligible Tier 2/3 decisions when downstream work will build on the take
  before an error would show up, or it feeds a shared, public, security, or data
  commitment. Do not offer during a warm invocation or in a workflow return.
  Wait for acceptance before selecting and dispatching peers.

`Cursor` default/Auto and Composer run only when named or configured as a
preference. If the host family is not attestable, automatic selection cannot
establish a candidate for different-model coverage; report that limitation
rather than guessing. A same-model worker in a separate context can still be a
useful cross-check when the request permits, but cannot satisfy different-model
coverage.

When the subject is an already-formed position (including the user's or a prior
POV), include that position as the subject artifact. The peers answer the
underlying question independently and enter convergence. Withhold only fresh
host judgment formed about the artifact in response to the panel request.

## 2. Normalize scope and freeze repository identity

Resolve the absolute project cwd and JJ workspace root with `jj root` if there
is a workspace. Normalize scope once as a root relative to the project or
workspace, with optional ordered include/exclude patterns. The default scope
is the project root. Pass the identical scope plus the absolute workspace and
read roots to every peer; a narrower scope is binding. Peers inspect readable
subject files and evidence in the shared checkout. Inline only material not
available there and label conversation-only evidence by provenance.

Use a native read-only agent/tool restriction if supported. In all cases peers
may read and search only within scope and must not mutate the project or
escape scope through symlinks. Prompt restrictions and cwd are cooperative
unless the runtime actually enforces them; they are not a confidentiality
boundary. Respect any required access control and skip a route when the runtime
cannot enforce it.

Freeze one scope identity before dispatch. From the absolute workspace cwd,
capture all working-copy parent commit IDs (`jj log --no-graph -r 'parents(@)'
-T 'commit_id ++ "\n"'`). Pair them with a content digest for the normalized
read scope: a deterministic, sorted manifest of scoped relative paths,
file types, executable bits, contents and symlink targets without following
symlink escapes.
Include working-copy changes and new files even when JJ does not snapshot
them. Exclude VCS metadata and this run's scratch from both scope and digest.
A project without JJ uses the same scoped filesystem digest without parent IDs.
Include the identity in every payload. Revalidate before each reconcile dispatch
and final fold-in. If the identity changes or cannot be checked, do not fold stale
voices into the current project: restart all voices with a new identity within
the authorized budget or return an incomplete panel result.

Reuse the absolute private `$SCRATCH_DIR` from `references/grounding.md`.
Keep any payload copies, raw output, logs and normalized panel records there.
Use `umask 077` and mode `600` for files. If scratch is unavailable, keep
bounded results in context when possible; do not fall back to a system temp
path or truncate a peer payload.

## 3. Resolve and announce fixed OpenCode routes

Distinguish the **target** (what the user asked for), **native route** (OpenCode
provider and intermediaries), **requested model and variant** (including
inherited/default when no override was requested), and **served model** from
runtime evidence. Use `opencode.models` to resolve exact `provider/model` IDs
and supported variants before sending any project material. Discovery proves
availability in the catalog, not authorization, credentials, or what actually
served a response.

Honor explicit requests, active instructions, configured model pins and
recipient allowlists; discovery supplies defaults only. Preserve the
`CROSS_MODEL_PEERS` target allowlist when set, and honor
`CROSS_MODEL_MODEL_OVERRIDE` only for its matching
`CROSS_MODEL_MODEL_OVERRIDE_TARGET` when it is compatible with the requested
route. Report incompatible pins as unavailable. Check provider/intermediary
authorization for the actual native route separately. A fixed Grok-through-
Cursor route still requires `grok` plus `cursor` or the legacy `composer`
authorization when the allowlist is set; Cursor Auto requires `cursor`.
Legacy tokens do not by themselves grant an unexpected intermediary.
Do not override configured routes, model pins, or approval requirements.
Resolve each provider and intermediary before dispatch; if a retry would add
one unexpectedly, disclose it and ask before starting that new fixed route.

When the request is for a family rather than a particular harness, resolve the
native equivalent at the POV tier. Preferred mappings for defaults are
GPT Sol/high (`gpt-6.1-sol`), Claude Opus/high (`claude-opus-5-5`), Grok/xhigh
(`grok-4.7`), Gemini/high (`gemini-4-argon`, then `gemini-3.8-flash`), and,
when named or configured, Composer fast (`composer-2.5`). Choose a nearest
same-family, same-tier equivalent only when the preferred unpinned default is
observably unavailable or incompatible. Treat Gemini family shorthand as the
`antigravity` allowlist target and report the actual native route. A fixed
Cursor default/Auto, Grok via Cursor (high/fast), Antigravity, Pi, or any
explicitly named harness route is available only when OpenCode offers that
exact route natively.
Do not reinterpret a fixed route as a model-family request or replace an exact
model or configured pin. OpenCode default uses its native inherited model
unless an explicit model was requested.

Announce who will inspect the subject, the selected provider/route, and that the
work is read-only before dispatch. Keep the update concise. An explicit peer,
cross-check or `oracle` request authorizes the normal read-only consultation
subject to active user, project, and organization approval requirements.

## 4. Dispatch and collect through OpenCode

This skill explicitly requests native OpenCode subagent dispatch for every peer
selected under Section 1. That is sufficient when active policy permits user-
or skill-requested delegation. Delegation permission, per-agent model override
permission, and available nesting depth are separate. If overrides are denied
or unsupported, use the inherited model only for a route whose target, model,
recipient, and coverage requirements it satisfies. If a required different model
or fixed route cannot run, report the missing coverage. Do not use a secondary
harness, shell-launched agent, direct provider request, or altered settings to
bypass any restriction.

Build one canonical payload: framed question, subject shape, normalized read
scope, frozen identity, mode, source paths, and required conversational
material. Attach `references/agents/pov-peer.md` and the response contract in
`references/pov-schema.json`. Verify that each route can accept the complete
payload; never truncate it per provider.

- In the initial `independent` round, omit the host's frozen judgment and
  every other voice's conclusion. Include the actual subject and
  source-located facts, the user's decision-relevant goals and how strongly
  they hold them. Omit fresh host interpretations, risk rankings, advocacy,
  and recommended consequences. Present in-session authored options
  symmetrically and make clear the peer may reject the supplied options or
  framing. For a prior-opinion subject, preserve the artifact intact and
  withhold fresh host meta-judgment as in Section 1.
- In `skeptic` mode, include ce-pov's position as the object of critique.
  Fold in the attributed critique once and disclose whether it changed the
  POV. Skeptic responses do not enter convergence.
- Reconcile payloads deliberately include opinions and follow Section 5.

Launch one fresh native subagent per resolved peer with the explicit
provider/model and supported variant when required, or the allowed inherited
model. Use the absolute project or workspace cwd and have each peer read within
the narrower scope if set. Start all jobs before waiting when the tool supports
parallel calls; respect actual capacity without dropping named peers silently.
Keep native session/job IDs and use OpenCode results, status and cancellation
where exposed. Use the existing `CROSS_MODEL_MAX_PAYLOAD_CHARS` size gate when
set (default 200000 bytes), along with any lower hard route limit. Preserve the
`CROSS_MODEL_HARD_SECS` per-peer window (600 seconds by default) and
`CROSS_MODEL_RETRY_MIN_SECS` (60 seconds by default) for non-final retries.
Bound each round by the last launch plus that hard window and a 10-second
settlement grace, honoring a larger configured budget. Apply the
`CROSS_MODEL_IDLE_SECS` limit (180 seconds by default) only when the native
tool exposes a reliable liveness signal; delayed results alone do not show
idleness. Cancel pending owned tasks at the deadline through the native
interface when available; disregard late results. Never replace a healthy
running task or start duplicate waits.

Read responses only from the owned native task for the corresponding route and
round. Validate the required schema fields, nonempty position and reasoning,
mode, attributed evidence items, and movement (`initial` for the first round;
`moved` or `held` with reasoning for reconciliation). `final: true` is
required for fold-in; a settled Blocked verdict with its reason counts. A
schema-shaped non-final response gets one same-route fresh-context retry with a
final-answer requirement if enough time remains. Drop a repeated placeholder or
an unusable response with the observed reason.

Normalize accepted results: set `voice` to `peer-<target>`, then record
`cross_model_target`, `cross_model_harness` (`opencode`), `cross_model_route`,
`model_requested`, `model_actual`, `serving_family`, and
`independence_verified` from route resolution and trusted runtime receipts.
Use native session/message metadata only where it actually identifies the
serving model for that response; a model's self-report, a requested ID echoed
back, and a provider brand are not serving evidence. Otherwise record
`model_actual: unverified` and `serving_family: unknown`. Verify the host's
family independently from serving metadata. Set `independence_verified` only
when both families are attestable and different. Keep useful unverified results
where the request permits and disclose that coverage is incomplete when they
cannot meet it.

## 5. Detect dissent and reconcile

Only independent voices enter convergence. Material dissent means a different
adoption grade or selected approach, or document bottom lines implying
different reader actions (`proceed`, `revise-first`, `reject`) or disagreeing
whether a risk is fatal. Wording, emphasis, confidence and supporting detail
with the same decision are concurrence.

The default cap is the initial round plus at most two reconcile exchanges.
Honor the user's explicit limit: one pass means no reconciliation, and an
explicit larger limit replaces the default. When initial independent voices
materially dissent, run at least one exchange before stopping unless the user
limited the run to one pass or there is no authorized usable dissenter left.

For each exchange:

1. Revalidate scope identity. Restart or return incomplete on change.
2. Have ce-pov reconsider every current position and its evidence.
3. Verify disputed claims capable of changing the decision within scope.
   Record `verified`, `contradicted`, or `unverifiable`, with source locations
   where available.
4. Send every survivor one identical, complete evidence delta plus the
   original subject and each survivor's current position, reasoning, and up
   to five succinct source-attributed evidence bullets.
5. Revalidate the fixed routes and dispatch a fresh stateless round. Drop a
   failed voice from later rounds; do not treat its older position as current.

After fold-in stop on the first matching condition:

- `confident`: ce-pov has a reasoned decision after weighing all survivors.
- `no-movement`: all survivors held and ce-pov is still not confident.
- `limit-reached`: the authorized finite limit was reached after dissent and
  ce-pov is still not confident.

Convergence is reasoned confidence, not a vote. The last two conditions are a
stalemate. At a cap, recommend a specific finite extension only if you can
name the unresolved decision-relevant question, the evidence or framing to add,
and why that could change a position. Otherwise recommend stopping. A further
extension needs user authorization unless covered by the original limit.

## 6. Decide and disclose

Lead with ce-pov's position in the subject's shape, followed by a compact
panel note:

- **Confident:** describe alignment or name the dissent and why the decision
  prevailed. Attribute agreement only to questions the peers judged and label
  any recommendation added afterward as your own.
- **Stalemate:** give ce-pov's position, each survivor's position and movement,
  every dropped voice's last state, and whether the disagreement is an
  evidence gap or a difference in judgment. Say “Either is viable” with the
  tradeoffs when neither prevails. At a cap include the further-rounds
  recommendation.
- **Partial:** name every surviving and missing target and the observed
  failure or incomplete coverage. Do not claim verified cross-model
  corroboration from a same-model or unattested run.
- **No survivor:** give the solo POV and say the cross-model check is
  unavailable or incomplete. After any affirmative panel request say who ran
  or why no one did, even if the branch never launched. Without a request,
  the solo result has no panel note.

Identify a voice by target and requested model. Add the serving caveat when
the receipt disagrees, the request used a default, or independence affects
credibility. Retain receipts in the panel record through delivery. Never
attribute an opinion to a peer that did not run.

The panel never mutates the project. Follow `SKILL.md` Phase 4 and
`references/followup.md` for any authorized downstream action: the original
request explicitly authorized the named action, the result is non-stalemated,
the action stays in inherited scope, and it is non-destructive and otherwise
authorized. A calling workflow owns continuation.

## 7. Degrade and recover within the fixed route

Use native diagnostics to distinguish a pre-launch argument error, missing
tool, delegation or override denial, nesting-depth or capacity limit, model
rejection, quota or authentication failure, timeout, and invalid or non-final
output. Correct a recoverable pre-launch argument once after confirming no
task started. Wait for native capacity within the deadline when appropriate.
Do not retry a known policy denial or depth failure. If a provider specifically
rejects an unpinned default model, try the nearest supported same-family,
same-tier substitute once within the same authorized route and budget; name
the rejected model. Report authentication as an account issue only if native
provider evidence establishes it.

For unexpected native infrastructure failures, retry the same dispatch only
when there is a new, plausible correction. Hold target, scope, recipients,
and independence rules fixed. Stop on repeated failure or exhausted budget.
A failed peer does not block surviving peers or an ordinary solo POV. Inline
reasoning remains ce-pov's own judgment and is never a peer substitute.

## 8. Clean up panel scratch

After collecting or stopping owned tasks, remove consumed panel payloads,
logs, and result files on success, failure, timeout, or interruption. Verify
that each path belongs to this run under its private scratch directory and do
not follow symlinks. Preserve any requested deliverable and files owned by
other runs. Never remove a checkout or workspace as panel cleanup.
