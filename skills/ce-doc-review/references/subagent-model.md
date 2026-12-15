# Choosing the model for a spawned subagent

Resolve model and reasoning intent for every reviewer, lite reviewer, check and validator before dispatch. The orchestrator keeps its session model. A model or tier named by the user or applicable project instructions takes precedence over the role's configured model, which takes precedence over the step's default tier in `references/dispatch.md`.

<!-- ce-config-layers:start -->
**Resolve ordinary RocketClaw YAML keys from the two repo files.**

- **Read** `<repo-root>/.rocketclaw/config.local.yaml`, then `<repo-root>/.rocketclaw/config.yaml`. Resolve the applicable checkout from an absolute directory inside it with `jj workspace root` (see [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace-root)); run further JJ commands from its absolute root. With no JJ workspace, skip repo configuration if no applicable checkout root is known. Missing files are skipped. Ignore rules do not affect resolution.
- **Win** with the first active (non-commented) value. For scalars, empty is unset; an invalid value continues to the next layer, then the skill default. For lists and maps, a present key — including an empty list or map — replaces the whole key.
- **Do not** use this rule for `docs_root` — that key is `config.yaml` only.
<!-- ce-config-layers:end -->

`review_subagents` maps a harness name (`codex`, `claude`, `grok`, `cursor`, `opencode`, `antigravity`) to optional `model` and `effort` strings. Use the `opencode` entry for native dispatch. An omitted or non-string field keeps the role's default. Use `opencode.models` or `opencode models` for available native model IDs and supported variants; never guess a model or pass effort to an interface that does not support it.

**Model permission is separate from delegation permission.** If the host permits model override only for an explicit user model request, configuration, project instructions or a skill's preferred tier do not suffice. Omit the native `model` argument and use the inherited model for permitted reviewers when it can satisfy the role. Record unmet model/effort intent in Coverage; an inherited model cannot satisfy a conflicting fixed route or a required different-model pass, which must remain incomplete. Separate same-model contexts are distinct local reviewers; they do not establish cross-model independence.

If an override is permitted but the runtime rejects the requested model or effort as unavailable, record the actual error and any advertised models. For a flexible local role only, retry once without overriding so a suitable inherited model can run; disclose the omitted intent in Coverage. Apply the stricter fixed-route recovery in `references/cross-model-review.md` to the cross-model pass. Never retry a permission denial; correct classification comes from the actual error, since a nesting-depth failure, temporary active-agent capacity, and an unavailable native tool are separate cases.
