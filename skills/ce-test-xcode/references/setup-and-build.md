# Setup and build

This reference owns the path from invocation to a launched app with log capture running.

## Availability gate

Confirm that OpenCode exposes XcodeBuildMCP's simulator-listing capability and that the call succeeds. MCP tool prefixes may vary by connection.

If the capability is absent or errors, stop before discovery or build. Report that XcodeBuildMCP must be installed and connected, with these setup options for the user to run:

```text
Homebrew:
  brew tap getsentry/xcodebuildmcp && brew install xcodebuildmcp

npx:
  npx -y xcodebuildmcp@latest mcp
```

Then tell the user to add XcodeBuildMCP to their [OpenCode MCP configuration](https://opencode.ai/docs/mcp-servers/) and restart OpenCode. Testing does not authorize installing or configuring it for them.

Also stop with the missing prerequisite when Xcode, its command-line tools, a valid project/workspace, or an iOS simulator is unavailable.

## Discover and launch

1. Discover projects and workspaces, then list schemes for the selected project. An empty argument or `current` selects the default or last-used scheme; a named argument selects that scheme. Ask only when no such scheme can be resolved or project discovery itself remains materially ambiguous.
   Resolve the absolute JJ workspace root from the absolute project directory with `(cd "$project_root" && jj workspace root)`. If the project is outside a JJ workspace, use the absolute project root. Create a run-specific evidence directory under that root's `.tmp/` and use it for build intermediates, logs, screenshots, and failure evidence. Use the connected tool's supported output-path settings before writing files. If a required output cannot be directed there, report the output-path blocker instead of falling back to system temporary storage.
2. List simulators. Reuse a compatible booted simulator when practical; otherwise prefer an available iPhone 15 Pro and boot it by UUID. Wait until it is ready.
3. Build the simulator app with the selected project/workspace and scheme. On failure, report the relevant build errors and stop; do not install or launch a missing artifact.
4. From the successful build result, retain the app path and bundle identifier. Install the app, launch it, and start simulator log capture for that bundle.

Any failure before the app is visibly launched with log capture running is a setup blocker: preserve its evidence, report it, and stop later stages.

At handoff, retain the project/workspace, scheme, simulator identity, app identity, evidence directory, and log-capture handle needed by `test-and-report.md`.
