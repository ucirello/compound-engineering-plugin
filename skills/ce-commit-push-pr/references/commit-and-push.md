# Commit selected paths and publish the verified bookmark

Read `commit-message.md` before composing any new commit. For stacks, follow `stack-submit.md`; do not also publish the ordinary tip.

## Commit

Inventory the exact work and group whole files into up to three clearly distinct logical changes. Use one commit when grouping is ambiguous. Honor `exclude:<paths>` and leave unrelated work in the working copy. If selected and excluded work share a file or cannot be separated from already-committed ancestors, stop rather than publish them together. Include an already-known plan Implementation Unit ID only when the change maps to exactly one unit; express it in the locally conventional location and syntax. Do not go looking for a plan.

Inspect `jj diff --summary -r @` before each group. Confirm that rewriting `@` will not move other bookmarks or rebase unrelated descendants. If that cannot be guaranteed, preserve the source and use the owned workspace flow in `branch-creation.md`. If an intended new file was not snapshotted, verify its ownership and use `jj file track` with only its exact path, without `--include-ignored`. Then run `jj commit -m <composed-message> -- <exact-file-filesets>` with the message as a single argument. Use escaped `file:"..."` filesets for literal paths, especially when filenames resemble patterns. Never omit the filesets in a mixed working copy. Verify the resulting parent commit and remaining `@`: all and only the intended paths belong in this group. Repeat with the next group. A prior commit may be reused unchanged when it is the verified intended tip and included in the publication review.

## Publish

Resolve the exact candidate commit from the resulting lineage (`@-` after the final `jj commit`, even when `@` still has excluded edits). For an existing PR with no new authorized work, verify the intended bookmark against the PR and fetched head and skip the push; a clean workspace need not already be at that tip. Otherwise confirm all outgoing commits and their diff against the verified base and fetched remote head. Require a non-conflicted outgoing history without unrelated work. An existing remote tip must be an ancestor of the candidate; no history replacement is implied by this skill. Unknown, denied, rejected, or ambiguous push authority means stop; never try another destination or bypass a protection.

Apply the project publishing gate to that exact candidate. Re-check remote URL, local bookmark and its expected position, fetched remote head, and PR identity/presence. Move only the intended bookmark with `jj bookmark set <bookmark> -r <candidate>` when that is a verified forward move. Re-read it, then run `jj git push --remote 'exact:<head-remote>' --bookmark 'exact:<bookmark>'`. Do not push by working-copy revision or publish other bookmarks.

Treat a failed or inconclusive push as blocked. Fetch the exact head branch again and verify the fetched full ID equals the candidate before creating or updating a PR or handing it off. For an open PR, re-read its metadata and require `headRefOid` to equal that same ID. When there was no new work and the head is already pushed, do not push again; verify the same remote/PR identity and clean-head handoff conditions.
