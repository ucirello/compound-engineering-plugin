# Setup and build

This reference owns the path from invocation to a launched app with log capture running.

## Availability gate

Confirm that OpenCode exposes XcodeBuildMCP's simulator-listing capability and that the call succeeds. Discover the tool from the active MCP connection rather than assuming a tool prefix.

If the capability is absent or errors, stop before discovery or build. Report that XcodeBuildMCP must be installed and connected, with these setup options for the user to run:

```text
Homebrew:
  brew tap getsentry/xcodebuildmcp && brew install xcodebuildmcp

npx:
  npx -y xcodebuildmcp@latest mcp
```

Then tell the user to add XcodeBuildMCP as an MCP server in OpenCode V2 and restart OpenCode. Testing does not authorize installing or configuring it for them.

Also stop with the missing prerequisite when Xcode, its command-line tools, a valid project/workspace, or an iOS simulator is unavailable.

## Discover and launch

Resolve the absolute project working directory before running project commands. Run `jj workspace root` from that directory to locate the JJ workspace root and run subsequent JJ commands from the returned absolute root. Keep run-created scratch files and captured evidence, including setup failures, in a run-specific directory under `.tmp/` at that root. Outside a JJ workspace, use `.tmp/` in the absolute project working directory.

1. Discover projects and workspaces, then list schemes for the selected project. An empty argument or `current` selects the default or last-used scheme; a named argument selects that scheme. Ask only when no such scheme can be resolved or project discovery itself remains materially ambiguous.
2. List simulators. Reuse a compatible booted simulator when practical; otherwise prefer an available iPhone 15 Pro and boot it by UUID. Wait until it is ready.
3. Build the simulator app with the selected project/workspace and scheme. On failure, report the relevant build errors and stop; do not install or launch a missing artifact.
4. From the successful build result, retain the app path and bundle identifier. Install the app, launch it, and start simulator log capture for that bundle.

Any failure before the app is visibly launched with log capture running is a setup blocker: preserve its evidence, report it, and stop later stages.

At handoff, retain the project/workspace, scheme, simulator identity, app identity, log-capture handle, and local evidence directory needed by `test-and-report.md`.
