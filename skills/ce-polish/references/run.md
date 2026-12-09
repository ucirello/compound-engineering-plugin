# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Resolve the absolute root of the current JJ workspace with `jj workspace root`. Use this root as the working directory for JJ commands, for example `(cd "$workspace_root" && jj workspace list)`. See the [JJ workspace documentation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

If the user named a branch, bookmark, or PR, verify the exact feature bookmark and commit from the local JJ refs and, for a PR, its head repository, branch and commit. For repository-scoped GitHub queries, verify `jj git root` succeeds from the target workspace and use that context, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "<PR>" --json headRefName,headRefOid,headRepository,headRepositoryOwner)`. Stop if the target is ambiguous or unavailable; do not substitute a same-named bookmark from another remote.

Identify the repository's actual default bookmark from project instructions or verified remote metadata (for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef)` on GitHub). Reject an explicitly requested default branch before changing workspaces or revisions.

Use `jj workspace list` and `jj log` to check whether an existing workspace owns the feature, including an empty `@` directly above the feature head. Verify its absolute root before using the harness's native session move capability. If the workspace is already in use, cannot be adopted, or ownership cannot be established, report the blocker and stop. When no other workspace owns the target, stay in the current workspace if already on the feature; otherwise, only switch a clean, conflict-free workspace with no unrelated work at risk, using `(cd "$workspace_root" && jj new "<verified-feature-tip>")`. Check ignored and untracked content before switching. With no argument, leave the current workspace in place.

Before starting the server, verify the resulting `@` is associated with the intended feature bookmark through its revision or ancestry. Do not polish the default bookmark, an empty `@` directly on it, or an unidentified line of work. Report and stop when a safe feature workspace cannot be reached. Do not create a workspace or move unrelated user changes.

## Resolve the start command

The commands below execute scripts bundled with this skill. Run them with the verified absolute JJ workspace root as their working directory. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle, and write its output under a directory created with `mktemp -d "$workspace_root/.tmp/ce-polish-XXXXXX"` after creating and verifying the workspace-local `.tmp` directory. If there is no JJ repository, use the absolute project root's `.tmp` instead. If local scratch is unavailable, report that blocker.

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
