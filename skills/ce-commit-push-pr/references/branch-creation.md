# Feature bookmark creation from the default bookmark

Run the commands below from the absolute source workspace root, per `references/context.md`. Capture the original local default tip and working change before fetching so a tracking update does not obscure local work.

## Decision flow

### 1. Fetch the verified remote base

```bash
(cd "$workspace_root" && jj git fetch --remote "$base_remote" --branch "exact:$base")
```

Resolve the exact fetched `<base>@<base-remote>` to a commit ID; if fetching fails, use the fallback below. A successful fetch without the verified base is an unresolved target: stop.

### 2. Check for unpushed commits on the local default

Inspect `jj log --no-graph -r '<fetched-base-id>..<original-local-default-id>'` from `workspace_root`. The range excludes the working-copy change.

- **Empty:** choose the fetched base.
- **Nonempty:** show the commits and ask whether to carry them onto the feature bookmark or leave them on local `<base>`. Carry → choose the original local default tip. Leave → choose the fetched base. Keep the original commits under the local default bookmark or a verified recovery bookmark if fetching affected the local tracking target. In pipeline mode return the decision as a residual without guessing.

### 3. Create the feature bookmark

If the working copy is already based on the selected base, create the feature bookmark there. If `@` itself holds the local default bookmark and is the selected completed base, leave it in place and use `jj new <selected-base-id>` for subsequent work. If a bookmarked `@` has changes that have to be separated from the default tip, stop unless the owned changes can be isolated without moving or rewriting the default bookmark or affecting unrelated paths. Never include a dirty `@` in a push simply because a bookmark points there.

If a working-copy change must move, inspect its exact paths and the target tree before switching parents. Preserve any unrelated tracked or ignored work: stop on an overlapping path, unresolved conflict, unrelated change that would be affected, or an unverified target. With a single verified mutable working-copy change and no colliding paths, preserve the original state and move that change with `jj rebase -r @ -o <selected-base-id>`; with an empty tip, use `jj new <selected-base-id>`. Confirm the exact new parent, work, and conflict status before proceeding. If the operation cannot be performed safely, report the blocker; do not stash, reset, or remove colliding paths.

```bash
(cd "$workspace_root" && jj bookmark create "$feature_bookmark" -r "$selected_base_id")
```

The commit step advances only the new feature bookmark to the last verified completed revision.

## Fetch failure fallback

Create the feature bookmark from the captured local default tip only if that local tip and its relation to the work are unambiguous. Skip the unpushed-commit comparison without a fresh remote base. Report that base freshness could not be verified. This local fallback does not waive verification before the later push or PR creation.
