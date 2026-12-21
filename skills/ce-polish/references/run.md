# Prepare the live polish loop

This reference owns workspace safety, server startup, reachability, and browser handoff. It does not own the user's iterative polish decisions.

## Resolve the workspace

Resolve `workspace_root` with `jj workspace root` from the invoking directory, then run JJ commands from the absolute root of the workspace each command targets. Read the isolation and exact-target rules in `ce-worktree` and see the [JJ workspace reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Inspect `jj workspace list` and OpenCode session metadata first, and preserve existing workspace names and source bookmarks. A branch name means its JJ bookmark; require one verified commit. For a PR, resolve and verify its exact head, repository, and bookmark using the `ce-worktree` procedure. Run repository-scoped GitHub CLI calls from the intended workspace with `GIT_DIR=$(jj git root)`, for example:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr view "$pr" --json headRefOid,headRefName,headRepository,headRepositoryOwner,isCrossRepository)
```

If an existing workspace owns the requested feature, verify its registration, exact target alignment, and colocation (`jj git colocation status` from its absolute root). Use OpenCode's native session move when it is another workspace, then recheck the root and target there before continuing. Report and stop if its identity, alignment, or adoption cannot be verified. For a session already isolated, report a target or colocation mismatch; leave the existing isolation in place. With no argument, stay in the current workspace.

If no workspace owns an explicitly requested target and the session is in the primary workspace, verify the current working copy is empty and conflict-free and inspect untracked and ignored content for unrelated work that a move could disturb. Only then may you start a working-copy change on the exact feature commit with `(cd "$workspace_root" && jj new "$verified_head")`. Verify its sole parent afterward. Do not move the source bookmark, create another workspace for polish, or move uncommitted user changes.

Before edits or startup, verify the selected working copy belongs to the intended feature bookmark or verified PR head. An empty `@` with the exact feature commit as its sole parent is aligned; a bookmark need not point directly at `@`. Verify the repository default independently and stop if the target is the default, ambiguous, or cannot be tied to a feature. Preserve unrelated work and report any blocker.

## Resolve the start command

The commands below execute scripts bundled with this skill. For every self-contained shell call, run from the selected JJ workspace's absolute root and set `SKILL_DIR` to the absolute directory containing the loaded `ce-polish` `SKILL.md`; shell state does not carry between calls.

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

Inspect the chosen port and select exactly one intended server instance before handoff. Reuse a process already serving that port only when evidence identifies it as the intended project server. Only when no intended instance is selected may the resolved command be launched in the background with the project's working directory and environment; that process becomes the selected instance. Keep its process or session handle and capture its output in a private directory created with `mktemp -d "$SCRATCH_ROOT/ce-polish-server-XXXXXX"`.

For server logs, live session state, and any diagnostic files, establish `SCRATCH_ROOT` using the verified absolute workspace root and its ignored `.tmp/`. For a standalone helper run outside JJ, use the invoking absolute project directory's `.tmp/`. Require `.tmp/` to be ignored in JJ (add the rule to `.gitignore` only with project authorization); report and stop if it is tracked or cannot be verified as ignored. Then prepare the scratch directory in the same shell as `mktemp`:

```bash
LOCAL_TMP="$workspace_root/.tmp"
SCRATCH_ROOT="$LOCAL_TMP/rocketclaw"
if [ -L "$LOCAL_TMP" ] || [ -L "$SCRATCH_ROOT" ] ||
   ! (umask 077; mkdir -p "$SCRATCH_ROOT") ||
   [ -L "$LOCAL_TMP" ] || [ -L "$SCRATCH_ROOT" ] ||
   [ ! -O "$LOCAL_TMP" ] || [ ! -O "$SCRATCH_ROOT" ] ||
   ! chmod 700 "$SCRATCH_ROOT"; then
  echo "unsafe scratch root: $SCRATCH_ROOT" >&2
  exit 1
fi
```

Report a scratch setup or allocation failure without falling back to global storage.

An occupied port that cannot be attributed to the intended project server remains an unresolved collision. Ask the user whether to stop that process, choose another port, or stop this run; never kill it or launch past it.

Resolve the selected instance's actual URL before handoff. The resolved port seeds `http://localhost:<port>` as the default candidate, but server output or a user correction replaces that candidate when it identifies a different URL. Attribute successful reachability at the resolved actual URL to the selected instance by probing for up to 30 seconds; a response from another process is not success.

- **Reachable:** use the browser-opening capability already exposed by OpenCode with the verified actual URL. If it has none or the handoff fails, print that URL; browser handoff is a convenience, not a gate.
- **Not reachable:** show diagnostics derived from the selected instance. Include the last 20 log lines only when this run launched it and owns those logs. Ask whether to correct the server URL or start configuration, or stop.

Do not continue into the polish loop unless reachability is attributed to the selected instance.

Tell the user:

```text
Dev server running on <verified-actual-url>
Browse the feature and tell me what could be better.
```
