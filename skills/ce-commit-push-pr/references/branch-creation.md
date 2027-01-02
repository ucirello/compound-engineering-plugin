# Feature bookmark from the default branch

Run these commands from the target absolute workspace root. Local `<base>` may contain stale or intentional unpublished commits; do not silently carry or drop them.

1. Fetch the exact verified base branch from the actual base remote:

   ```bash
   (cd "$workspace_root" && jj git fetch --remote "<base-remote>" --branch "exact:<base>")
   ```

   Resolve the resulting `<base>@<base-remote>` to its full commit ID. If fetch fails, preserve the current local lineage and report that freshness was not verified. Use that lineage for local preparation only; unresolved remote or push state still blocks publishing. A successful fetch without the expected branch is not a verified base.
2. Compare the verified remote base with the local default bookmark using `jj log -r '<verified-remote-base-id>..<local-default-id>'`. If empty, select the verified remote base. Otherwise show the local-only commits and ask whether to carry them onto the feature or leave them on the local default bookmark. Carry → select the verified local default tip. Leave → select the verified remote base. In `mode:pipeline`, report unresolved base decisions without asking or guessing.
3. Leave the default bookmark in place. When `@` is a mutable, unbookmarked child holding the working patch above the default, preserve its patch and rebase only that child onto the chosen base if needed with `jj rebase -r @ --onto "<verified-base-id>"`. Check the incoming path changes against ignored/unsnapshotted files and unrelated tracked work first, and stop on a collision, unresolved conflict, unexpected descendants/bookmark ownership, or a dirty state you cannot preserve. Never stash, discard, or overwrite colliding work; report the blocker without asking in `mode:pipeline`. When there is no patch to transfer, create the working change with `jj new "<verified-base-id>"` only if needed. If the default bookmark itself points at `@`, preserve it; do not commit or rebase that bookmarked change as though it were an unbookmarked patch.
4. After committing the selected files, create the unique feature bookmark at the last intended commit with `jj bookmark create "<feature-bookmark>" -r "<verified-feature-tip-id>"`. Verify the resulting target and leave the default bookmark and any residual changes intact.
