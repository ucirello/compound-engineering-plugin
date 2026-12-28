# Repository context, bookmark, and PR state

Gather context before Step 1 and re-verify the bookmark, target commit, remote, and PR state before each consequential action.

Resolve the absolute workspace root with `jj workspace root`; if it fails, report and stop. Use this root as the working directory for **every** repository command. This rule applies throughout the skill and all its references. Examples without an explicit `cd` assume the shell tool sets its working directory to that absolute root. For every repository-scoped `gh` command (including stack and help probes), obtain `GIT_DIR` with a successful `jj git root` in that workspace. Supply that exact value in the process environment or run `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)` after confirming the lookup succeeds. Use a single argv-form command for each probe; where shell syntax differs, use the tool's working-directory and environment support or equivalent host syntax. Check each command's own exit status.

| Probe | Purpose |
| --- | --- |
| `jj status` and `jj diff --summary -r @` | Working-copy changes and conflicts |
| `jj log --no-graph -r '@ \| @-' -T 'commit_id ++ " " ++ bookmarks ++ "\n"'` | Working-copy commit, parent(s), and associated bookmarks |
| `jj bookmark list --all-remotes` and `jj git remote list` | Bookmark tracking and remote repository identity |
| `gh repo view -R <base-owner>/<repo> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Default branch of the verified base repository |
| `gh pr list -R <base-owner>/<repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner` | Open PR candidates for a nonempty verified bookmark |

## Step 1 detail: resolve bookmark and PR state

JJ bookmarks do not follow the working copy automatically. Check `@` and its parent(s); an empty `@` directly above a bookmarked commit is routine. Resolve the intended bookmark from the explicit request, graph, and tracking information. A working change on top of a uniquely associated bookmark can still belong to that bookmark. For a series of unbookmarked commits, inspect their ancestry and the requested target; never assume the nearest bookmark is the publishing bookmark. Require a unique target; stop on a conflicted bookmark or ambiguous work, remote, or history instead of moving a bookmark by guesswork.

- **Unbookmarked work** — automatically choose a non-conflicting feature bookmark name from the change content. Create it against the exact owned committed tip when that tip is ready; never publish a dirty `@` wholesale just to get a named bookmark.
- **Default bookmark with work** — automatically choose a feature bookmark and use `branch-creation.md` before committing. Never move or push the default bookmark as the feature. With no feature work, report and stop.
- **Existing feature bookmark** — continue after verifying the intended work is based on its tip and resolving its publishing remote. On forks, the push remote and the base repository can differ.

Pass the bookmark/branch name only to `--head`: an empty value drops the filter, and `<owner>:<branch>` can silently return `[]`. Only exit 0 with `[]` against the verified base repository means no open PR; a non-zero exit means **unknown** (auth, connectivity, or unavailable `gh`). Resolve unknown state before acting, and re-check immediately before create. In a nonempty list, match the exact head repository, owner, and branch, never the array's first result. Stop if the result is ambiguous. Record the matching PR's URL and body for Steps 4–5.

## Step 2 detail: conventions

Use active project instructions and recent history for PR-title conventions. For every new JJ description, read the commit-message guidance in `commit-and-push.md` before composing, including when a stack layer or archival commit is the only new change.
