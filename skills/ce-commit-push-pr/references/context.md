# Repository context, bookmarks, and PR state

Gather before Step 1. Re-verify the bookmark, remote, and PR immediately before Step 3's push and Step 5's create. Each probe has its own exit status; never join independent probes or mask failure.

Resolve the absolute JJ workspace root (`jj workspace root` from the invocation directory), then set every repository command's cwd to that root. In shell examples, run each JJ probe as `(cd "$workspace_root" && jj …)`. For **every repository-scoped `gh` call in this skill and its references**, including fallback and stack calls, use this preamble in the same tool call, or obtain the backend path in a separate successful probe and pass `GIT_DIR` in the tool's environment:

```bash
cd "$workspace_root" || exit
GIT_DIR=$(jj git root) || exit
export GIT_DIR
# Run one gh command with the verified repository target.
```

When `gh` accepts a repository selector, pass the verified `[HOST/]OWNER/REPO` with `-R` or use the exact PR URL. A fork's PR lives in its **base** repository; its head bookmark lives in the **head** repository. Match those identities to verified fetch and push endpoints from `jj git remote list`; do not assume `origin` plays both roles.

| Probe (from the verified root) | Purpose |
| --- | --- |
| `jj status` and `jj diff -r @` | Snapshot working changes and inspect conflicts and files; separately inspect on-disk ignored/untracked content before any workspace transition |
| `jj log --no-graph -r '@ \| @-' -T 'commit_id ++ " " ++ bookmarks ++ "\n"'` | Inspect `@`, its parent(s), and bookmark candidates |
| `jj bookmark list --all-remotes` | Check exact local/remote bookmark targets, tracking, and divergence |
| `jj git remote list` | Establish base and head remote identities |
| `gh repo view -R <base-repo> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Verify the base repository's default branch; if unavailable, use only a documented and independently verified base |
| `gh pr list -R <base-repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner,headRefOid` | Resolve an open PR only once a non-empty head bookmark is known |

## Step 1: Resolve the bookmark and PR

JJ has no current branch. A feature bookmark can point at `@` or at a committed ancestor beneath unpublished work. In particular an empty `@` directly above a bookmarked tip is normal; inspect `@-` before deciding there is no feature bookmark or PR. Choose only an unambiguous bookmark and exact tip established by the invocation, history and tracking. Do not choose among divergent or equally plausible candidates by order.

- **On the default line with work:** use `references/branch-creation.md` for the base and unpushed history decision. The full workflow already authorizes a new feature bookmark; never push the default bookmark.
- **On the default line without work:** report no feature work and stop.
- **Unbookmarked feature work:** derive a meaningful unused bookmark name (use a non-conflicting suffix if needed) and create it at the verified commit in Step 3. Do not treat the default bookmark on a distant ancestor as the feature bookmark.
- **Existing feature bookmark:** continue without rewriting other authors' commits or moving another bookmark.

Pass only the bookmark name to `--head`; an empty name drops the filter and `<owner>:<branch>` silently fails to find fork PRs. Match returned entries by exact head repository (including host/owner), `headRefName`, and the expected remote tip. Do not match against an unpublished local tip. For an existing PR save its URL, body and exact head commit. Stop on ambiguity or mismatched commits rather than editing the wrong PR or creating a duplicate. **Only exit-0 `[]` on the correct base repo means no open PR**; a non-zero status is unknown (resolve auth/connectivity and re-check). `gh auth status` can help diagnose, but does not establish PR presence.

## Step 2: Conventions

Use the project's active instructions and multiple recent full commit subjects and bodies from the task-relevant verified history anchor. Follow the commit composition rules in `references/commit-and-push.md`; the PR title rules are separate, in `references/pr-description-writing.md`.
