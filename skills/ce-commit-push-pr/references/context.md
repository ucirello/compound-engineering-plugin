# Repository context, bookmarks, and PR state

Gather this before Step 1 and re-verify bookmark, remote, and PR state immediately before pushing and creating a PR.

Obtain the absolute target workspace root with `jj workspace root` from inside that workspace. Run **every** subsequent repository command with that absolute root as the tool's working directory (in shell, `(cd "$workspace_root" && jj ...)`). File arguments are workspace-relative. For **every** repository-scoped `gh` call in this skill and its references, use `GIT_DIR=$(jj git root)` from that same root. For example:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh repo view --json nameWithOwner,defaultBranchRef)
```

For argv-form tools, resolve `jj git root` separately, require a successful nonempty result, and pass it as `GIT_DIR` in the `gh` call's environment. Keep each probe separate and read its actual exit status. Do not invoke the Git executable.

## Step 1: resolve bookmark and PR state

- Inspect `jj status`, `jj diff`, and `jj log -r '@ | @-'`. An empty `@` on a feature tip is normal. Use `jj bookmark list -a` and inspect local bookmarks on the current change, its parent, and relevant ancestors. JJ does not have an active branch; identify the feature bookmark from task intent, ancestry and the tracked remote, not the first bookmark in the log. Multiple plausible bookmarks or a merge with uncertain lineage require a safe decision.
- Use `jj git remote list` and the task/PR's repository identity to resolve the base repository, push repository, and their exact remotes. Query the verified base repository with `gh repo view -R <base-owner>/<repo> --json defaultBranchRef`; if the base remains unresolved, ask or report a pipeline residual, never guess a ref.
- For unbookmarked work, create a feature bookmark automatically at the verified publication tip in Step 3, choosing a meaningful name and a non-conflicting suffix when needed. Do not ask whether to create it. On the default bookmark with work, follow `branch-creation.md` before Step 3 and never push the default bookmark directly. On the default with no feature work, report and stop.
- Once there is a verified feature name, run `gh pr list -R <base-owner>/<repo> --head <branch> --state open --json number,url,title,body,state,isDraft,headRefName,headRepositoryOwner,headRepository,headRefOid`. Pass the branch name alone, never an empty string or `owner:branch`. Match the exact head owner, repository and branch; do not take the first result. Ambiguous matches stop with the candidates. Keep the URL and body for Steps 4–5.
- Only exit 0 with `[]` from the base repo establishes that there are no open PRs for the queried branch. Non-zero means unknown; verify authentication or connectivity before attempting creation. A list containing only other forks' PRs is not proof of a matching PR; keep them out of the action and resolve any uncertainty before creating.

## Step 2: conventions

For change descriptions follow `commit-and-push.md`, including runtime inspection of task-relative JJ history. For PR titles, follow the project's PR conventions and `pr-description-writing.md`.

JJ reference: https://docs.jj-vcs.dev/latest/git-command-table/
