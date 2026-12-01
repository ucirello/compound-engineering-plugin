# Repository context, bookmarks, and PR state

Gather this before Step 1, and re-verify the bookmark, remote, and PR state before the Step 3 push and Step 5 create.

Resolve the absolute workspace root with `jj workspace root`. Run every later repository command with that root as its working directory, using the tool's working-directory parameter or `(cd "$workspace_root" && jj ...)`. For repository-scoped `gh`, capture `GIT_DIR=$(jj git root)` in that root, check that it succeeded, and pass the resulting value in each `gh` call's environment. In PowerShell, capture `jj git root`, check `$LASTEXITCODE`, and set `$env:GIT_DIR` for the `gh` calls, restoring its prior value afterward. Keep each probe independent, preserving its exit status; pass dynamic values as arguments rather than interpolating them into shell source. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).

| Probe | Purpose |
| --- | --- |
| `jj status` and `jj diff --summary -r @` | Working-copy changes and conflicts. |
| `jj log -r '@ \| @-'` and `jj bookmark list --all-remotes` | Working change, parent(s), bookmark candidates and tracking state. Inspect verified candidate revisions and their full commit IDs as needed. |
| `jj git remote list` | Resolve the remote and repository for the source branch and the PR base. Match host and owner/repo and check the actual push URL if a remote has one. |
| `gh repo view -R <base-owner>/<repo> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Default base branch; verify its remote bookmark before using it. |
| `gh pr list -R <base-owner>/<repo> --head <branch> --state open --json number,url,title,body,state,isDraft,headRefName,headRepositoryOwner,headRepository` | Check only after identifying a non-empty branch. Exit 0 with `[]` means no open PR; non-zero means unknown, so resolve auth/connectivity before creating. |

JJ has no checked-out branch. A feature bookmark may point to `@`, or to the parent of `@`, including when `@` is empty. Resolve it from caller intent, ancestry, remote tracking and PR head evidence. Inspect both `@` and `@-` before treating the work as unbookmarked. Do not pick arbitrarily among multiple candidates or advance a bookmark whose tip is not the intended ancestor. Stop and ask if still ambiguous; in pipeline return the ambiguity.

Pass only the branch name to `gh pr list --head`: an empty name drops the filter, and `<owner>:<branch>` can return an empty array even when the PR exists. Query the **base** repository even for fork heads. Match name and head repository/owner against the verified push target, never index 0; if the fork or exact PR remains uncertain, report the candidates and stop. Capture the matching URL and body for Steps 4 and 5.

## Step 1: Choose the feature bookmark

- **Unbookmarked feature work** — derive a feature name from the change content. Record a new bookmark at the verified committed starting tip (the parent for an unpublished working change); Step 3 advances it to the selected commits. Check local and target-remote names for collisions; use a non-conflicting suffix or ask if a safe name cannot be resolved. Invoking the full workflow already authorizes creating an unused feature bookmark.
- **Default bookmark with work** (working-copy changes or unpushed commits) — use the fresh-base decision in `branch-creation.md` before choosing the feature bookmark. Never push the default directly. With no work, report and stop.
- **Existing feature bookmark** — continue with that verified bookmark.

If the default-branch query fails, consider `main` only when the expected base remote confirms it and no evidence points to another default. Otherwise stop for an unresolved base; pipeline must never guess.

## Step 2: Conventions

Use the message instructions in `commit-and-push.md` before composing any change description. For PR titles, use the project's active PR-title instructions and observed conventions; see `pr-description-writing.md`.
