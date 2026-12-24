# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Discover the absolute root with `jj workspace root`. Run subsequent JJ commands from that root, for example `(cd "$workspace_root" && jj workspace list)`. See the [JJ workspace documentation](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

Resolve the repository's actual default branch and its JJ bookmark. If the user named a branch, resolve it to an unambiguous feature bookmark and commit. If they named a PR, verify its head repository, branch, and commit with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "<PR number>" --json headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository)` after confirming `jj git root` succeeds. Match the PR metadata to the exact local or remote JJ bookmark; a same-named bookmark or a stale commit does not suffice.

For an explicit target, inspect the registered workspaces and their working-copy changes (`jj workspace list -T 'name ++ " " ++ root ++ " " ++ target.commit_id() ++ "\n"'`, `jj log`, and `jj bookmark list --all-remotes` from the root). Check each relevant workspace's ancestry and bookmark association: an empty `@` directly above the verified head is already aligned. If an existing workspace owns the feature, use the harness's supported session move to enter its verified absolute root and confirm the target there before doing anything else. Reuse its existing identity and respect its lifecycle. If the harness cannot adopt it or its identity or alignment is uncertain, report the blocker and stop. Do not create or remove a workspace to resolve this.

If no other workspace owns the explicit target, stay in this workspace. When a switch is needed, first verify the current `@` is empty and conflict-free and that ignored or untracked files are safe from the change. Then start a working-copy change on the exact verified target with `(cd "$workspace_root" && jj new "<verified target commit ID>")`. Do not move bookmarks or move aside unrelated changes to make a switch possible. With no argument, stay in the current workspace.

Before starting the app or editing, verify that the working copy belongs to the intended named non-default feature; use the working-copy change and its ancestry, rather than expecting a checked-out branch name. Report and stop if the target or feature association is ambiguous, default-branch work would result, or user changes would be at risk. Keep the absolute workspace root and any verified local JJ task bookmark for the `ce-commit` handoffs. Do not infer a local task bookmark's identity from a remote branch name alone.

## Resolve the start command

The commands below execute scripts bundled with this skill. Use the verified absolute workspace root as the shell working directory, even when passing a nested project path to a script. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle, and write its output to a private workspace-local run directory created as described below.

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

Use this for new dev-server logs and for the live endpoint's own separate run directory. Substitute the verified absolute workspace root. Keep the returned path for later shell calls. Verify that `.tmp/` is ignored before writing artifacts (see [JJ ignore rules](https://docs.jj-vcs.dev/latest/working-copy/#ignored-files)); stop if it cannot be used safely.

```bash
set -eu
workspace_root="<verified absolute workspace root>"
umask 077
scratch_root="$workspace_root/.tmp/rocketclaw"
for dir in "$workspace_root/.tmp" "$scratch_root"; do
  if [ -L "$dir" ]; then
    echo "Unsafe scratch directory: $dir" >&2
    exit 1
  fi
  mkdir -p "$dir"
  if [ -L "$dir" ] || [ ! -d "$dir" ] || [ ! -O "$dir" ]; then
    echo "Unsafe scratch directory: $dir" >&2
    exit 1
  fi
done
chmod 700 "$scratch_root"
run_root=$(mktemp -d "$scratch_root/polish-XXXXXX")
chmod 700 "$run_root"
printf '%s\n' "$run_root"
```
