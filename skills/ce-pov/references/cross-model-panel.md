# Cross-Model POV Panel

The panel is a read-only cross-check, not a vote or a substitute for ce-pov's
own judgment. An unavailable panel does not block delivery of the solo POV.

## 1. Resolve the subject and participants

Resolve conversational shorthand to one unambiguous subject or return the missing
context. An affirmative request to consult or reconcile peers, including `oracle`
or an explicit cross-check, enters the panel. A mention, past cross-check, or
decline is not a request. Read both the user wording and the calling skill's
arguments; a paraphrase in one channel does not erase a request in the other.

- **Named peers:** resolve every exact target, uncapped, overriding automatic
  discovery. Report unavailable targets rather than silently dropping them.
- **Bare `oracle`:** choose up to two reachable, different-family candidates,
  using conversation preference, active local configuration, project conventions,
  then the default preference `codex -> claude -> grok -> antigravity`. Verify
  actual independence on return; do not infer it from the candidate list.
- **Explicit unnamed cross-check:** skip the correction-cost check and resolve
  available peers. Cursor default and Composer are never automatic unless
  configured as preferences.
- **No request:** after forming a solo POV, offer only if meaningful downstream
  work would build on it before an error surfaced, or it informs a shared,
  public, security, or data commitment. Adoption Tier 1 and warm invocations
  never get proactive offers. Do not dispatch merely because an offer qualifies.

If an already-formed user or host position is the subject, send that position
as the artifact intact. Peers still form their own answer to the underlying
question. Only fresh host meta-judgment about that artifact waits for reconciliation.

## 2. Freeze scope and evidence identity

Resolve the absolute JJ workspace root (or local project root without JJ).
Normalize one workspace-relative read root plus ordered include/exclude rules.
The default is the project root; narrower scope is binding. Pass the exact
same scope to all peers. Point to readable artifacts rather than copying files
into the prompt; inline only conversation-only or otherwise unavailable material.

Use an available native read-only reviewer with the necessary file-read tools
and enforce the approved scope and write denial through tool controls when
available. Require peers to read only allowed paths, never mutate the project,
and never inspect outside scope. Prompt restrictions and working directories
are cooperative, not confidentiality controls. Do not dispatch when the
required isolation or recipient restrictions cannot be met.

