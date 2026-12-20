# OpenCode setup and model routing

RocketClaw requires an OpenCode user-level delegation depth of at least `3` for deep agentic workflows. Installing the plugin is insufficient: OpenCode discovers the package's `opencode.json` when the package is itself the project, but does not merge it into a consuming project's settings.

Tell the user to run `opencode debug paths` or `opencode debug paths config` to locate the global configuration directory (typically `~/.config/opencode`). Merge the following into the existing `opencode.json` or `opencode.jsonc` there:

```json
{
  "experimental": {
    "subagent_depth": 3
  }
}
```

Preserve unrelated settings, sibling fields in `experimental`, JSONC comments, and any existing integer depth above `3`. Add the setting if absent or raise a lower value. Use the discovered file; if neither file exists, create only one. A higher-precedence configuration must not lower the depth below `3`. Review the configuration sources for the intended project using [OpenCode configuration locations](https://opencode.ai/v2/docs/config#locations); the source list shows discovered documents, not an effective-value readback. Report absent, overridden, or unverifiable depth in the setup summary. Leave host/global OpenCode files for the user to edit.

## Model configuration

The checkout's `.rocketclaw/config.yaml` and optional `config.local.yaml` express routing intent, with the documented layer precedence and conversation overrides. Preserve model aliases, explicit models, reasoning effort, route order, and mode when refreshing config. Use OpenCode's model catalog (`opencode models`) to identify eligible provider/model routes and native subagents for delegated work. Legacy harness labels identify route or model-family preferences; they do not instruct OpenCode to launch those tools. An unresolvable route or unsupported effort remains visible as unmet intent.

Delegation permission, model-selection permission, and nesting capacity are separate. A loaded skill that explicitly asks for delegation qualifies when OpenCode permits user- or skill-requested agents. Respect actual tool availability, higher-priority restrictions and denials. If a model override requires the user to request it, omit the native tool's `model` argument unless that permission exists. Use the inherited model when suitable; it cannot satisfy required cross-model independence or replace a required fixed route. Classify failures using the actual error (permission, unavailable tool, model selection, or depth), and report unmet required passes as incomplete. Do not use shell or another harness to evade those constraints.
