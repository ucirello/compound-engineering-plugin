# Prepare the live polish loop

This reference owns checkout safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Resolve the current absolute workspace root with `jj workspace root`. Run subsequent repository commands from the absolute root of the workspace they inspect: `(cd "$workspace_root" && jj ...)`. Use `jj bookmark list --all-remotes` and `jj git remote list` to resolve bookmark identity and the configured remote. Establish the repository's default bookmark from authoritative remote metadata before selecting a feature target; for GitHub, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view "$repo" --json defaultBranchRef)`, where `repo` is the verified repository.

For a PR, use its URL or combine its number with the verified base repository: `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr" --repo "$repo" --json state,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository,url)`. Verify the head repository, remote, bookmark, and exact commit; if necessary, fetch the verified bookmark with `(cd "$workspace_root" && jj git fetch --remote "$head_remote" --bookmark "$head_bookmark")` and check the resulting revision against `headRefOid`. Do not substitute a same-named bookmark from another remote.

For a named PR or branch, inspect `jj workspace list` before changing the current working copy. Determine whether a registered workspace is already working on the target by verifying its path and examining its working-copy revision, parent and feature bookmark ancestry. JJ has no checked-out branch flag: an empty `@` directly above the verified target is aligned, and a local descendant counts as the same line of work only when the feature identity is unambiguous. If one workspace already owns the target, use OpenCode's native session-move capability to adopt its verified absolute root and confirm the new cwd. If it cannot adopt that workspace, ownership is ambiguous, or another session has conflicting work there, report the blocker and stop.

Only when no other workspace owns a named target may you switch the current workspace. Confirm the current working copy is empty and conflict-free, and inspect ignored and untracked content for anything the switch could overwrite. If it is safe and not already aligned, use `(cd "$workspace_root" && jj new "$verified_target")` to put a fresh working-copy change above the verified feature revision. With no argument, stay in the current workspace and resolve the feature bookmark from its working-copy ancestry, including `@-` for an empty `@`. Confirm that the resulting line of work belongs to an identified feature bookmark and is not the default bookmark. Stop if you cannot verify the target, ownership, or safe alignment; do not create another workspace, change bookmark identity, or move uncommitted user changes.

## Resolve the start command

The commands below execute scripts bundled with this skill. Run them with the selected absolute JJ workspace root as the shell cwd, using absolute project paths where supplied. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle, and write its output under a directory created with `mktemp -d "$scratch_root/server-XXXXXX"` using the private scratch preamble below.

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

## Private workspace scratch

Use the selected absolute JJ workspace root for all run logs and live state, including recovery. Ensure `.tmp/` is excluded by the workspace's ignore rules and the scratch paths are untracked before writing. Set `workspace_root` to that verified root in each fresh shell. Validate each parent before creating its child; stop on an unsafe or unavailable path, including a scratch ancestor writable by other users.

```bash
: "${workspace_root:?Set workspace_root to the verified absolute JJ workspace root}"
scratch_root="$workspace_root/.tmp/rocketclaw/ce-polish-$(id -u)"
for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw" "$scratch_root"; do
  if [ -L "$dir" ] || ! (umask 077; mkdir -p "$dir") ||
     [ -L "$dir" ] || [ ! -d "$dir" ] || [ ! -O "$dir" ] || [ ! -w "$dir" ]; then
    printf 'Unsafe scratch directory: %s\n' "$dir" >&2
    exit 1
  fi
done
chmod 700 "$scratch_root" || exit 1
```
