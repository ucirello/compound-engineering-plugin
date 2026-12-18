# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Discover the absolute current root with `jj workspace root` and use it as `workspace_root`. Run subsequent JJ commands from the absolute target root, for example `(cd "$workspace_root" && jj workspace list -T 'name ++ "\t" ++ root ++ "\t" ++ target.commit_id() ++ "\n"')` to identify registered workspaces. See the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

If the user named a PR or branch, resolve its exact feature bookmark and revision. For repository-scoped PR lookup, use `(cd "$workspace_root" && git_dir=$(jj git root) && GIT_DIR="$git_dir" gh pr view "<PR>" --json headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository)` and verify the source repository and revision against the corresponding JJ bookmark. If that bookmark needs refreshing, use `jj git fetch` from `workspace_root` for the exact bookmark on the verified source remote before comparing the revision. No matching bookmark and revision, including on a fork whose source cannot be verified, is a blocker. Inspect existing workspace working-copy changes and their ancestry for ownership of that target; an empty sibling workspace change directly above the feature revision also counts. If another workspace already owns it, adopt that absolute workspace through OpenCode's session move capability and recheck the active root in the next tool call. Honor that workspace's owner and lifecycle. If adoption is unavailable or ownership is ambiguous, report the blocker and stop.

If no other workspace owns a named target, switch in the current workspace only after verifying that doing so will preserve other work, including tracked changes, conflicts, and ignored or untracked paths; a clean empty working-copy change can be moved with `(cd "$workspace_root" && jj new "<verified-feature-revision>")`. With no argument, stay in the current workspace. Confirm that the working-copy change belongs to a verified non-default feature bookmark (it can be directly above the bookmarked commit rather than itself bookmarked). Stop if you cannot reach or verify a safe feature workspace; never create another workspace for this flow or move uncommitted user changes.

## Resolve the start command

The commands below execute scripts bundled with this skill. For every self-contained shell call, use the verified absolute `workspace_root` as the working directory and set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle and write its output inside a fresh private directory under local `.tmp/`.

For server logs or live session state, verify `.tmp/` is ignored in the selected workspace. With `workspace_root` set to its absolute path, use this preamble and stop if local storage cannot be prepared:

```bash
scratch_root="$workspace_root/.tmp"
[ ! -L "$scratch_root" ] &&
  (umask 077; mkdir -p "$scratch_root") &&
  [ ! -L "$scratch_root" ] && [ -O "$scratch_root" ] && [ -w "$scratch_root" ] ||
  { echo "unsafe scratch root: $scratch_root" >&2; exit 1; }
run_root=$(mktemp -d "$scratch_root/ce-polish-XXXXXX") && chmod 700 "$run_root" &&
  printf '%s\n' "$run_root"
```

An occupied port that cannot be attributed to the intended project server remains an unresolved collision. Ask the user whether to stop that process, choose another port, or stop this run; never kill it or launch past it.

Resolve the selected instance's actual URL before handoff. The resolved port seeds `http://localhost:<port>` as the default candidate, but server output or a user correction replaces that candidate when it identifies a different URL. Attribute successful reachability at the resolved actual URL to the selected instance by probing for up to 30 seconds; a response from another process is not success.

- **Reachable:** use the browser-opening capability available in OpenCode with the verified actual URL. If it has none or the handoff fails, print that URL; browser handoff is a convenience, not a gate.
- **Not reachable:** show diagnostics derived from the selected instance. Include the last 20 log lines only when this run launched it and owns those logs. Ask whether to correct the server URL or start configuration, or stop.

Do not continue into the polish loop unless reachability is attributed to the selected instance.

Tell the user:

```text
Dev server running on <verified-actual-url>
Browse the feature and tell me what could be better.
```
