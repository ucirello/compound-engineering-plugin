# Repository context, bookmark, and PR state

Run from the target JJ workspace's absolute root (`jj workspace root`). Issue probes separately and inspect each exit status. In POSIX, scope **every** repository `gh` call as `GIT_DIR=$(jj git root) gh …`. First verify `jj git root` succeeds; never invoke `gh` with an empty or stale root. On PowerShell get the same value in a separate call, verify success, set `$env:GIT_DIR` for that call, and restore its prior value afterward. Pass `-R <verified-base-owner>/<repo>` to select the base repo explicitly when needed, particularly on forks, or use the exact PR URL.

| Probe | Purpose |
| --- | --- |
| `jj status` and `jj diff --summary` | Working-change and conflict state |
| `jj log -r '@' -r '@-'` and `jj bookmark list --all-remotes` | Working change, parent(s), and local/remote bookmark candidates |
| `jj git remote list` | Remote URLs; verify base and head repository identities and the intended push remote |
| `GIT_DIR=$(jj git root) gh repo view -R <base-owner>/<repo> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Default bookmark name on the base repo |
| `GIT_DIR=$(jj git root) gh pr list -R <base-owner>/<repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner` | Open PR candidates for the exact bookmark name |

Use the PR query only after the intended bookmark is known: an empty `--head` drops the filter. Pass the bookmark name only; `<owner>:<branch>` can silently return `[]`. Match the actual head repository, owner and bookmark rather than picking the first result. If selection is ambiguous, report candidates and stop. Only exit-0 `[]` against the verified base repo means no open PR; non-zero means unknown (check auth/connectivity), and a nonempty result with unrelated heads is not permission to create. Record the URL and body from the verified entry. Re-verify the bookmark, remote, and PR state immediately before pushing or creating.

## Step 1: Resolve the working tip and bookmark

`@` is a working-copy change, not a branch. When it has a single parent, inspect `@-` for its bookmark and remote association, including when `@` is empty. If the working copy is already described or bookmarked, inspect that state too; don't snapshot unrelated changes into the published head. Resolve the exact tip against the actual task and repository; stop on ambiguous heads, conflicts, or unknown push authority. Use the repository's documented remote default when authoritative; if the scoped default query fails, verify a known default candidate against actual remote bookmarks or ask instead of guessing. In pipeline mode report unresolved targets.

- **No feature bookmark:** automatically choose a unique name from the change content for full workflow; no extra approval is needed. Verify it does not collide with a local or push-remote bookmark. Attach it only to the finalized feature tip (Step 3). Preserve existing history and unrelated changes.
- **On default bookmark with work** (uncommitted, unpushed, or no upstream): create a feature bookmark instead; follow `references/branch-creation.md`. Never advance or push the default bookmark in this workflow.
- **On default bookmark with no work:** report and stop.
- **On a verified feature bookmark:** continue without renaming it.

## Step 2: Conventions

Use project instructions and recent history for PR title style. For commit messages follow the full runtime comparison in `references/commit-and-push.md`, including for stack and explainer commits.
