# Resolve the workspace, bookmarks, remotes, and PR

Find the target workspace's absolute root with `jj workspace root` from within that workspace. Execute every subsequent repository operation from that root: `(cd "$workspace_root" && jj ...)`. Scope **every** repository-specific GitHub CLI call in this skill and its references as `(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && export GIT_DIR && gh ...)`. Command names in prose use this same convention. Pass dynamic arguments as literal argv, and keep probe exit statuses separate. A failed probe is unknown state. Keep all scratch files under the workspace's ignored `.tmp/`.

| Probe | Purpose |
| --- | --- |
| `jj status` and `jj diff --summary -r @` | Snapshot and inventory local changes and conflicts (including newly tracked files); also inspect filesystem content outside the snapshot before any tree-changing operation. |
| `jj log -r '@ \| @-'` and `jj bookmark list --all-remotes` | Resolve current work, nearby bookmarks, remote tracking, and full commit IDs. An empty `@` immediately above a bookmarked parent is normal. |
| `jj git remote list` | Match fetch/push remotes by actual repository URL. Resolve the head and PR base repositories independently on forks. |
| `gh repo view --repo "<base-repo>" --json defaultBranchRef --jq '.defaultBranchRef.name'` | Resolve the base default unless the user or project specified a different base. Verify the named ref on the matching remote. |
| `gh pr list --repo "<base-repo>" --head "<bookmark>" --state open --json number,url,body,isDraft,headRefName,headRefOid,headRepositoryOwner,headRepository` | Resolve open PR presence using the remote bookmark name alone. |

## Step 1: Resolve the publication line

Find the single intended local feature bookmark at `@`, at its parent, or on the verified line of work identified by this invocation. Do not infer a push target from the nearest unrelated ancestor. A bookmarkless change or work on the default bookmark gets a named feature bookmark automatically; follow `branch-creation.md` for the base decision. Stop if there is no work or if the publication target, scope, or push authority is uncertain. Never push the default bookmark. Read project and user conventions before choosing the feature bookmark name. Check both local bookmarks and remote heads for name collisions.

An exit-0 PR query returning `[]` means no open PR; a nonzero exit means unknown (check auth or connectivity, then re-run before creating). A nonempty result requires an exact head repository and bookmark match. Candidate PRs from other forks sharing the branch name do not prove either identity or absence; if the result cannot establish the intended PR, stop and show candidates. Preserve the matching PR's URL, body, draft status, and head SHA.

## Step 2: Establish conventions

Read project instructions for paths, publication gates, branch names, commit descriptions, and PR titles. For commit descriptions, use the history-based process in `commit-and-push.md`. A style sample is separate from the exact range under review or being published.
