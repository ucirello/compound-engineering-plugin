# Repository context, bookmarks, and PR state

Use [JJ's latest CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/) and [Git command comparison](https://docs.jj-vcs.dev/latest/git-command-table/). Resolve the absolute workspace root with `jj workspace root`; stop if this fails. Run every subsequent JJ command with that absolute root as its working directory, e.g. `(cd "$workspace_root" && jj status)`. All recipes in this skill assume that working directory.

Before **each repository-scoped `gh` probe or action**, set `GIT_DIR` from JJ in that same workspace: `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh …)`. If setup fails, stop rather than running without context. For a group of calls, the same verified cwd and exported environment may be reused. Preserve each command's exit status; do not mask errors with output pipelines. Use literal argv or safely quoted variables for dynamic values.

## Step 1: Resolve bookmark and PR state

- Use `jj status` and `jj diff --summary` for working changes. Inspect `@` and its parents with `jj log -r '@ | @-'`; inspect local and tracking bookmarks with `jj bookmark list --all-remotes` and match their exact commit IDs. JJ has no checked-out bookmark. Resolve the intended bookmark from the request and actual ancestry: a bookmark on `@` or its intended parent is typical, and an empty `@` directly above the pushed tip is normal. Verify a unique association before using it; stop on conflicting, divergent, or ambiguous candidates.
- Use `jj git remote list` and GitHub repo metadata to verify the head repository and push remote, and the base repository and fetch remote (they may differ on a fork). Resolve the base repo's default branch with `gh repo view -R <base-repo> --json defaultBranchRef --jq '.defaultBranchRef.name'`. If unavailable, inspect verified remote bookmarks for plausible default names and obtain confirmation if the default remains uncertain. Never silently choose another repository or push remote.
- When no feature bookmark exists and the full workflow is authorized, choose a meaningful unused feature bookmark name and create it at the intended tip during Step 3. On the default bookmark with work to ship, proceed to the default-base decision in `branch-creation.md`; on the default bookmark with no work, report and stop. Never publish directly to the default bookmark. Do not ask whether to create a feature bookmark.
- Once the feature name is known, use `gh pr list -R <base-repo> --head <branch> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner`. Pass the branch name only, never an empty string or `<owner>:<branch>`. Match the exact head repo, owner, and branch; verify individually by URL if needed. Stop when a returned list cannot be tied unambiguously to the intended head. Only an exit-0 empty array authorizes the new-PR path; a non-zero exit is unknown. Retain the URL and existing body for Step 4.

This snapshot is a hint. Re-verify the relevant exact bookmark tip, remote and PR state before a consequential push or create. Resolve auth or connectivity failures before treating any query as authoritative.

## Step 2: Conventions

Use the full-history message procedure in `commit-and-push.md` for change descriptions and for PR titles that serve as squash subjects. Resolve the history anchor from the task's verified base or feature ancestry.
