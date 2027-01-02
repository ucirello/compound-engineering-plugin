# The cross-model challenge reader

On Full only, use a model from another provider when available through native OpenCode. The peer uses `references/personas/whole-doc-reviewer.md` and returns JSON shaped by `references/findings-schema.json`, as reader `whole-doc-<provider>`. Confirm delegation permission, model-selection permission, and remaining nesting capacity separately using `references/readers.md` and `references/subagent-model.md`. This skill explicitly requests delegation, but does not authorize model overrides or bypass a denial.

## 1. Choose one route

Identify the host's serving family from runtime evidence for this session, not from a requested model, product name, or model self-report. If the serving family cannot be established, do not claim cross-model independence. Resolve candidates and variants using `opencode.models`; use only providers and models the native tool can actually select.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `config.yaml` (`<repo-root>` = `jj workspace root`, run from the workspace's absolute root). Missing files are skipped. Gitignore does not change resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

Apply `cross_model_review_mode` first. `off` disables the peer unless the user asked for one in this conversation; a configured `cross_model_peer` is not such a request. Record `disabled by checkout config`. When `auto`, unset, or invalid, continue. A user prohibition on outside review always wins.

Select the first named target: the user in this conversation, `cross_model_peer`, then the project's loaded instructions. Otherwise choose the first available permitted native model of a different family in the default order `codex`, `claude`, `antigravity`, `grok`. Resolve these existing route preferences as model-family intent, without launching those harnesses:

| Target | Desired model and tier |
|---|---|
| `codex` | OpenAI `gpt-6.1-terra` high; default fallback `gpt-6.1-sol` if advertised |
| `claude` | Anthropic `claude-opus-5-6` high; default fallback `claude-opus-5-5` if advertised |
| `antigravity` | Google `gemini-4-neon` high; default fallback `gemini-helium` if advertised |
| `grok`, `grok-cli` | xAI `grok-4.7` xhigh |
| `grok-cursor` | Grok via Cursor, `grok-4.7[context=256k,reasoning_effort=high,fast=true]`; a fixed intermediary requirement |
| `composer` | Cursor Composer `composer-2.5[fast=true]`; requires the named provider |
| `cursor` | Cursor's default model; only when named, and independently verify its actual family |
| `opencode` | Only when named; requires a verified different serving family |
| `pi` | Pi's own model, never counted as independent |

Use `cross_model_model` and `cross_model_effort` for configured overrides; the user's explicit choices win. Do not silently substitute for fixed models, variants, intermediaries, or provider routes; report when OpenCode cannot honor them. When the host forbids an override, omit `model` for suitable local reviewers and do not send a purported different-model peer using inheritance alone.

`CROSS_MODEL_PEERS`, when set, is a content-recipient allowlist. Keep matching route tokens (`grok` permits the direct xAI route; a Cursor intermediary also needs `cursor` or `composer`). Unset means no additional restriction; `gemini` is not an alias for `antigravity`. Every recipient and intermediary must be permitted before sending.

## 2. Start and record

Before dispatch in interactive mode, give a one-line notice naming the full document as the payload, all recipients including any intermediary, and the requested model and effort. In non-interactive mode do not ask or announce; write the same send record under the private run directory. Do not represent a requested model as the actual serving model.

Send one fresh native subagent before the document reader, using only the full document, type, origin, whole-document brief, and schema. Do not supply other repository material, project instructions, pack contents, or another reader's output. Require JSON only and no tools, edits, or delegation. Use native read-only, tool and project-context restrictions wherever provided; verify what the runtime actually enforces before sending, and do not promise isolation that cannot be enforced. If the native route cannot honor the document-only trust boundary or permissions, record that blocker and use a permitted local reader. Never use shell to launch another harness, grant permissions, or bypass model-override restrictions.

Save the start time, native session/job ID if returned, route, requested model and effort, and deadline as the launch receipt. A dispatch without a receipt may have run; use native evidence before retrying. Use the configured `CROSS_MODEL_HARD_SECS` if valid, otherwise 1200 seconds, without assuming the native tool can run that long. While the doc reader runs, wait for native completion; if a native blocking wait accepts time slices, cap them at 480 seconds and never exceed the deadline. At timeout or early exit, use native cancel/release when available and account for any job whose termination cannot be verified. Remove only temporary peer copies created for this run after preserving the receipt and validated findings. Keep the saved run decisions and caller result.

## 3. Collect, recover, and report

Validate returned JSON against the schema; settle valid findings like any other reader's. Record actual serving model and variant only from native runtime evidence, including any mismatch, or mark them unverified. Count a pass as cross-model only if the families actually differ and the required route was satisfied. A valid empty return under those conditions is `cross-model pass: no additional issues`.

| What happened | What to do |
|---|---|
| Native launch failed before dispatch because of a correctable argument | Correct it and retry once on the same route only if no send occurred and no policy denied it. |
| The default model was rejected as unavailable before dispatch | If selection is permitted, retry once with an advertised same-family default fallback, preserving the desired tier when possible. Report the rejected model and the fallback. Never substitute for a user- or configuration-fixed model. |
| Temporary capacity limit | Wait for a native slot within the deadline; do not classify this as a denial or model refusal. |
| Missing tool, actual permission denial, exhausted depth, model-override restriction, or unfulfillable route | Record the actual cause and use the permitted local `whole-doc` fallback. Never bypass the restriction. |
| Quota, overload, transport failure, timeout, invalid or missing result | Record whether the peer may have received the document and use the local fallback. Report a login problem as the user's only when the evidence shows it. After two quota failures on the same route in one session, stop using it. |

Do not silently move to another provider after a failure. A fresh local subagent can cover the challenge read, but cannot satisfy a required different-provider pass or fixed route. Report incomplete required coverage and preserve the `peer.outcome` contract in `references/non-interactive.md`.
