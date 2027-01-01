# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Discover the absolute workspace root with `jj root`. Run all subsequent JJ commands from the absolute root of the workspace they act on, using `(cd "$workspace_root" && jj ...)`. If the user named a PR, resolve its source bookmark and exact head using the repo-scoped GitHub CLI from that root: `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view <pr> ...)`. For a named branch, resolve its JJ bookmark and exact tip.

Use `jj workspace list` and `jj log` to identify a registered workspace already working on that feature and verify its actual directory and working-copy ancestry. If it exists, switch the OpenCode session with `opencode.session.move` to its absolute root and recheck there; stop if it cannot be entered or verified. When no workspace owns the named feature, use `jj new <verified-feature-tip>` in the current workspace only after confirming its working copy is empty and there is no active feature work to displace. With no argument, stay in the current workspace.

Confirm the workspace belongs to a verified feature, based on its bookmark or established feature ancestry, and that the working change is neither on the repository's default bookmark nor of unknown lineage. A normal JJ working-copy commit above a feature tip need not carry a bookmark itself. Stop if a safe feature workspace cannot be reached. Preserve existing user changes.

## Resolve the start command

The commands below execute scripts bundled with this skill. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

First inspect the workspace-root launch configuration:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
(cd "$workspace_root" && bash "$SKILL_DIR/scripts/read-launch-json.sh")
```

Resolve one startup tuple: command, working directory, environment, and port. A selected launch configuration supplies every usable fact it declares: `runtimeExecutable` plus optional `runtimeArgs` form the command, `cwd` defaults to the repository root, `env` augments the inherited environment, and `port` must be numeric. Preserve those facts while resolving only what remains unknown. When all four facts are usable, the tuple is complete: skip classification, recipe loading, package-manager resolution, and port resolution, then continue to startup. Ambiguous declarations remain in disambiguation: show their names, ask the user to choose, and rerun with that name. Any operational failure or unresolved tuple fact blocks startup and must be reported.

Run project classification only when an unresolved command or port requires a project type. Classify the selected working directory when a launch configuration supplied one; otherwise classify the repository root. Omit the path argument for the repository root:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
bash "$SKILL_DIR/scripts/detect-project-type.sh" "<project-root>"
```

`<type>` means the classification root; `<type>@<relative-dir>` means that directory under the classification root. Ask the user to choose when the output is `multiple` or `multiple:...`. For `unknown`, ask only for the unresolved tuple facts and do not guess.

Read `references/dev-server-<base-type>.md` only when the command remains unresolved after a supported classification. If that recipe requires a package-manager executable to complete the command, resolve it in the classified project root rather than guessing:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
bash "$SKILL_DIR/scripts/resolve-package-manager.sh" "<project-root>"
```

Run the port resolver only while the port remains unresolved, using the detected type without replacing a selected command, working directory, or environment:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
bash "$SKILL_DIR/scripts/resolve-port.sh" "<project-root>" --type <base-type>
```

Startup may proceed only when the tuple has a usable command, working directory, environment, and numeric port. If a classifier, recipe, or resolver fails operationally or leaves its required fact unknown, report that blocker; do not substitute a plausible value. After supported auto-detection supplies a missing fact, offer once to save the completed tuple as `.claude/launch.json`; write it only when the user accepts, after reading `references/launch-json-schema.md` and any recipe used.

## Start and hand off

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched with OpenCode's background shell, using the project's working directory and environment; that process becomes the selected instance. Retain its process or session handle and write its output in a fresh private `ce-polish-XXXXXX` directory created with `mktemp -d` under `$workspace_root/.tmp/`. Create that parent if needed; reject a symlinked `.tmp` or any path that resolves outside the workspace.

An occupied port that cannot be attributed to the intended project server remains an unresolved collision. Ask the user whether to stop that process, choose another port, or stop this run; never kill it or launch past it.

Resolve the selected instance's actual URL before handoff. The resolved port seeds `http://localhost:<port>` as the default candidate, but server output or a user correction replaces that candidate when it identifies a different URL. Attribute successful reachability at the resolved actual URL to the selected instance by probing for up to 30 seconds; a response from another process is not success.

- **Reachable:** use the browser-opening capability already exposed by the active harness with the verified actual URL. If it has none or the handoff fails, print that URL; browser handoff is a convenience, not a gate.
- **Not reachable:** show diagnostics derived from the selected instance. Include the last 20 log lines only when this run launched it and owns those logs. Ask whether to correct the server URL or start configuration, or stop.

Do not continue into the polish loop unless reachability is attributed to the selected instance.

Tell the user:

```text
Dev server running on <verified-actual-url>
Browse the feature and tell me what could be better.
```
