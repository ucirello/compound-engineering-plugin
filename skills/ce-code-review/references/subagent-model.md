# Choosing the model for a native subagent

Use a generic native subagent for each role; the orchestrator retains its session model. Separate the ability to spawn another context from the ability to override its model or variant. Follow applicable host policy: a user or loaded skill request can authorize delegation when the host allows that authorization; neither overrides an actual prohibition. When setting up OpenCode, find the authoritative user configuration via `opencode debug paths` or the supported equivalent; merge depth >=3 in the existing `~/.config/opencode/opencode.json` or discovered `opencode.json(c)`, keeping higher values and sibling keys. Do not create a competing file or override a higher-precedence setting that lowers the effective depth; report it. Package configuration does not configure consumers.

<!-- ce-config-layers:start -->
**Resolve ordinary YAML keys from the two repository files.**

- Read `<repo-root>/.rocketclaw/config.local.yaml` then `config.yaml`; `jj workspace root` resolves `<repo-root>`. Missing files are skipped; ignore rules do not change resolution.
- Use the first active valid value. Empty scalars are unset; invalid values continue to the next layer, then the default. A present list or map, including an empty one, replaces the entire key.
- `docs_root` reads `config.yaml` only.
<!-- ce-config-layers:end -->

Use the user's or project's active explicit instruction first, then the current host entry in `review_subagents` (`model` and `effort` string fields), then the role's default tier. Use the native catalog and tool schema for actual provider/model identifiers and supported variants. On OpenCode prefer a suitable inherited model where the tool or host forbids overrides; use the role default only when it can be requested through the authorized native primitive. A same-session-model subagent is an independent context, not cross-model corroboration. A fixed cross-model route follows `cross-model-review.md` and never substitutes inheritance.

On a model/variant availability error, retry an ordinary role once with no override if allowed and name the refused override (and any supported alternatives the host gave) in Coverage. On a model override permission restriction, omit the override for ordinary roles and report unmet fixed requests. On true nesting-depth failure report the effective limit and failed independent coverage; on active-agent capacity wait through the native collector and retry queued work when slots release. An unavailable tool or prohibited delegation uses the applicable degraded path; parent analysis cannot masquerade as independent coverage.
