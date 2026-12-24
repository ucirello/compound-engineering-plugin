# Native OpenCode subagent routing

Read before any launch. Discover the generic native OpenCode subagent tool, its supported collection methods, and its actual permission and depth limits. This skill explicitly requests native subagents for selected personas, the PR precheck, validators, and full-review finish leaves. That request qualifies only where the host allows skill-requested delegation; it never overrides a denial or a user-only authorization requirement. Do not launch shell/CLI delegates or use a different tool to bypass refusal.

Model override is a separate permission. Keep the session tier for correctness, security, the local adversarial reviewer and finish leaves; use a discovered balanced tier for other full reviewers or utility extraction, and the cheapest capable tier only for the single-judgment PR precheck. The prior Codex high-reasoning and fixed Anthropic/Gemini tiers are capability intent, not OpenCode model IDs. Preserve any applicable role model or effort configured by the user/project; a live explicit instruction takes precedence. Discover the provider/model and available variants before dispatch; only pass parameters actually exposed and permitted.

Read `review_subagents` from `.rocketclaw/config.local.yaml` then `.rocketclaw/config.yaml` in the absolute JJ workspace root. Missing or invalid values fall through; a present empty map deliberately replaces the full lower-layer map. Use the `opencode` entry's optional string `model` and `effort`; keep the role's default for omitted fields. `docs_root` remains a shared-file-only key.

**Discover configured depth.** Use `opencode debug paths` to locate the actual global configuration. If authorized and the OpenCode API is available, query the target workspace's absolute location from its root, encoding the location as a query value:

```bash
location=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$workspace_root")
(cd "$workspace_root" && opencode api get "/api/config?location%5Bdirectory%5D=$location")
```

The response is a top-level array of configuration sources. Identify the actual documents by source and read `info.experimental.subagent_depth` using OpenCode's config precedence for that location. A higher-precedence document can override the global value; an unrelated package entry cannot establish the target's setting. Record configured depth as unknown if the actual sources or precedence cannot be established. The configured limit is not the remaining nesting budget or permission to delegate. Classify the actual native launch result separately.

Classify failure separately: delegation denied, depth limit, model override forbidden, model/effort unavailable, dispatch tool missing, or bounded collection unavailable. Record the exact affected coverage. For unavailable default/optional tiers, one retry inheriting the parent is allowed when delegation is permitted and inheritance meets the role's requirements. Never claim an inherited model satisfied a required pin or different serving family. Treat capacity backpressure as a queue, and use bounded release/collection before retrying it. When a required independent pass cannot run, a direct read may add evidence but cannot fill the independent slot.
