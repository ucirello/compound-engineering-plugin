# Feature bookmark creation from the default branch

Use the absolute JJ workspace root and the verified base remote from `context.md`. A local default bookmark may be stale or contain commits the user meant to carry; a fresh fetch does not resolve that intent.

## 1. Fetch and verify the remote base

```bash
jj git fetch --remote "exact:$base_remote" --branch "exact:$base_branch"
```

Resolve `remote_bookmarks(exact:"<base-branch>", exact:"<base-remote>")` to one commit, record its full ID, and compare it with the verified local default tip (the working-copy parent when `@` holds uncommitted changes):

```bash
jj log --no-graph -r '<fresh-base-id>..<local-default-tip>' -T 'commit_id.short() ++ " " ++ description.first_line() ++ "\n"'
```

- **Empty output on success:** start at the verified remote tip.
- **Unpushed commits:** show the list and ask whether to carry those commits onto the feature or leave them on the default bookmark. Carry → keep the local default tip as parent. Leave → start from the verified remote tip and leave the local default bookmark and commits intact. In `mode:pipeline`, stop with the decision needed; never guess.
- **Fetch fails:** when the local default tip and its source relationship were already verified, keep that tip as the feature base and report that remote freshness and unpushed commits could not be checked. If the local base itself is uncertain, stop.

## 2. Keep working changes and create the feature bookmark

If the selected parent is already the parent of `@`, no working-copy move is necessary. Otherwise verify that `@` is a single-parent working change, is not a published/bookmarked tip, and has no descendants that would be moved. Inspect the changed paths between its parent and the selected parent and check for overlap with working changes, ignored/untracked files, symlinks or obstructing directories; protect excluded paths in particular. If any collision is possible or the workspace is conflicted, stop and ask about the affected paths (or return the blocker in `mode:pipeline`). Do not stash, reset or remove files. If safe, record a recovery reference to the original snapshot and use `jj rebase -s @ -o <verified-parent-id>` to move only the working change. Verify its content and parent afterward; stop on conflicts or unexpected changes without pushing.

Create only an unused feature bookmark at the selected parent with `jj bookmark create -r <verified-parent-id> -- <branch-name>`. Step 3 advances that bookmark to the last owned commit; leave the default bookmark in place.
