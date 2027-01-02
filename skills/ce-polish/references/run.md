# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Resolve the actual workspace root with `jj workspace root`. Run follow-up JJ commands from the absolute root of the workspace they operate on. If the user named a PR, resolve its head repository, remote bookmark and commit before selecting a workspace. For repository-scoped `gh` calls, run from that workspace root and obtain `GIT_DIR` from JJ first, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr view "<number>" --json headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository)`. If the exact head is missing locally, use `(cd "$workspace_root" && jj git fetch --remote "$verified_remote" --branch "exact:$head_bookmark")`, then recheck that the remote bookmark points to the PR head commit. Stop on an unverified remote or an ambiguous, conflicted or divergent bookmark. Preserve an already identified local feature bookmark's unpublished commits.

Before changing revisions, inspect `jj workspace list` and the workspace revisions and their parents with `jj log`. A workspace can be working on a feature bookmark with its `@` directly above the bookmark or with local changes descended from it. Verify which workspace owns the feature, including when more than one bookmark points to the same revision. Adopt the verified absolute root of the existing feature workspace using OpenCode's native session move (`opencode.session.move`); if adoption is unavailable or ownership cannot be resolved, report the blocker and stop. Do not create a second workspace.

Only when no other workspace owns the feature and the current `@` is an empty, conflict-free, undescribed working-copy change with no unrelated state at risk may you use `jj new <verified-feature-tip>` to select the target in the current workspace. If only the verified remote bookmark exists, use `jj bookmark track <bookmark>@<remote>` only when it can create the matching local feature bookmark without altering a different local bookmark. With no argument, stay in the current workspace. In every case, verify a single intended local feature bookmark for this run and its relationship to `@`; verify the repository's default branch using the configured upstream's default (for GitHub, `gh repo view --json defaultBranchRef` with the same `GIT_DIR` setup). Stop if the target is ambiguous, has no identifiable feature bookmark, or is the repository's default branch. Do not move or overwrite uncommitted user changes. See the [JJ workspace documentation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle. Write its output under the private, workspace-local scratch root prepared in `references/live-start.md` (the “Allocate local scratch” section); use `mktemp -d "$SCRATCH_ROOT/ce-polish-XXXXXX"` for the server logs. If scratch allocation fails, report the blocker before launching.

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
