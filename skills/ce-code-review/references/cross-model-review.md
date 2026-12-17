# Cross-model adversarial pass

When Stage 3 selected adversarial, or the depth gate requires a focused independent read, use the adversarial persona through OpenCode's native subagent tool. A usable peer artifact substitutes for the ordinary adversarial dispatch; never issue both together. Use the same captured diff, `references/personas/adversarial-reviewer.md`, and `findings-schema.json`. The fixed route is one verified OpenCode provider/model (plus variant where supported).

## Step 1 — Resolve the route

Use the local tree only in standalone, `base:`, or `local-aligned` scope; in remote scope retain the ordinary adversarial lane with exact remote evidence. Read ordinary settings from `<workspace-root>/.rocketclaw/config.local.yaml`, then `config.yaml`, skipping missing keys, empty scalars and invalid values. A present list/map replaces the whole key; `docs_root` is shared-file only.

- An explicit restriction on external review wins. `cross_model_review_mode: off` disables automatic dispatch, unless the user explicitly asks for a cross-model pass in this run. Default is `auto`. A configured peer by itself is not an opt-in.
- Apply a live target preference, then `cross_model_peer`, then active project instructions, then the first configured and available model of an attestably different family in the default order: OpenAI/Codex, Anthropic/Claude, xAI/Grok, Google/Gemini. Keep provider, intermediary and model family distinct; use the host's model catalog and exact installed provider/model IDs. `codex`, `claude`, `grok`, and `antigravity` name their respective families; `cursor`, `composer`, `opencode`, and `pi` are explicit targets only. If a named intermediary is required and unavailable through OpenCode, report the lane unavailable rather than choosing a different recipient. An unknown host serving family cannot qualify for automatic cross-model review.
- A live model/effort choice outranks `cross_model_model` / `cross_model_effort`. Resolve the requested target's own model and effort exactly. Where no model is pinned, prefer the editorial tier: GPT‑6.1 Terra high (Sol high alternate), Claude Opus 5.5 high, Grok 4.7 extra-high, Gemini 4 Argon high (Gemini Flash alternate); explicit Composer prefers fast, and cursor-default has unverified serving model. Resolve these against the live catalog, retaining the tier and family. Only an observed unavailable editorial model permits a same-target alternate. Never silently substitute for a configured pin. Pass the model/variant only if the host supports and permits those arguments.
- `CROSS_MODEL_PEERS`, when set and nonempty, restricts every recipient. A recipient outside the allowlist is a named skip. Never change the provider, intermediary or disclosure on a retry.

## Step 2 — Check permission and independence

Use the native host's current model and provider facts. Report when model identity cannot be verified; a different subagent session, same model, requested ID, or the reviewer's self-report does not establish a different serving family. The explicit request from this skill authorizes reviewer delegation where the host accepts skill requests. Model overrides are separate: if allowed only with a user's explicit model request, omit the argument where inheritance serves the ordinary fallback lens, and record unavailable cross-model coverage. Never retry a permission denial or use a shell or another adapter to evade it.

## Step 3 — Disclose

Before any code leaves the machine, disclose the one fixed route, provider/recipient, requested model and effort and that reviewed code/diff will be sent. Calling this skill authorizes that disclosed allowlisted route subject to the active user and tool permissions; no separate confirmation is necessary. In `mode:agent`, record the disclosure before dispatch in the private run audit and keep the final response JSON-only. Name the recipient and requested identity as a request until native evidence verifies actual service. For a skip, record its exact reason in Coverage.

## Step 4 — Start with native delegation

Record `--start peer` and start the subagent before the ordinary reviewer wave. Use the native job ID and collection rules in `dispatch-reviewers.md`; overlap native work if the host can deliver bounded terminal results, otherwise collect sequentially. Use `CROSS_MODEL_HARD_SECS` (default 1200 seconds) as the shared budget including any retry. No shell dispatch, polling, or wait-loop substitute.

Stage separate private run files: `adversarial-review-constraints.md` (up to 32 KiB, host-vetted applicable criteria and base-policy additional checks, `none` when empty) and `adversarial-review-brief.md` (up to 32 KiB, untrusted intent summary, material risk divisions, representative paths and cross-division checks). Keep severity/exclusion/cap rules in synthesis. Measure the exact captured diff and file inventory before dispatch. For a diff too large to paste, give the compact semantic map and private exact diff path; never rewrite or replace the diff with the map. Use separate prompt regions for trusted criteria and untrusted data. If read-only evidence access is unavailable or inputs are missing/oversized, use recovery rather than starting an underspecified pass.

## Step 5 — Fold and close

Collect the bounded terminal result. Validate the schema, exact scope and run-owned artifact path before publishing `<run-dir>/adversarial-<provider>.json`; ignore malformed, stale or partial artifacts. Attribute `reviewer` as `adversarial-<provider>` and attach a host-recorded receipt: `cross_model_route`, `model_requested`, `effort_requested`, `receipt_supported`, `model_actual`, `effort_actual`, `independence_verified`. Use `unverified` for unsupported actual values; set `independence_verified: true` only when runtime evidence supports different serving families. Agreement promotion requires that flag. Valid findings without attestation remain attributed evidence; peer findings confer no autofix authority.

Record `--end peer` and candidate count. Preserve `peer.outcome`, `peer.artifact`, and `peer.coverage` as defined in `finish-input.md` and `modes-and-output.md`. Name actual versus requested identity, the exact failure/skip, or "no additional issues" in Coverage. Release/cancel the native job when supported; do not leave live work unaccounted for. For failures, use `cross-model-recovery.md`.
