# Repository context, bookmark, and PR state

Gather this before Step 1 and re-verify the workspace, bookmark, remote, and PR state immediately before each consequential step (push, create, edit, or monitoring handoff). See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

Resolve and record the absolute working root using `jj workspace root` from the intended target checkout. If it fails, stop. Run every subsequent JJ command from that absolute root (`workspace_root` below); `jj -R` alone does not change CWD. Run every repository-scoped `gh` command in this skill's references the same way, with the backend directory from that workspace:

```bash
(cd "$workspace_root" && jj status)
(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" gh repo view -R "$base_repo" --json defaultBranchRef)
```

Use separate tool calls for each probe so their exit statuses remain visible. In an argv-only host, first resolve `jj git root` with the tool's working directory set to `workspace_root`, then pass that verified value as `GIT_DIR` in the `gh` call's environment with the same working directory. Stop before calling `gh` if root acquisition fails; use explicit repo/host selectors when a fork or enterprise host is involved. Treat command arguments as literal data.

## Step 1: Resolve bookmark and PR state

1. Use `jj status`, `jj diff --summary -r @`, and `jj log --no-graph -r '@ | @-'` to distinguish working-copy changes from completed revisions. A clean working copy can be an empty `@` directly above the published commit; resolve `@-` and check its bookmarks before concluding there is no branch or PR. For a dirty `@` without a bookmark, inspect its parent for the feature bookmark before assuming this is new work. Require a unique intended line of history; an ambiguous parent set or conflicting work is a stop condition.
2. Use `jj bookmark list --all-remotes -r '@ | @-'` to find local candidates, `jj bookmark list --all-remotes <bookmark>` to resolve remote counterparts, and `jj git remote list` to match their URLs to the intended head and base repositories. The base repo and head repo may differ. A conflicted bookmark, multiple plausible feature bookmarks, or an unknown push destination is a blocker, not permission to take the first match.
3. Determine the base repo's default bookmark from its verified configuration or `gh repo view -R <base-repo> --json defaultBranchRef --jq '.defaultBranchRef.name'`. Use only a base verified for this repository; if the default is unresolved, ask in interactive mode or stop with a residual in pipeline mode.
4. Check open PR presence for a verified head branch with `gh pr list -R <base-repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner`. Pass only the branch name: an empty `--head` drops the filter, and `<owner>:<branch>` can yield an erroneous empty result. Match the exact head repo/owner and branch; if the results are ambiguous, stop and show candidates. Record the matching URL and body. Only an exit-0 empty result or verified absence of any matching head in a complete successful result means none; if the query reaches its result limit, verify that the full set was searched before declaring absence. A nonzero status is unknown: resolve auth or connectivity, then re-check before creating; never treat it as absence.

Choose the bookmark path:

- **Unbookmarked feature** — derive a nonconflicting feature bookmark from the intended change. Use `jj bookmark create <feature-bookmark> -r <verified-feature-tip>`; when only `@` has work, leave the bookmark at its verified parent initially and advance it to the owned commit in Step 3. Do not create another bookmark just because `@` is empty.
- **Default bookmark with intended feature work** — automatically create a feature bookmark via `references/branch-creation.md`. Invoking the full workflow already authorizes this routine step; this skill does not push to the default bookmark.
- **Default bookmark without feature work** — report and stop.
- **Existing feature bookmark** — keep it and continue.

## Step 2: Conventions

Use the runtime message guidance in `references/commit-and-push.md`. The PR title uses the repository's observed conventions and the outcome rules in `references/pr-description-writing.md`; a recent style sample never replaces the verified comparison range.
