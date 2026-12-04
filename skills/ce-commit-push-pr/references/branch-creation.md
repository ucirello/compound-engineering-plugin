# Feature bookmark creation from the default

Keep the local default bookmark intact. Resolve the base repository and remote from `context.md`, and run each JJ command from the target workspace's absolute root.

## 1. Fetch the exact default bookmark

```bash
(cd "$workspace_root" && jj git fetch --remote "exact:$base_remote" --branch "exact:$base")
```

Resolve both the fetched `<base>@<base-remote>` and the current local default tip to full commit IDs. Separate the working-copy change from the committed tip; an empty `@` directly above the local tip does not add work.

## 2. Decide what to carry

Use `jj log --no-graph -r '<remote-base-id>..<local-default-tip-id>'` to identify commits on the local default that are not in the fresh base. With none, start from the fresh base. With commits, show the list and ask whether to carry them forward by starting from the local default tip, or leave them on the local default and start from the fresh base. In pipeline mode, report the unresolved choice instead of guessing. Never move or rewrite the local default to implement either choice.

## 3. Prepare the feature change

If the selected start is already the working-copy change's sole parent, use it directly. Otherwise, compare the incoming tree against the current parent and inspect the actual filesystem for changes, conflicts, ignored files and other unsnapshotted files that could collide. Check path ancestors and excluded or otherwise unrelated work too. On a collision or uncertainty, stop and surface the specific blocker (without a question in pipeline mode). Do not stash or remove the files.

For a clean copy, start with `(cd "$workspace_root" && jj new <verified-base-id>)`. To carry a nonempty, unbookmarked draft on the new base, record its full ID and recovery reference first, then use `(cd "$workspace_root" && jj rebase -r @ --onto <verified-base-id>)` only after verifying that it will not move unrelated descendants or bookmarks. Keep the recorded draft and report any conflicts rather than publishing through them. If `@` is itself bookmarked or is not the expected single-parent draft, preserve it and stop if there is no verified safe move. Create the feature bookmark at the final committed tip per `commit-and-push.md`.

## Fetch failure

If fetch fails but the exact local default tip is known and safe, prepare the feature from that tip without moving the default and report that base freshness was not verified. Do not claim to have ruled out unpushed local commits. Publishing still requires the remote, head, and PR checks in Context and the publishing gate.
