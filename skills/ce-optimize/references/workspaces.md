# Experiment workspace lifecycle

Use native [JJ workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace) and OpenCode session tools. Resolve the source directory to an absolute path and run `jj workspace root` there; run subsequent JJ commands from the absolute root of the workspace they target. Use the run's verified optimization bookmark commit as the immutable batch base; do not use an unresolved name or the caller's working-copy changes as the base.

## Create and record

Detect existing isolation first. Adopt a harness-provided or previously recorded experiment workspace only after verifying its exact registered name, absolute path, ownership, base, and colocation from that workspace, and only within its lifecycle contract. Never reset the workspace or discard changes on retry. If verification fails, preserve it and report the blocker; do not repair another owner's workspace.

For each new experiment create a separate destination under `<workspace-root>/.tmp/ce-optimize/workspaces/`. Verify `.tmp/` is ignored in each relevant workspace before writing scratch data; if needed, have the user approve the project's ignore setup before using it. Choose an unused `optimize-<spec-name>-exp-<NNN>` workspace name and matching directory basename; on collision use the next numeric suffix. Before attempting creation, write and read back `<state-root>/exp-<NNN>-workspace.yaml` with the selected name, absolute destination, exact base commit ID, and run and experiment identities. Record the marker location and any closeout or recovery refs in that receipt as they become known. Check both `jj workspace list` and destination existence (including symlinks) in the surviving root. After an interrupted attempt reconcile both before retrying.

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Require affirmative colocation, the exact `jj workspace root`, the expected registration from the source, and `@-` equal to the recorded base with an empty initial `@`. Where a harness owns creation, request its supported colocated JJ workspace and perform the same verification; stop on incompatibility. Give workers the absolute destination, base, and scope; use the native session workspace/cwd option where supported, otherwise require explicit shell cwd and absolute file paths in the brief. Confirm the worker is editing the experiment workspace.

Copy configured shared files/directories into each workspace before measurement, preserving relative paths and copying absolute inputs by basename. Check source and resolved destination paths for containment (outside source inputs must be explicitly configured); expand only declared globs, and reject ambiguous matches, path escapes, symlink escapes and overwrites of unrelated content. Record provisioning paths and digests so the measured candidate can be verified and provisioning excluded from the kept change. If excluding a provisioning change alters the candidate being evaluated, repeat the required comparison before keeping. Put scratch under the experiment workspace's `.tmp/`; record result-marker locations outside the worker's mutable scope.

## Retire only authorized run-owned workspaces

Stop workers, leave the destination, and move any attached OpenCode session to a surviving verified workspace before removing the experiment. Verify exact ownership, registered name, and absolute path against the recorded identity; ensure no outstanding receipt, experiment, or session still references it. Use the harness owner's lifecycle contract for harness-owned isolation, with the same checks. Completion alone does not authorize removal.

For kept changes verify the exact integration on the optimization bookmark. Preserve recovery bookmarks for candidate revisions that must survive, copy result markers and required evidence to `<state-root>`, and read them back along with the durable log entry before retiring the workspace. Inspect `jj status`, `jj diff`, and conflicts, plus ignored and untracked content using filesystem inspection compared with JJ's file list; ignored or unsnapshotted files may not survive removal. Keep any workspace with unknown, unpreserved, or non-disposable content. Make recovery retention and optional bookmark deletion separate decisions; preserve best, archive and recovery bookmarks and refs still in use.

From the surviving workspace:

```bash
(cd "$workspace_root" && jj workspace remove "$name")
```

Verify both absence from `jj workspace list` and disappearance of the exact directory, even on a successful exit. If either check fails, preserve remaining state and report the blocker; do not force-delete files or fall back to another remover. Use `jj workspace forget` only when explicitly unregistering while preserving files.
