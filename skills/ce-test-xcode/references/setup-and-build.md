# Setup and build

This reference owns the path from invocation to a launched app with log capture running.

Keep run-owned temporary files and evidence, including setup failures, in a fresh run directory under the JJ workspace's local `.tmp/`. Resolve the root with `jj workspace root` from the workspace's absolute root. Outside a JJ repository, use the local project root's `.tmp/`.

## Availability gate

Confirm that OpenCode exposes XcodeBuildMCP's simulator-listing capability through its configured MCP tools and that the call succeeds. Discover the tool by capability; its displayed name can vary with the MCP server configuration.

If the capability is absent or errors, stop before discovery or build. Report that XcodeBuildMCP must be installed and connected, with these setup options for the user to run:

```text
Homebrew:
  brew tap getsentry/xcodebuildmcp && brew install xcodebuildmcp

npx:
  npx -y xcodebuildmcp@latest mcp
```

Then tell the user to add XcodeBuildMCP to their OpenCode MCP configuration and restart OpenCode. Testing does not authorize installing or configuring it for them.

Also stop with the missing prerequisite when Xcode, its command-line tools, a valid project/workspace, or an iOS simulator is unavailable.

## Discover and launch

1. Discover Xcode projects and workspaces, then list schemes for the selected project. An empty argument or `current` selects the default or last-used scheme; a named argument selects that scheme. Ask only when no such scheme can be resolved or project discovery itself remains materially ambiguous.
2. List simulators. Reuse a compatible booted simulator when practical; otherwise prefer an available iPhone 15 Pro and boot it by UUID. Wait until it is ready.
3. Build the simulator app with the selected project/workspace and scheme. On failure, report the relevant build errors and stop; do not install or launch a missing artifact.
4. From the successful build result, retain the app path and bundle identifier. Install the app, launch it, and start simulator log capture for that bundle.

Any failure before the app is visibly launched with log capture running is a setup blocker: preserve its evidence, report it, and stop later stages.

At handoff, retain the project/workspace, scheme, simulator identity, app identity, and log-capture handle needed by `test-and-report.md`.
