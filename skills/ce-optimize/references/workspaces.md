# Experiment workspace lifecycle

Use [JJ's workspace commands](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace). Run JJ from the absolute root of the workspace the command targets.

## Isolate and record

1. For a candidate, resolve the `optimize/<spec-name>` bookmark to exactly one commit and record its full commit ID as the experiment base. For a baseline or confirmation workspace, use the exact recorded revision that side must measure. Use the run ledger to detect existing isolation before creating anything. Reuse only isolation verified as belonging to this experiment and matching the recorded base, repository, absolute root and workspace name. Preserve its existing name. Recover existing edits and measurement markers before dispatch; never reset a workspace to retry. If its current state cannot be accounted for, stop and report it.
2. For a new experiment, capture the local date once and choose `YYYYMMDD-optimize-<spec-slug>-exp-<NNN>` using the spec's kebab-case slug. Use the same name for the workspace and the directory basename, under the source workspace's `.tmp/rocketclaw/ce-optimize/workspaces/`; verify `.tmp/` is ignored. Check registrations and the destination, including symlinks, and append `-2`, `-3`, etc. if either is occupied. Write and read back the planned name, absolute path, base and owner in `<state-root>/workspaces.yaml` before provisioning, and verify the registration before dispatch. Keep the chosen identity on retries and resumes, even across midnight. If creation has an ambiguous outcome, reconcile the registration and directory with that record before attempting any retry.
3. If the harness owns workspace provisioning, use its supported colocated JJ capability and verify the requested name, base and root. Adopt the workspace through the harness's supported session/worker mechanism. If the harness cannot meet the requirements, report the blocker without bypassing its lifecycle. For an agent-owned workspace:

   ```bash
   (cd "$workspace_root" && jj workspace add --colocate --name "$name" --revision "$base" "$absolute_destination")
   (cd "$absolute_destination" && jj git colocation status)
   ```

   Verify that the new workspace is colocated and its working-copy change is empty directly above the recorded base. Also verify colocation on reuse; report any incompatibility without renaming, recreating or modifying the existing workspace.
4. Copy source `.env*` regular files only when the destination does not already have them; copy configured shared files/directories to their same relative paths for independent measurement (including shared databases). Verify source and destination containment, including symlinks, and preserve tracked files and existing worker data; stop on an unsafe collision. Apply the configured per-experiment port parameters. Keep copied secrets and shared input outside the candidate diff.

## Retire an experiment

Use this procedure only for cleanup authorized by the approved experiment run. Completion does not authorize removal of a user's or harness-owned workspace; observe the harness's lifecycle authority and use its supported removal facility for workspaces it owns if it can satisfy the same checks.

1. Stop the workers first. Move any active harness session to a surviving workspace, and leave the target in all command contexts. Verify its exact registered name, absolute path and run ownership against the ledger and JJ's registration. Never remove unrelated, ambiguously owned or still-referenced workspaces.
2. Verify winner integration when required. Preserve recovery references and copy required evidence (including the result marker and any evidence not already persisted) outside the target directory and read it back. Inspect tracked changes, conflicts and ignored/untracked files. Removal snapshots the working copy but does not protect ignored or left-untracked files. Preserve non-disposable content and stop if anything cannot be verified or safely preserved.
3. From the surviving workspace run `(cd "$surviving_workspace_root" && jj workspace remove "$verified_workspace_name")`. Then verify both deregistration and disappearance of the exact directory; a deletion failure may only be a warning. On failure or partial cleanup leave remaining state intact and report the blocker. Do not force-delete or use a fallback remover. `jj workspace forget` is for unregistering while retaining files only.
4. Delete an experiment bookmark separately only if it is verified run-owned and no longer needed. Keep best, archive and recovery bookmarks and any references still needed for audit or resume.
