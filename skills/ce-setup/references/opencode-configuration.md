# OpenCode V2 configuration and routing

## Installation prerequisite

Merge `"experimental": { "subagent_depth": 3 }` into `~/.config/opencode/opencode.json`. Use `opencode debug paths` or `opencode debug paths config` to locate the actual global configuration directory if needed. Update the existing `opencode.json` or `opencode.jsonc` there; preserve unrelated settings, sibling `experimental` fields, and any existing integer depth above `3`. Add the setting in place, without replacing the document or creating a competing JSON/JSONC file.

A depth of at least `3` is required for the skills' deep agentic delegation. Installing RocketClaw as a plugin does not merge the package's `opencode.json` into the consuming project. A higher-precedence configuration for that project must also leave the effective value at least `3`. Use the [OpenCode V2 configuration precedence](https://opencode.ai/v2/docs/config) to verify it: inspect the configuration sources for the actual target workspace in the running service. With the workspace's absolute path URL-encoded, use the authenticated CLI request `opencode api get '/api/config?location%5Bdirectory%5D=<encoded-workspace-path>'`. Read `info.experimental.subagent_depth` from the applicable source documents and check for higher-precedence overrides. This endpoint lists sources; it does not return a merged depth. Report depth as unverified if the relevant sources or precedence cannot be established.

## Native routing

Keep the skill's model choices and tiers in `.rocketclaw/config.yaml` and `.rocketclaw/config.local.yaml` authoritative under their documented precedence. The health script checks settings' shape; it cannot confirm the session can use a configured route. Use `opencode.models` to resolve configured aliases, providers, model IDs, and variants against the actual catalog, preserving preference order and the workflow's fallback rules. Historical harness names in config identify provider/model intent; a harness name alone is not proof that OpenCode exposes its model or default. Dispatch through native subagents; use shell for supported OpenCode configuration and availability queries and for the workflow's mechanical steps. Do not start another harness as a dispatcher.

Check three separate constraints:

- **Delegation permission:** When the host allows delegation explicitly requested by the user or a loaded skill, the skill's explicit reviewer dispatch request satisfies that rule. A genuine prohibition, missing tool, or permission denial still applies.
- **Model selection:** Pass a model override or tier only when permitted and supported. If the host requires an explicit user model request, config alone cannot authorize the override. Use the inherited model where it meets the contract and disclose any unmet configured choice. Separate reviewers on the same model do not satisfy a distinct-model requirement.
- **Nesting depth:** A valid configured depth does not prove capacity remains. If dispatch fails, distinguish the actual nesting limit from a model rejection, permission denial, or absent tool. Use an allowed inline or parent fallback only when the calling skill allows it. Do not retry a denied operation or evade depth via another harness or shell.

Report configured work or review routes that could not be verified or satisfied, with the reason. If an independent pass or fixed route is required and cannot run, report coverage as incomplete.
