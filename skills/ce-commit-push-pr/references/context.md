# Context: workspace, bookmarks, and PR presence

Resolve the target JJ workspace and honor any existing session isolation and ownership. Run `jj workspace root` from the absolute target directory to establish the absolute workspace root. Run every subsequent JJ command with that root as its actual working directory. Stop if the target is not a JJ workspace; do not initialize, relocate, or adopt another one by inference.

All repository `gh` commands below and in this skill's references use this wrapper, even when targeting an explicit repository or PR URL:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)
```

Use argv arguments for substitutions; never interpolate a branch, path, or PR text into a shell program. Probe calls have separate exit statuses; save these when capturing output. Keep working files in the target workspace's `.tmp/`.

1. Gather `jj status`, `jj diff --summary -r @`, `jj log -r '@ | @-'`, `jj bookmark list --all-remotes`, and `jj git remote list`. Check both `@` and `@-`: an empty `@` directly above a bookmarked commit is normal. Identify the intended local bookmark, head remote/repository and base remote/repository from the request and verified tracking relationships. A uniquely associated bookmark on the current change, parent, or verified ancestor is usable only when the intended lineage is clear. With multiple plausible heads, a conflicted bookmark, or divergent changes, stop. An explicitly supplied PR identifies a candidate, but does not establish push access or local alignment.
2. Verify the base repository and its default branch with `gh repo view -R <base-repo> --json defaultBranchRef`. Fetch the exact branch from the remote whose URL matches the base repository. For verification fetches use `--config git.abandon-unreachable-commits=false` so a remote rewrite does not abandon local history. Verify the full commit ID of the fetched remote bookmark. Use the open PR's actual base, or the explicitly named base or parent for a new PR. If no base can be verified, ask for the intended one interactively or report blocked in pipeline mode.
3. For a known feature bookmark, query `gh pr list -R <base-repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,baseRefName,headRefName,headRefOid,headRepository,headRepositoryOwner,isCrossRepository`. Use the branch name alone: an empty name drops the filter, and `<owner>:<branch>` can silently return no results. Match the exact head repository and bookmark, including for forks. Ensure the response covers all candidates. If matches are ambiguous, stop. Only a successful query with an empty result or verified nonmatching head repositories proves absence; nonzero means unknown. Do not push or create while presence is unknown.
4. If no feature bookmark exists and the full workflow is shipping work, use `branch-creation.md`. If there is no work on the verified default and no eligible existing PR, report and stop. Description-only/update do not create bookmarks.

Treat the gathered state as a snapshot. Re-verify the target, head, remote and PR before pushing, creating or editing, and again before monitoring. If a read shows some other action has changed the expected state, stop and reconcile instead of mutating from stale data.
