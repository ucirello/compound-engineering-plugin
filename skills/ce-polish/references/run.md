# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Use [JJ workspaces](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Resolve the current absolute workspace root and run all JJ commands from the root of the workspace they inspect or modify. Inspect `jj workspace list` first. If the user named a PR or branch, resolve the exact head and its bookmark, and inspect each candidate workspace's working-copy change and its parent; an empty `@` directly atop the target can already be aligned. Run repository-scoped PR lookup as one guarded sequence: `(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" gh pr view "<PR>")`. Verify the head repository, ref, and commit rather than assuming the PR uses the current remote.

If an existing workspace owns the target, verify its name and absolute path, verify colocation with `jj git colocation status` from that root, and adopt it using OpenCode's native session move when available. Reuse its existing name, even if it predates current naming rules. If adoption or verification is unavailable, or ownership is ambiguous, report the blocker and stop. Only align the current workspace to a verified feature head using native JJ (for example, by starting a new working-copy change on that head) if no other workspace owns the target and the switch preserves all user work, including ignored files. With no argument, stay in the current workspace.

Before editing, verify that the selected workspace belongs to a known feature bookmark and does not target the repository's default branch. Stop when a safe feature workspace cannot be reached. Do not create or retire a workspace in this workflow.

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

Startup may proceed only when the tuple has a usable command, working directory, environment, and numeric port. If a classifier, recipe, or resolver fails operationally or leaves its required fact unknown, report that blocker; do not substitute a plausible value. After supported auto-detection supplies a missing fact, offer once to save the completed tuple as `.claude/launch.json`; write it only when the user accepts, after reading `references/launch-json-schema.md` and any recipe used.

## Start and hand off

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle, and write its output under a directory created as described in “Private run directory” below.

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

## Private run directory

Run this from the adopted workspace's absolute root, and verify that root-level `.tmp/` is ignored by the repository's `.gitignore`. Use this directory for all run-owned logs, temporary files and diagnostics, including errors; if creation fails, report the blocker.

```bash
workspace_root=$(jj workspace root) && [ -n "$workspace_root" ] || exit 1
scratch_root="$workspace_root/.tmp"
umask 077
for directory in "$scratch_root" "$scratch_root/rocketclaw" "$scratch_root/rocketclaw/ce-polish"; do
  if [ -L "$directory" ] || ! mkdir -p "$directory" ||
     [ -L "$directory" ] || [ ! -O "$directory" ] || [ ! -w "$directory" ]; then
    echo "Unsafe scratch directory: $directory" >&2
    exit 1
  fi
done
scratch_root="$scratch_root/rocketclaw/ce-polish"
chmod 700 "$scratch_root" || exit 1
RUN_DIR=$(mktemp -d "$scratch_root/run-XXXXXX") || exit 1
printf '%s\n' "$RUN_DIR"
```
