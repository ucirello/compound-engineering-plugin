# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Resolve the current absolute root with `jj workspace root` and honor any OpenCode-provided workspace isolation first. Run subsequent JJ commands from the absolute verified workspace root (`(cd "$workspace_root" && jj ...)`). Resolve the repository's default branch and a named branch or PR to its verified feature bookmark or remote bookmark and exact revision. For repository-scoped `gh` discovery, run from the target root with `GIT_DIR` set by `jj git root`, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) && GIT_DIR="$GIT_DIR" gh pr view "$pr" --json headRefName,headRefOid,headRepository,headRepositoryOwner)`. Match the head repository, bookmark, and commit; never infer the head from a same-named bookmark on another remote.

For a named target, first inspect registered [JJ workspaces](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace), e.g. `(cd "$workspace_root" && jj workspace list -T 'name ++ "\t" ++ if(root, root.absolute(), "<unknown root>") ++ "\t" ++ target.commit_id() ++ "\n"')`. Compare their working-copy changes and ancestry with the verified feature target, including the normal empty `@` directly above a feature head. Use OpenCode's session/workspace move capability to enter the existing verified workspace that owns the target, if any, and recheck its actual root and feature lineage there. If adoption is unsupported or ownership is ambiguous, report the blocker and stop.

Only when no other workspace owns a named target and OpenCode permits switching within the current workspace, use `(cd "$workspace_root" && jj new "$verified_target_commit")` to start work above that revision. Do this only when the current `@` is a clean, unconflicted, undescribed tip and the switch will preserve any unrelated tracked, ignored, or untracked work. If already on the intended feature line, stay there. With no argument, stay in the current workspace and identify its feature bookmark or verified feature lineage before proceeding. A default-branch or ambiguous/unassociated workspace is a blocker. This skill does not create workspaces or move bookmarks as part of target selection.

## Resolve the start command

The commands below execute scripts bundled with this skill. For every self-contained shell call, set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

Run the bundled discovery calls from the selected absolute workspace root. First inspect the repo-root launch configuration:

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle, and write its output under a fresh private directory as described below.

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

## Private run directories

Create logs and session state under the selected workspace's ignored `.tmp/rocketclaw/` directory. Use this preamble with the absolute JJ workspace root and set `run_kind` to `polish-server` for server output or `polish-live` for the endpoint:

```bash
workspace_root="<absolute verified workspace root>"
run_kind="polish-server"
(
  umask 077
  for dir in "$workspace_root/.tmp" "$workspace_root/.tmp/rocketclaw"; do
    if ! { [ ! -L "$dir" ] && mkdir -p "$dir" &&
           [ ! -L "$dir" ] && [ -d "$dir" ] && [ -O "$dir" ] && [ -w "$dir" ]; }; then
      printf 'unsafe scratch directory: %s\n' "$dir" >&2
      exit 1
    fi
  done
  scratch_root="$workspace_root/.tmp/rocketclaw"
  chmod 700 "$scratch_root" || exit 1
  run_root=$(mktemp -d "$scratch_root/$run_kind-XXXXXX") || exit 1
  chmod 700 "$run_root" && printf '%s\n' "$run_root"
)
```

Verify `.tmp/` is ignored before writing there. An unsafe or unavailable scratch directory blocks the relevant launch; report the error and keep any diagnostics in the workspace.
