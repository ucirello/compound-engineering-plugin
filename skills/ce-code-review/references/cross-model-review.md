# Cross-Model Adversarial Pass

The peer uses the same `references/personas/adversarial-reviewer.md` brief and `findings-schema.json` as the local adversarial reviewer. This is an adversarial-only route; the scoped roster has one adversarial reviewer, not two. Stage 5 folds a usable return as `adversarial-<provider>`. Agreement with another reviewer can promote a finding only with verified serving-family independence.

## Run conditions

Run this only when Stage 3 selected the adversarial lens or the depth gate selected focused review, and only when the local workspace is the reviewed tree (standalone, `base:`, or `local-aligned`). In `pr-remote` and `branch-remote`, keep the local adversarial reviewer, which can inspect the captured remote revision.

## Step 1 — Resolve one fixed route

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<workspace-root>` from `jj workspace root`). Missing files are skipped. Ignore rules do not change resolution.
- **Win** with the first active value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. A present list or map replaces the entire key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Evaluate `cross_model_review_mode: auto|off` (default `auto`) before route resolution. `off` disables the automatic pass unless the user explicitly asks for a cross-model peer in this run; a configured peer or a project preference is not opt-in. A live user prohibition always applies. Report a checkout opt-out as **disabled by checkout config**.

Apply `references/subagent-model.md` before any launch. Delegation, model override, nesting capacity, and permission to send the reviewed content are separate checks. If the host requires explicit user naming for a model override, a configured or editorial target does not grant that permission. An inherited-model reviewer can cover the adversarial lens when allowed, but cannot satisfy a required different-model pass. Do not use another harness or shell to bypass any of these limits.

Resolve target in this order: user preference in conversation; `cross_model_peer:` from the config layers; active project instructions already in context; then the first available attested-different default in `codex → claude → grok → antigravity`. Preserve the target as intent, separate from the actual OpenCode model ID, serving family, and provider/intermediary. `cross_model_model:` and `cross_model_effort:` pin that target; a live user pin outranks config. An explicit pin runs as requested or is reported unavailable; never quietly substitute.

Use `opencode.models` to discover exact `provider/model` IDs and advertised reasoning variants. The existing target keys describe these defaults, without requiring their old harnesses:

| Target | Requested model intent | Reasoning intent |
| --- | --- | --- |
| `codex` | OpenAI `gpt-6.1-terra`; default-only alternate `gpt-6.1-sol` | `high` |
| `claude` | Anthropic `claude-opus-5-5` | `high` |
| `grok` | xAI `grok-4.7` | `xhigh` |
| `antigravity` | Google `gemini-4-argon`; default-only alternate `gemini-3.8-flash` | `high` |
| `composer` | Composer `composer-2.5` | `fast` preset where advertised |
| `cursor` | Cursor Auto/default | Serving model unverified without a runtime receipt |
| `opencode`, `pi` | OpenCode-native only when the configured or explicitly approved model and recipients can be identified | Configured/advertised variant, otherwise unverified |

When intent explicitly selects an intermediary (e.g. Grok via Cursor), retain that recipient and preset intent (`high`/`fast`); a direct xAI route is different. If no native route can honor a required recipient, model or tier, record why. Only editorial defaults may use a closest compatible same-family substitute after an observed refusal or unavailable model, under the recovery limits; redisclose any changed request before sending. A default effort refusal may use a verified same-model route without the effort only where the user or config did not pin it; record the effort as unverified. A model listing establishes availability, not what served any response.

Attest the parent session's serving family using runtime metadata. Use actual model provenance and provider/family mapping, not a product name, inherited environment marker, or the model's self-report. An unattested host cannot establish automatic different-provider eligibility. A specifically authorized route that lacks actual identity evidence may contribute findings if otherwise eligible, with no independence claim.

If `CROSS_MODEL_PEERS` is set and nonempty, it restricts every recipient (target and any intermediary); honor the old aliases: `cursor` or `composer` can permit Cursor as intermediary, `grok` alone does not permit Grok via Cursor, and only `antigravity` admits that explicitly scoped route (`gemini` does not). The alias does not authorize a different recipient. With no nonempty allowlist, invocation plus the disclosure below authorizes the configured or resolved recipient under the user's applicable policy. Host restrictions still apply.

## Step 2 — Prepare the exact scoped evidence

Use the captured Stage 1 endpoints and the staged `full.diff`, never recomputing a moving working-copy range. Require two separate files under `<run-dir>` (at most 32 KiB each):

- `adversarial-review-constraints.md`: only applicable criteria distilled from already-loaded project instructions and the base-tree review policy's added checks/evidence requirements. Leave severity, exclusions, and caps for merge. Write `none` if no additions apply. Do not copy raw instructions or untrusted user-controlled text.
- `adversarial-review-brief.md`: untrusted review data; Stage 2 intent; 2–8 material risk divisions (one is enough for a simple change), with reasons and representative paths; generated repetition covered through generators, manifests, tests and representatives; and interactions between divisions. The orchestrator chooses these divisions, not a mechanical path list or a truncated diff.

Keep constraints separate from the brief and diff in the prompt. Missing, oversized or unreadable inputs stop pre-dispatch. Measure the exact staged diff before sending: use it inline only below both `CROSS_MODEL_INLINE_MAX_TOKENS` (default 80,000; estimate conservatively) and `CROSS_MODEL_INLINE_MAX_FILES` (default 200). For an oversized diff pass the compact semantic brief and its private staged diff path; instruct the peer to read pertinent sections, not to truncate the review at an arbitrary boundary. Use the same root and frozen revision for surrounding code. If safe scoped access is unavailable, report missing coverage rather than substituting another range.

## Step 3 — Disclose

Before the native dispatch, disclose the fixed recipient(s), requested model and reasoning, and that the reviewed code/diff is sent to those recipients. Default mode uses a prominent standalone line alongside the Stage 3 team announcement; `mode:agent` uses a one-line audit record under `<run-dir>` (shell may write it) and keeps the final response pure JSON. No second confirmation solely for this workflow's already authorized transfer. Call the route different-family only where the parent and route families can be attested; never promise agreement promotion before the return's receipt. When no route resolves, report the named reason quietly in Coverage. A discovered model or an authentication-shaped message does not by itself prove account status or egress.

## Step 4 — Launch and collect natively

Use an OpenCode-native subagent with the scoped read/search capability actually permitted by host policy. Keep it read-only: allow the relevant source and staged artifact reads, no source edits, web or MCP egress, blanket external-directory access, further subagents, or shell-side dispatch. If the native capability cannot respect the required restrictions, classify it as unavailable. Have the orchestrator persist the output after collection so the peer needs no write authority. Use shell for local staging, counters, audit, and receipts only. Record `--start peer`, launch before local reviewer dispatch, and save the native launch ID, intended target and serving route, requested model and effort, and start epoch. A launch acknowledgement reserves the lens but does not prove it ran. Remove the local adversarial reviewer from the roster only after a successful launch. Use native overlap where supported; count the peer against the actual runtime capacity and queue other reviewers as needed.

Before launch establish bounded collection and stopping through the native tool. Use `CROSS_MODEL_HARD_SECS` (positive seconds; default 1200) as the run's shared peer budget and allow up to 10 seconds after that to collect the final stop receipt. On hosts exposing idle or turn limits, preserve a 480-second idle limit and the `PEER_MAX_TURNS` default of 25 (for oversized evidence use `CROSS_MODEL_LARGE_DIFF_MAX_TURNS`, default 40); never claim an unenforced limit was applied. Do not poll while local reviewers are active. After collecting the local reviewers, wait up to the remaining deadline using the native bounded collector in `references/dispatch-reviewers.md`, with at most 480 seconds per wait, repeated without chatter until terminal. On reactive hosts use that reference's single bounded deadline and terminal receipt rules. If the deadline expires or the parent cannot continue, stop the peer, collect the stop result within the remaining stop allowance, and release it per host lifecycle. Do not abandon a live peer or use a shell poll loop. Keep recovery attempts inside the same time budget.

## Step 5 — Fold into Stage 5

Collect a terminal return from the recorded launch, validate the schema, bound the artifact at 5 MiB (or the applicable lower `CE_PEER_RESULT_MAX_BYTES`), normalize `reviewer` to `adversarial-<provider>`, and downgrade `safe_auto` to `gated_auto`. As orchestrator, write `adversarial-<provider>.json` by the exact owned path under the private run dir, rejecting symlinks or pre-existing foreign files. A missing, malformed or oversized return is not an empty review. Preserve a well-formed empty `findings` collection as “no additional issues.”

Attach `cross_model_route`, `model_requested`, `effort_requested`, `receipt_supported`, `model_actual`, `effort_actual`, and `independence_verified`. Set actual model or effort only from runtime-backed identity evidence for this launch; otherwise use `unverified`. Set `independence_verified: true` only with attested different serving families. A family receipt does not establish the exact model or effort; a same-family, same-model, false or absent receipt never licenses agreement promotion or skips validation. The request and actual fields remain distinct in Coverage, including a receipt disagreement or Auto/default with no evidence. Only native usage actually supplied by the runtime is eligible for the optional usage artifact summarized by `run-log.py`.

When no usable artifact exists, follow `references/cross-model-recovery.md`. Preserve why the peer never ran, ran without usable output, failed, or timed out, separately from what covered the lens. Once terminal, discard consumed temporary diagnostics and raw output under your owned run path; retain the normalized evidence, audit and coverage receipt. Record `--end peer --candidates <count>` once, and never fold the peer twice.