From the absolute workspace root, capture the immutable [JJ commit ID](https://docs.jj-vcs.dev/latest/cli-reference/#jj-log) for the
committed baseline (`jj log --no-graph -r '@-' -T 'commit_id ++ "\n"'`,
retaining every parent when relevant), plus a deterministic content digest of
the scoped working tree including dirty and untracked evidence. Local file
processing may hash sorted relative paths, file types, bytes and symlink targets
without following links outside scope. Exclude run scratch and repository
metadata. In a non-JJ project use the scoped content digest alone. If an
identity cannot be established, the panel is incomplete. Include it in every
payload; recheck before reconciliation and final fold-in. If it changed, restart
all voices on the new identity or return incomplete; never fold stale voices in.

Use Phase 1's private workspace-local `.tmp` run directory for any payload,
receipt, or result files. Create new private files with `umask 077` and enforce
mode `0600`. Read back only expected artifacts owned by this run, within its
validated directory, not symlinks or peer-supplied arbitrary paths.

## 3. Resolve an authorized native route

This skill explicitly requests OpenCode-native subagents for authorized panel
reviews. Check these three constraints separately:

1. **Delegation:** a host rule permitting user- or skill-requested delegation
   allows this dispatch without a second approval. A higher-priority
   prohibition, permission denial, or missing native subagent tool still blocks
   it. Never retry a denial or use shell or another harness to bypass it.
2. **Model selection:** use `opencode.models` to discover accessible exact
   provider/model IDs and variants without sending project content. Active
   `.rocketclaw/config.yaml`, `.rocketclaw/config.local.yaml`, and project instructions supply the
   desired models, tiers, and recipient policy. Discovery does not grant
   override permission. If the host requires an explicit user model request
   for the optional `model` argument, a skill, configured tier, or bare
   `oracle` is not that request. Omit the argument for suitable inherited-model
   review (for example an explicitly requested skeptic not bound to a model);
   report any unmet fixed-route or different-model requirement.
3. **Nesting:** verify effective depth using OpenCode's configuration discovery
   (`opencode debug paths` or `opencode debug paths config`), inspecting the
   global `opencode.json(c)` and higher-precedence sources for effective
   `experimental.subagent_depth` (deep delegation requires at least `3`).
   Package-local configuration is not automatically merged into the consuming
   project. Check current nesting and actual tool errors; distinguish exhausted
   depth, temporary capacity, missing tool, permission denial, and a rejected
   model argument. Do not change config or bypass depth. A parent coordinator
   may dispatch only if the caller contract allows it, preserving scope,
   recipients, and the clean brief; inline work is solo, never a peer substitute.

Keep target, fixed native route, provider/intermediaries, requested model and
tier, and served model separate. Preserve exact user or configured pins; never
reinterpret a harness-specific named route as an OpenCode model alias (e.g.
Cursor default/Auto is not Composer; Grok through Cursor is not native Grok).
If an exact route needs a different harness, report it unavailable. For model
family preferences rather than fixed harness targets, discover the native
equivalents. Preserve editorial intent: Sol (`gpt-6.1-sol`) and Opus
(`claude-opus-5-5`) high, Grok (`grok-4.7`) xhigh, and Gemini
(`gemini-4-argon`) high with the existing editorial `gemini-3.8-flash` fallback
only where an authorized native mapping meets the intended target and tier.
An unpinned stale editorial default may be replaced only by a discovered
equivalent in the same target, family, and tier. Never swap a named model.

Before dispatch, verify that actual providers and intermediaries are permitted
and that each route can accept the complete canonical payload. An explicit
panel request authorizes ordinary read-only consultation, not a new unexpected
recipient or an exception to external-consultation policy. Ask only when a
recipient/intermediary changes unexpectedly or an active instruction separately
requires approval. Announce the selected peers and read-only consultation in
plain language before sending the brief. Do not imply stronger isolation than
the runtime provides.

## 4. Dispatch, collect, and record

Build a single complete payload: framed question, subject shape, approved scope,
frozen evidence identity, mode, subject paths and required conversation-only
material labeled as such. Include the user's decision-relevant needs and
source-located evidence; it is valid to reject every option or the framing.
Do not include a curated project summary, advocated conclusions, risk rankings
or evaluative labels in an independent initial round. Keep options symmetric.
Do not withhold the subject itself, including a prior opinion when it is the
artifact under review. Skeptic mode instead receives ce-pov's actual position.

Launch a fresh authorized native subagent per resolved peer with
`agents/pov-peer.md` and `pov-schema.json` from this reference's directory.
Use a clean context: if the native tool exposes prior judgments or other voices
to an independent reviewer, that route cannot satisfy independence. Start the
eligible jobs together before waiting. Use native job status, waiting and
cancellation, not a shell dispatcher. Record every attempted peer and terminal
state. Do not truncate the canonical payload for a single provider.

Keep dispatch and recovery within a finite per-round deadline, allowing up to
600 seconds for a normal peer by default, with any authorized longer budget
set before dispatch. Use native status to distinguish active from failed work;
do not relaunch active jobs. Correct a recoverable pre-launch argument or
infrastructure failure once, after verifying no agent started. Keep the same
scope, route, and clean brief; a model-argument rejection permits inheritance
only when the inherited route can actually satisfy the review contract. For
temporary capacity, wait within the deadline. For an observed refusal of an
unpinned editorial default, one same-route, same-family and same-tier
replacement is allowed if discovery supports it and recipients do not change.
Never retry a denial, depth limit, repeated failure, or explicit pin on a
different model. Report quota, authentication, timeout, or routing errors only
as supported by the native result; do not infer an account logout from a
sandbox or generic failure.

Accept exactly one schema-shaped verdict with non-empty position and reasoning,
the expected mode, and `movement: initial` on first response or `moved`/`held`
with an explanation on reconciliation. A settled `Blocked` answer counts if
`final: true`. Retry `final: false` once on the same route and brief with a
final-answer requirement, within the original deadline; otherwise drop it.
Completion alone is not proof of a usable verdict.

Attach parent-owned receipts from trusted native session or task metadata:
target, actual route, requested model/tier (or inherited), actual model and
family, and `independence_verified`. Do not trust model self-identification,
the launch request, or provider name alone as serving evidence. Missing actual
identity is `unverified`. Verify the host's serving family the same way. Set
`independence_verified` only when the first-round brief was clean and the
receipt confirms a serving family distinct from the host's. Record actual
model or tier mismatches; a mismatch cannot fulfill an exact requested pin.
Independent reasoning in a separate clean session on the same model is not
cross-model corroboration. If a different family is required, same-family or
unverified responses leave coverage incomplete; they may be labeled as
supplemental observations but never counted toward verified convergence.

## 5. Verify claims and reconcile

Only qualified `independent` voices enter convergence. Material dissent is a
different adoption grade or option, different document actions (`proceed`,
`revise-first`, `reject`), or disagreement about a fatal risk, not a difference
in wording, confidence, or supporting detail.

Default to the initial round plus at most two reconciliation exchanges. Respect
explicit user limits; one pass means no reconciliation. On each exchange:

1. Revalidate the evidence identity; restart or return incomplete on change.
2. Reconsider each position. Verify only disputed claims that could change the
   decision, marking them `verified`, `contradicted`, or `unverifiable`, with
   sources where available.
3. Give every survivor the same full original subject and evidence delta, with
   all current positions and up to five source-attributed evidence bullets per
   voice. Re-resolve the same fixed routes and launch fresh stateless native
   reviewers. Drop failed voices rather than reusing a stale response.

Material initial dissent requires at least one exchange unless the user limited
the run to one pass. If that exchange is unavailable, report incomplete
reconciliation, not reasoned convergence. Stop on the first applicable outcome:
`confident` after weighing the evidence and survivors; `no-movement` when all
held and ce-pov remains unconvinced; or `limit-reached` when the finite cap
completed after dissent without confidence. The latter two are stalemate.
Another bounded exchange is worth suggesting only with an unresolved
decision-relevant question and new evidence that could move a position.
Extensions require approval unless covered by the user's prior finite limit.

## 6. Disclose and clean up

Lead with ce-pov's decision in the active subject shape. For any panel request
say which peers ran, or that none ran and the observed reason. Report aligned
or dissenting positions, why the judgment prevailed, and any recommendations
added after peer review as ce-pov's own. On stalemate give each survivor's
position and movement, dropped voices' last states and whether the gap concerns
evidence or judgment; if at the cap, state whether more rounds are worthwhile.
On partial coverage name the failed or unverified checks and why they did not
count. With no qualified survivor, deliver the solo POV and say the cross-model
check was unavailable or incomplete. A skeptic critique may affect the POV but
does not enter convergence; say whether it changed the decision. No request
means no panel note.

Keep the panel note decision-relevant, including any material serving mismatch
or independence caveat. Never attribute a position to a model that did not run.
Stop or reap active native jobs before removing their private working files;
on success, failure, timeout, or interruption, remove consumed panel artifacts
only under this run's validated scratch directory after collecting necessary
receipt information. Retain requested deliverables; never delete outside the
run. The panel authorizes no downstream mutation. Continue only if the original
prompt explicitly authorized the named action, the result is not stalemated,
the action stays in inherited scope, and it is non-destructive and otherwise
authorized. Apply Phase 4 and `references/followup.md`; a calling workflow
retains ownership of continuation.
