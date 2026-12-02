# OpenCode delegation prerequisite

RocketClaw's nested workflows need an effective `experimental.subagent_depth` of at least `3`. The package's `opencode.json` documents that requirement but is not merged into a consuming project's configuration.

From the consuming workspace root, run `opencode debug paths` and use `opencode debug paths config` to locate the user config directory. Edit the existing user-level `opencode.json` or `opencode.jsonc` in that directory (normally `~/.config/opencode/`). If neither exists, use `~/.config/opencode/opencode.json`, or `opencode.json` in the resolved user config directory when it differs. Do not create a competing file alongside an existing JSONC document. If both files already exist, identify the source actually supplying the setting before editing; do not add another competing definition.

If depth is absent or below `3`, offer to merge this value into the existing top-level `experimental` object, creating that object only if absent:

```json
{
  "experimental": {
    "subagent_depth": 3
  }
}
```

Preserve any higher integer, all sibling `experimental` settings, unrelated settings, and JSONC comments. If the existing structure is invalid, report it before editing. Obtain the configuration source list through the authenticated OpenCode CLI, with `target` set to the consuming workspace's absolute root:

```bash
encoded=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$target")
opencode api get "/api/config?location%5Bdirectory%5D=$encoded"
```

Inspect the contributing documents and higher-precedence definitions in that list: none may lower the effective depth below `3`. If a higher-precedence file does, identify it and ask before changing that file. If the managed service is unavailable, `opencode api --standalone get` can inspect local discovery with the same URL; report that this used a separate server and may not reflect the active session. Report any unresolved source, API failure, or override. This endpoint lists configuration sources; it does not report the running session's effective depth.

Depth grants room to delegate. It does not enable a model override or grant tool permission. Use OpenCode's native subagents and keep RocketClaw's configured model, provider and effort choices. Use the host's model catalog tool (or `opencode models`) to check availability, and apply the workflow's configured fallback when a route is unavailable. In a non-interactive run, report needed user-level changes without writing them.
