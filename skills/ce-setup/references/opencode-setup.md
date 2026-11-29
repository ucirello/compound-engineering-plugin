# OpenCode V2 setup and model routing

Deep agentic delegation requires **`experimental.subagent_depth` of at least `3`**. Merge the following setting into your global `~/.config/opencode/opencode.json`. Use `opencode debug paths` or `opencode debug paths config` to locate the actual global configuration directory and edit the existing `opencode.json` or `opencode.jsonc` there:

```json
{
  "experimental": {
    "subagent_depth": 3
  }
}
```

Merge the field, not the whole file. Preserve unrelated settings, sibling `experimental` fields, and any existing integer depth higher than `3`. Do not create a competing JSON/JSONC file. Installing the RocketClaw plugin does not merge its package-local `opencode.json` into the consuming project. After updating the global file, restart OpenCode and inspect the active configuration sources with `opencode debug config`; ensure no higher-precedence setting lowers the effective depth below `3`. Refer to the [V2 configuration guide](https://opencode.ai/v2/docs/config) and [plugin loading guide](https://opencode.ai/v2/docs/plugins). Outside an explicit request to apply this user-level change, report the action for the user rather than writing it; unattended setup only reports it.

For a model-route diagnosis, keep the configured choices, order, and requested effort authoritative after explicit task instructions and applicable policy. Read `.rocketclaw/config.yaml` and its ordinary checkout-local overrides according to the owning skill. Resolve the chosen provider/model and its advertised variants with `opencode.models`; dispatch only through authorized OpenCode-native subagents when the workflow calls for it, never through another harness's CLI or ACP adapter. Legacy route names describe model-family intent, not executable programs. Do not guess an ambiguous model or silently substitute an unavailable model or variant; say which configured route could not be honored.

Check delegation permission, model override permission, and remaining nesting depth separately. If an explicit applicable skill requests reviewers and the host permits user- or skill-requested delegation, no second delegation approval is needed. If overriding the model is forbidden, omit the override and use an inherited-model reviewer only when that satisfies the workflow. An inherited same-model pass is not cross-model evidence. Use actual tool errors to distinguish a denial, model rejection, missing tool, or nesting-depth exhaustion; do not evade a limit. Report unmet required routes as incomplete, even when a permitted fallback can cover part of the work.
