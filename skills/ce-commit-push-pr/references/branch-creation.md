# Feature bookmark creation from the default line

Record the exact local base and the working change before fetching. Fetch only the verified default branch from its base remote, then resolve its full current remote commit:

```bash
(cd "$workspace_root" && jj git fetch --remote "$base_remote" --branch "$base_branch")
(cd "$workspace_root" && jj log --no-graph -r "$remote_base_id..$local_base_id" -T 'commit_id.short() ++ " " ++ description.first_line() ++ "\n"')
```

The IDs in the comparison must be verified full IDs, not inferred from `@` after the fetch. If the range is empty, use the fresh remote base. If local base commits are absent from the remote, show the list and ask whether to carry them onto the feature bookmark or leave them at the local default bookmark. Carry → use the recorded local base. Leave → use the verified fresh remote base. Preserve the local default bookmark in either case. Never silently choose; in `mode:pipeline`, report the unresolved decision rather than guessing.

If the fetch fails, use the verified original local base only when it is unambiguous and project gates permit publishing from it. Report that freshness and the unpushed-default comparison could not be verified. A successful fetch with an unresolved remote/base target is uncertainty, not this fallback.

To move uncommitted work to a different verified base, first inspect the target tree and paths changed from the current parent for collisions with all working changes and on-disk ignored/untracked content (including file/directory and symlink collisions). Preserve a recovery reference for the original revision; stop if the working change has conflicts, another bookmark or unrelated descendants would move, or excluded paths could change. Rebase only the intended working change, not the default bookmark:

```bash
(cd "$workspace_root" && jj rebase -r @ -o "$verified_base_id")
```

Recheck the resulting parent, paths and conflicts. On a collision or uncertain result, preserve the working state and report it; do not stash, reset or remove files. In `mode:pipeline` return the blocker without asking. When no rebase is needed, leave `@` as found. Step 3 creates the feature bookmark on the verified final selected commit, never on an excluded remainder.
