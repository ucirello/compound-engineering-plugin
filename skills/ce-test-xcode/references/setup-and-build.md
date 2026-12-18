# Setup and build

This reference owns the path from invocation to a launched app with log capture running.

## Availability gate

Discover XcodeBuildMCP's simulator-listing capability through OpenCode's connected MCP tools and confirm that the call succeeds. Use the tool name and arguments exposed by the connection.

If the capability is absent or errors, stop before discovery or build. Report that XcodeBuildMCP must be installed and connected, with these setup options for the user to run:

```text
Homebrew:
  brew tap getsentry/xcodebuildmcp && brew install xcodebuildmcp

npx:
  npx -y xcodebuildmcp@latest mcp
```

Then tell the user to add XcodeBuildMCP as an MCP server in OpenCode and restart OpenCode. Testing does not authorize installing or configuring it for them.

Also stop with the missing prerequisite when Xcode, its command-line tools, a valid project/workspace, or an iOS simulator is unavailable.

## Discover and launch

Resolve `workspace_root`, the absolute root of the target JJ workspace, with `jj workspace root` from the target project context. For a project outside JJ, use its absolute project root. Run shell commands with that root as their working directory and pass absolute project/workspace paths to MCP tools. Put run-owned temporary files and evidence—including build output you direct, screenshots, logs, and failure artifacts—in a fresh run directory under the root's `.tmp/rocketclaw/xcode-test/`. Use an ignored location in a repository.

1. Discover projects and workspaces, then list schemes for the selected project. An empty argument or `current` selects the default or last-used scheme; a named argument selects that scheme. Ask only when no such scheme can be resolved or project discovery itself remains materially ambiguous.
2. List simulators. Reuse a compatible booted simulator when practical; otherwise prefer an available iPhone 15 Pro and boot it by UUID. Wait until it is ready.
3. Build the simulator app with the selected project/workspace and scheme. On failure, report the relevant build errors and stop; do not install or launch a missing artifact.
4. From the successful build result, retain the app path and bundle identifier. Install the app, launch it, and start simulator log capture for that bundle.

Any failure before the app is visibly launched with log capture running is a setup blocker: preserve its evidence in the run directory, stop any log capture this run started, report the blocker, and stop later stages.

At handoff, retain `workspace_root`, the run directory, project/workspace, scheme, simulator name and `device_uuid`, app identity, and log-capture handle needed by `test-and-report.md`.
