# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Use current Jujutsu from the absolute workspace root (`jj root`); set that root as the cwd for repository operations. Read `jj workspace list`, `jj bookmark list --all-remotes`, and the relevant `jj log` history to resolve the requested feature bookmark, its revision, and any existing workspace already used for that work. For a PR, resolve its source repository, head ref, and head commit first. Scope every repository-specific GitHub CLI call from the intended workspace: resolve `GIT_DIR=$(jj git root)` successfully before running, for example, `GIT_DIR="$GIT_DIR" gh pr view <PR> --json headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository`. Verify the local feature lineage against the PR source and exact head; stop on an ambiguous source, stale ref, or divergence you cannot verify.

Reuse a verified existing workspace through OpenCode's session move capability. Resolve its absolute location from harness or project evidence; a JJ workspace name is not a path. If the harness cannot move there, report the blocker and stop. Recheck cwd and the working-copy revision after the move. If the current workspace already serves the target, stay there. When the user explicitly named a different target and no other workspace owns it, switch only in a clean, conflict-free current workspace: use `jj new <verified-feature-revision>` to put a mutable working copy above the target without rewriting the target or moving its bookmark. With no argument, stay in the current workspace.

Before edits, verify the feature bookmark and the lineage of `@` (an empty or changed child of the feature head can be valid); do not infer a feature simply because `@` has no bookmark. Confirm the repository default bookmark from verified remote or project evidence, reject the default target and ambiguous or unrelated working copies, and preserve unrelated user changes. Report and stop when a safe feature workspace cannot be reached. This skill does not create or remove workspaces.

## Resolve the start command

The commands below execute scripts bundled with this skill. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

First inspect the repo-root launch configuration:

```bash
SKILL_DIR="<absolute path of the directory containing this SKILL.md>";
bash "$SKILL_DIR/scripts/read-launch-json.sh"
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

Startup may proceed only when the tuple has a usable command, working directory, environment, and numeric port. If a classifier, recipe, or resolver fails operationally or leaves its required fact unknown, report that blocker; do not substitute a plausible value. After supported auto-detection supplies a missing fact, offer once to save the completed tuple as `.opencode/launch.json`; write it only when the user accepts, after reading `references/launch-json-schema.md` and any recipe used.

## Start and hand off

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle. Use the private local scratch preamble in `references/live-start.md` (under “Run directory and endpoint”) to resolve `SCRATCH_ROOT` before launching, then create a log directory with `mktemp -d "$SCRATCH_ROOT/ce-polish-server-XXXXXX"` and write the server output there.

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
