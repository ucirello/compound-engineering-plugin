# Optimization workspace lifecycle

Run every JJ command with its working directory set to the absolute root of the workspace it addresses. Discover the root structurally before running JJ and verify it with `jj root` there; do not use `-R` to stand in for the working directory.

## Select or create

Check for existing isolation before creating anything: inspect the active OpenCode session location, harness ownership, and JJ workspace registrations. Reuse a verified workspace under its existing name when it is suitable for the same run and role. Never rename, recreate, reset, or modify existing isolation just for naming or colocation. If isolation belongs to the harness, use its supported colocated JJ lifecycle and native session adoption. A harness that cannot provide or verify the required colocation or name is a blocker; do not bypass its authority.

When fresh isolation is needed, derive a meaningful kebab-case slug from the optimization task and role (include the experiment number for an experiment). Capture the local date once, prepend `YYYYMMDD-` once (normalize a caller-supplied name without double-prefixing), and use that same name for the registration and basename. Use an absolute destination under the source workspace's ignored `.tmp/rocketclaw/ce-optimize/workspaces/`. Check both registrations and filesystem paths (including symlinks); use `-2`, `-3`, etc. on collision. Persist and verify the selected name, absolute path, role, source root and exact base commit in `<state-root>/workspaces.yaml` before creating; reuse that identity across retries, resumes and midnight. Preserve source and PR bookmarks.

From the verified source root:

```bash
(cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$destination")
(cd "$destination" && jj git colocation status)
```

Require verified colocation and the expected registered name, path, and exact base before use. On resume, verify ownership and the recorded base; inspect existing edits and recovery evidence instead of clearing or overwriting them. Adopt the resulting location with OpenCode's native session/workspace capability when moving the active session; pass its absolute root to workers and use that root for their commands. For parallel experiments, each worker gets a separate workspace at the captured best revision; do not reuse the coordinator's active tree for someone else's edits.

Copy declared shared files and directories into each new experiment workspace as needed, checking containment and symlinks in sources and destinations, including nested entries. Preserve repo-relative paths; for a specifically declared absolute external file, verify the source and copy to its workspace-local basename only if the destination is unambiguous and does not overwrite other work. Use copies, never symlinks back to writable shared inputs. Do not integrate these inputs as experiment changes. Apply configured port isolation before measurement. Record workspaces and worker receipts in the ledger; recover only recorded or independently verified run-owned locations.

## Retire a disposable workspace

Only retire an authorized, run-owned workspace that is disposable and no longer referenced. Stop its workers, leave it, and adopt a surviving workspace if an OpenCode session is still there. Verify the exact registered name, absolute path, ownership and any required integration into the optimization bookmark. Keep best/archive/recovery bookmarks; create recovery references as needed. Copy required markers, measurements and other evidence to the ledger or another verified location outside the target and read them back. Inspect tracked changes, conflicts, untracked and ignored content; JJ snapshots working-copy state on removal but does not protect ignored or still-untracked content. Preserve unresolved, ambiguous, unrelated and non-disposable material.

Use the harness-owned lifecycle when applicable, requiring JJ-owned removal. On the direct native path, from the surviving absolute root:

```bash
(cd "$survivor_root" && jj workspace remove "$verified_name")
```

Verify both deregistration and disappearance of the directory, then record retirement in `workspaces.yaml`. On failure or incomplete removal, preserve what remains and report it; no force deletion or fallback. `jj workspace forget` only unregisters and preserves files. Bookmark deletion is a separate decision.
