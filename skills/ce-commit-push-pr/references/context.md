# Repository context, bookmark, and PR state

Gather this before Step 1 and re-verify bookmark, remote, and PR state immediately before each push and PR create. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) and [bookmark guide](https://docs.jj-vcs.dev/latest/bookmarks/).

Run each probe as its own argv-form tool call with the command's working directory set to the target workspace's absolute root. For discovery run `jj workspace root` from the task directory, then set the working directory to the resulting root. Run `jj git root` there and pass its successful output as `GIT_DIR` only to repository-scoped `gh` calls in that workspace. If shell environment assignment is the available tool primitive, the bash example is `(cd "$workspace_root" && GIT_DIR="$(jj git root)" && export GIT_DIR && gh …)`; use one invocation at a time and keep probe exit statuses visible. Use explicit `-R <base-owner>/<repo>` (host-qualified where needed) for GitHub base-repository queries, including on forks. Commands in later references use this same context unless they name another absolute workspace.

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot the working copy and identify changes and conflicts. Check actual filesystem paths too when an operation could replace ignored or unsnapshotted files. |
| `jj diff --summary -r @` | Uncommitted paths in the working-copy change; a successfully empty result is normal. |
| `jj log --no-graph -r '@ \| @-' -T 'commit_id ++ " " ++ local_bookmarks ++ " " ++ remote_bookmarks ++ " " ++ empty ++ "\n"'` | Check the working-copy revision and its parent(s), local and remote bookmarks, and whether `@` is empty. |
| `jj bookmark list --all-remotes` and `jj git remote list` | Resolve the verified feature bookmark, the intended push remote, and the base repository remote. Run as separate probes. |
| `gh repo view -R <base-repo> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Verify the actual default branch if one was not provided by the resolved PR or project. Verify its exact remote bookmark in JJ; never guess a default when it cannot be resolved. |
| `gh pr list -R <base-repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRefOid,headRepository,headRepositoryOwner` | Find open PR candidates once the nonempty bookmark is known. Exit 0 with `[]` means no open PR; non-zero means **unknown**, never "none". Resolve auth/connectivity and recheck before writing. |

## Step 1: Resolve the bookmark and PR

JJ bookmarks name revisions, rather than attaching to the working copy. An empty `@` immediately above a bookmarked parent is ordinary. Inspect `@-` even when `@` has work so a feature bookmark or existing PR is not missed. For work extending a bookmark, establish its exact tip and prove that the selected commits belong to it. Do not select a bookmark merely because it is somewhere in the ancestry. If multiple candidates remain or the graph is conflicted, preserve the work and report the ambiguity. Pass only the branch name to `--head`; omit the probe altogether until a nonempty candidate is known. `owner:branch` silently fails to match in `gh pr list`.

- **Verified feature bookmark** — continue. When it exists only remotely, track that exact verified remote bookmark if the local name is unused; a collision needs resolution first.
- **Default bookmark with unpublished work** — take the fresh-base decision path in `branch-creation.md`. Never publish to the default bookmark from this workflow.
- **Default bookmark with no unpublished work** — report and stop.
- **No applicable bookmark, with unpublished work** — automatically create a new feature bookmark once its exact commit tip is verified. Derive a name from the change, check local and intended remote names for collisions, and use a non-conflicting suffix. No extra permission to create it is needed. With neither an applicable bookmark nor unpublished work, report and stop.

Match PR candidates by head repository, owner, and bookmark against the verified push remote. Confirm the exact current `headRefOid` separately from the local candidate tip (which can be ahead before a push). Use the uniquely matched PR URL and capture its body for composition. A nonempty list that is ambiguous or does not establish the intended head is not permission to create a PR; report the candidates. Repeat the match before consequential writes.

## Step 2: Conventions

Use the runtime commit composition procedure in `commit-and-push.md` for every new JJ description. Use the project PR conventions and the exact PR range in `pr-description-writing.md` for titles.
