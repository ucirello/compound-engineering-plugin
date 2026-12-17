# Setup and build

This reference owns the path from invocation to a launched app with log capture running.

## Availability gate

Discover the configured XcodeBuildMCP tools in OpenCode, locate the simulator-listing capability, and confirm that the call succeeds. Tool prefixes depend on the configured server name.

If the capability is absent or errors, stop before discovery or build. Report that XcodeBuildMCP must be installed and connected, with these setup options for the user to run:

```text
Homebrew:
  brew tap getsentry/xcodebuildmcp && brew install xcodebuildmcp

npx:
  npx -y xcodebuildmcp@latest mcp
```

Then tell the user to add XcodeBuildMCP as a local server under `mcp.servers` in their existing OpenCode configuration, using `["xcodebuildmcp", "mcp"]` or `["npx", "-y", "xcodebuildmcp@latest", "mcp"]` as its `command`, and restart OpenCode. See the [OpenCode MCP server guide](https://opencode.ai/v2/docs/mcp-servers). Testing does not authorize installing or configuring it for them.

Also stop with the missing prerequisite when Xcode, its command-line tools, a valid project/workspace, or an iOS simulator is unavailable.

## Evidence location

Use a fresh run directory under the active JJ workspace root's `.tmp/rocketclaw/ce-test-xcode/`. Resolve the root with `jj workspace root` from the active target workspace's absolute root. For a project outside JJ, use the same relative `.tmp/rocketclaw/ce-test-xcode/` path under the local project root. Use absolute paths inside that run directory for temporary output you control, including build output overrides, screenshots, log exports, and setup failure evidence. If an MCP tool returns an artifact in server-managed storage, preserve a copy in the run directory and report the local copy. Do not fall back to a system temporary directory.

## Discover and launch

1. Discover projects and workspaces, then list schemes for the selected project. An empty argument or `current` selects the default or last-used scheme; a named argument selects that scheme. Ask only when no such scheme can be resolved or project discovery itself remains materially ambiguous.
2. List simulators. Reuse a compatible booted simulator when practical; otherwise prefer an available iPhone 15 Pro and boot it by UUID. Wait until it is ready.
3. Build the simulator app with the selected project/workspace and scheme. On failure, report the relevant build errors and stop; do not install or launch a missing artifact.
4. From the successful build result, retain the app path and bundle identifier. Install the app, launch it, and start simulator log capture for that bundle.

Any failure before the app is visibly launched with log capture running is a setup blocker: preserve its evidence, report it, and stop later stages.

At handoff, retain the project/workspace, scheme, simulator identity, app identity, log-capture handle, and evidence directory needed by `test-and-report.md`.
