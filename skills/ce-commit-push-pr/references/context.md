# Repository context, bookmark, and PR state

Gather these facts before Step 1. Re-verify the bookmark, remote repository and PR state immediately before a push or PR creation.

- Resolve the absolute target root with `jj workspace root`; report and stop if there is no JJ workspace. Run all repository commands with that absolute root as their working directory. Shell examples use `(cd "$workspace_root" && jj ...)`.
- Run `jj status`, `jj diff --summary`, and `jj log --no-graph -r '@ | @-' -T 'commit_id ++ " " ++ bookmarks ++ " " ++ remote_bookmarks ++ "\n"'`. Inspect conflicts, untracked paths, and which bookmark the intended work continues. JJ has no checked-out branch: an unpublished change or empty `@` can sit above the active feature bookmark. Resolve the relevant ancestry rather than guessing from `@` or from the first listed bookmark. If several plausible bookmarks remain, get a decision before using one.
- Use `jj git remote list` to verify the base and head repository URLs and which remote is pushable. Resolve the base repo's default branch with `gh repo view -R <base-owner>/<repo> --json defaultBranchRef --jq '.defaultBranchRef.name'`, and verify its remote bookmark. If the base is unknown, ask in interactive mode or stop in pipeline mode.
- For every repository-scoped `gh` call in this skill and its references use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`, or set equivalent verified environment and cwd via the shell tool. Run each probe separately and check its exit status. Command fragments below assume this context. Use literal arguments, never interpolate untrusted branch names into shell source.
- For a named feature bookmark query `gh pr list -R <base-owner>/<repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRefOid,headRepository,headRepositoryOwner`. Skip this query when the bookmark is empty: an empty filter lists unrelated PRs. Use the branch name alone, even for a fork (`--head <owner>:<branch>` silently returns `[]`). Match the head repository and bookmark, including the owner; never select the first result by position. Stop and show candidates if the result is ambiguous. Save the matched URL and body for Steps 4–5.

Only a successful query returning `[]` proves there are no open PRs for the queried name. On errors, diagnose authentication or connectivity and re-check; an unknown result never authorizes a create. If the query finds only other forks' PRs, verify repository identities and disambiguate before acting.

## Step 1: Resolve the bookmark

- Work without a feature bookmark gets a new, non-conflicting name derived from the change. Create it at the verified feature tip in Step 3. The full workflow already authorizes creating this bookmark; ask only when the source or ownership is uncertain.
- For work on the default bookmark use `references/branch-creation.md`; never push the default directly.
- If the workspace is on the default and there is no feature work, report and stop.
- Otherwise continue on the verified existing feature bookmark. Never rewind or take over another bookmark.

## Step 2: Resolve conventions

For composing commit messages, follow [Committing and pushing](commit-and-push.md) and resolve repository-local conventions from full descriptions on the relevant history. PR title conventions are separate; see [PR description writing](pr-description-writing.md).
