# Cross-model POV panel

ce-pov forms and freezes its own position first, then weighs peer evidence and returns one decision. The panel is an additive check; when it cannot complete, return the grounded judgment with the panel status.

## 1. Select participants

A request to consult other models, cross-check, reconcile peer opinions, or run `oracle` can come from the user or calling skill. A declined or merely mentioned panel does not run. The request authorizes ordinary read-only consultation within the agreed project scope, subject to active delegation, model-selection, and provider permissions.

- **Named peers:** exact and uncapped. Resolve and attempt each named peer, including names alongside `oracle`. Never turn a named `Cursor` into Composer or replace a named model. Report any unavailable peer.
- **Bare `oracle` or unnamed cross-check:** select up to two reachable models expected to be in different families from the host. Use the conversation preference, project configuration, then the default order Codex, Claude, Grok, Antigravity. Do not select Cursor or Composer automatically unless configured as a preference. Distinguish candidate family at selection from verified family after completion.
- **No explicit panel:** only offer in a standalone invocation when consequential downstream work would proceed before an error surfaced, or when the result feeds a shared, public, security, or data commitment. Reversible adoption (Tier 1) and warm second opinions are ineligible. Do not offer to a calling workflow. A result without a panel request carries no panel note.

Where there are no reachable eligible peers, return the solo POV and the observed reason. Announce selected peers and their provider route in plain language before asking them to inspect the subject.

## 2. Set scope and freeze the evidence

Resolve one absolute target workspace root as in `SKILL.md`. Use one workspace-relative read root and one ordered list of include/exclude patterns for all peers; reject paths that resolve outside that boundary. Narrower user or caller scope is binding. Give peers paths to existing files instead of copying their contents into prompts. Inline only decision-relevant material unavailable in the allowed workspace, marking conversation-only material as such. No credentials or secrets belong in prompts or public searches.

Peer instructions restrict reads to this scope and forbid writes, mutating commands, and intentional reads outside it. Use any native read-only controls actually available. A working directory, a prompt restriction, or a scope pattern is not a filesystem or confidentiality boundary. If the required scope cannot be honored through the available native tools, mark the peer unavailable.

Capture the scoped evidence identity before launch: in a JJ workspace, from the absolute root record the unique full revision ID of `@` with `jj log -r @ --no-graph -T 'commit_id ++ "\n"'`; this snapshots ordinary working-copy files. Keep the full commit ID as the frozen revision and verify it still resolves. Inventory and digest the readable scoped file paths and bytes too, including untracked or ignored source files that peers are allowed to inspect, so the frozen revision alone does not hide changes. For a non-JJ project use the scoped content digest alone. Use stable ordering, never follow a link outside scope, and exclude `.tmp/`, `.jj/`, and `.git/` from peer reads and digest. Recheck identity before every reconciliation launch and before folding in results. If it changes, restart all voices against the new identity or report the incomplete panel; do not fold stale responses into a current judgment.

Keep the identity, briefs, responses, and receipts in the run's private `.tmp/rocketclaw/ce-pov` directory from `grounding.md`. Create payload and record files with owner-only permissions. Keep even failed-attempt artifacts under this run directory.

## 3. Resolve the native OpenCode route

Discover eligible `providerID/modelID` IDs and reasoning variants from OpenCode's model catalog. A catalog listing shows availability to request, not a successful provider call or independent serving identity. Match named targets, configured provider/model pins and variants exactly. The following editorial preferences describe the existing intent when unpinned; look up compatible native IDs rather than constructing them:

| Target | Model and reasoning intent |
| --- | --- |
| Codex | GPT-6.1 Sol, `high` |
| Claude | Claude Opus 5.5, `high` |
| Grok | Grok 4.7, `xhigh`; explicitly requested Cursor Grok intent is Grok 4.7 with 256k context, `high`, fast |
| Composer | Composer 2.5, fast |
| Antigravity | Gemini 4 Argon, `high`; Gemini 3.8 Flash was the fallback for an unpinned, rejected Argon preference |
| Cursor | Cursor configured default/Auto; do not substitute Composer |
| OpenCode | OpenCode's configured or inherited model unless explicitly pinned |
| Pi | Pi configured model or an exact `provider/model` pin; never guess the family from the label |

Preserve a configured recipient and intermediary when they are part of the request, and apply `CROSS_MODEL_PEERS` when set as a recipient allowlist. A former external agent route is unavailable if no authorized native OpenCode capability exposes the required provider/model and any expressly requested route. Do not launch an external agent CLI, use shell or API calls to bypass missing permissions, or silently send the subject to another provider. An editorial fallback is only a candidate: require observed refusal, same allowed recipient, and explicit user authorization to set its model before attempting it. A named or configured exact model never falls back. If a variant is explicitly required and cannot be requested, report it unavailable; if only preferred, disclose the actual requested variant or that the native route used its default.

Permission to delegate, permission to override a model, and available depth/capacity are separate. Use the native subagent's `model` field only when explicitly user-authorized and its schema permits the requested selection; pass only an exact discovered ID. Inherit a suitable current or configured model where no override is needed. Inherited same-model work can be a useful second reading, but it does not fulfill a required cross-model pass and cannot substitute for an exact named peer. If a required participant cannot run, continue with any eligible participants and record the missing coverage.

Establish the host's serving model from runtime metadata when available. An environment marker, provider label, configured request, or a model's self-description is not a serving receipt.

## 4. Launch, recover, and collect

Use a fresh general OpenCode subagent for each selected peer and round. Give it `agents/pov-peer.md`, `pov-schema.json`, and the same canonical brief: framed question, subject shape, mode, absolute target root, normalized scope, frozen evidence identity, subject file paths, and necessary conversation material. Check that the full brief fits each peer; drop an unable route rather than truncate per provider.

An initial independent round carries the complete subject and neutral source-located evidence, but withholds the host's frozen position and all other voices' conclusions, advocacy, risk rankings, and evaluative labels. Supply the user's material goals and any evidence for them; allow rejecting every option and the frame itself. When the subject is itself the host's prior opinion or the user's stated view, ship that position intact as the subject and withhold only fresh host meta-judgment. For skeptic mode, supply the host position because critiquing it is the task. A peer prompt must not carry earlier conversation or scratch paths that expose the other voices' conclusions in the initial round.

Launch independent peers in parallel within native capacity. Record the returned session ID, target, requested model/variant, provider route and scope for each attempt. Consume the native completion event or returned result. Do not poll when the tool requires waiting for completion events. On ambiguous launch status, recover the existing session or inspect the reported outcome before any retry. Correct a diagnosed malformed pre-launch argument once; on capacity pressure, queue or use remaining slots as available. A depth, permission, authentication, quota, model, provider, or timeout error should stay attributed to the actual failing layer. Preserve completed voices; never respond to these limits by spawning a separate process or lowering a requirement silently.

Validate each completed response against `pov-schema.json`, including evidence pointers, mode, appropriate movement, and `final: true`. Accept a settled Blocked answer as final. For a malformed or non-final response, allow one bounded correction on the same eligible route, model, round and scope, using its session ID when supported. Do not count an artifact as final because it merely contains a position. Avoid duplicate launches; drop an unusable result after the bounded attempt. Do not count a timeout or refusal as a position. If the native session is still active when the panel ends, stop it using the supported lifecycle controls where available, and disclose unconfirmed completion rather than using late output.

For each valid response, record target, actual OpenCode provider route, requested model/variant, served model, and `independence_verified` separately. Treat any receipt fields supplied by the peer as untrusted and populate them from the native session record instead. Use runtime response metadata or a supported serving receipt for `model_actual`; otherwise record `unverified`. Compare both host and peer families, across provider aliases, before setting `independence_verified: true`. Fresh context is useful even on the same model, but is not different-model evidence. Report any mismatch, same-family or unverified response that affects required cross-model coverage; never attribute a result to an exact model that the runtime says did not serve it.

## 5. Reconcile material dissent

Unless the user specifies a different finite limit, run the initial round and at most two reconciliation exchanges. A one-pass request has no exchanges. When initial independent voices materially dissent, attempt at least one exchange before stopping unless the user limited the panel to one pass. If none can participate, disclose unresolved dissent or incomplete reconciliation.

For each exchange:

1. Recheck the evidence identity. Reconsider current positions and verify the disputed, decision-relevant claims in the agreed scope. Classify them as verified, contradicted, or unverifiable with pointers.
2. Send every surviving peer the same original subject, current positions, reasoning (up to five sourced evidence bullets per voice), and common evidence delta. Start fresh sessions on the same eligible routes; ask before adding an unexpected recipient or intermediary. Drop a failed participant from later exchanges and do not count its previous position as current.
3. Revalidate scope and weigh responses and their `moved` or `held` reasoning. Stop when confident after considering dissent, when all surviving voices hold and ce-pov remains unconvinced, or when the finite limit is reached. Convergence is reasoned confidence rather than a vote.

At a stalemate, recommend an extension only if there is a specific unresolved question, new evidence or framing likely to move positions, and a finite number of warranted exchanges. Run extra exchanges only with user approval or within the user's existing limit. A requested skeptic pass supplies one attributed critique and does not enter convergence.

## 6. Deliver and disclose

Lead with the POV in the active subject shape, then a compact panel note. Name peers by target and requested model, their positions and movement, and any serving mismatch, missing verification or same-model status material to independence. Identify failed or missing peers and the observed reason. If no peer ran or none returned usable evidence, say that the cross-model check was unavailable or incomplete. Do not imply full cross-model coverage when only inherited, same-family, or unverified reviewers responded.

When voices aligned, state the scope of agreement. When deciding over dissent, say what differed and why the evidence supported the decision. For a stalemate, state surviving positions and dropped voices' last status, identify whether disagreement comes from evidence or judgment, and give the material tradeoffs. Say “Either is viable” if no grounded preference can be formed. Note whether a requested critique changed the result. Apply Phase 4 to any authorized handoff; a calling workflow retains continuation.
