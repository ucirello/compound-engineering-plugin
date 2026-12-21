# Repository context, bookmarks, and PR state

Run JJ and repository-scoped GitHub CLI commands from the target workspace's **absolute** root. Set the shell tool's working directory there or use `(cd "$workspace_root" && jj ...)`. Obtain `GIT_DIR` via `jj git root` in that same directory before calling `gh`, e.g. `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh ...)`; if the root probe fails, stop rather than silently using another checkout. For argv-based tools, resolve `jj git root` separately and pass the successful result as the environment value. Keep probes separate and read each exit status. See [JJ's Git command comparison](https://docs.jj-vcs.dev/latest/git-command-table/) and [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

For discovery fetches, use `jj git fetch --config git.abandon-unreachable-commits=false` with a verified remote and exact bookmark filter. This avoids abandoning local changes as a side effect of discovering remote state. After fetching, recheck local and remote bookmark targets before any later mutation.

| Probe | Purpose |
| --- | --- |
| `jj workspace root` | Resolve the exact workspace root; failure blocks local operations. |
| `jj status`, then `jj diff --summary -r @` | Inspect working-copy changes, conflicts and paths. Check disk separately for ignored and untracked content. |
| `jj log -r '@ \| @-'` and `jj bookmark list --all-remotes -r '@ \| @-'` | Inspect exact IDs and candidate local/remote bookmarks; `@` can be an empty working-copy change directly above the actual feature or PR head. |
| `jj git remote list` | Match fetch and push remotes to their actual host/owner/repository. Distinguish the PR base repo from the push destination. |
| `GIT_DIR=$(jj git root) gh repo view -R <base-repository> --json defaultBranchRef --jq '.defaultBranchRef.name'` | Resolve the base repository's default bookmark. If unavailable, use explicit project/caller base information or ask for a base; pipeline stops rather than guessing. |
| `GIT_DIR=$(jj git root) gh pr list -R <base-repository> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner,headRefOid` | Probe with a verified, nonempty bookmark name only. Only exit 0 and `[]` proves no open PR; non-zero means unknown. |

## Step 1: Resolve bookmark, remote, and PR

- On an established feature bookmark, keep that bookmark and its verified push remote. Resolve the relationship by ancestry, tracking and task intent; a bookmark on `@-` can identify the branch even when `@` has further owned work. If candidates disagree or are conflicted, stop rather than choose a bookmark on proximity alone.
- With task work and no feature bookmark, automatically choose a descriptive, unused bookmark name; an authorized full workflow already authorizes branching. Check the local and intended remote names for collisions; suffix or stop rather than moving an unrelated bookmark. With work above the default bookmark, follow [branch creation](branch-creation.md) before placing the feature bookmark. Never move or push the default bookmark. If the default bookmark has no task work, report and stop.
- If no verified nonempty bookmark exists yet, defer the PR probe; an empty `--head` would list unrelated PRs. On forks always target the base repo explicitly and pass only the bookmark name to `--head`; `<owner>:<bookmark>` can silently return `[]`. Match host, head repository (including owner), and bookmark; do not pick index 0. If results contain competing or unproven heads, stop and show the candidates. An exact match supplies the PR URL, body and head commit.

Before a push, PR create/edit, or monitoring handoff, re-verify the relevant bookmark names, commit IDs, remotes and PR state. A non-zero PR query remains unknown even when the earlier snapshot was empty. Stop on a denied action, ambiguous destination, or unknown push authority; never retarget a push or retry a denial to get around the restriction.

Confirm the effective push URL as well as the fetch URL; if the remote list does not establish whether a push URL differs, inspect the backing repository's remote configuration as data, including applicable URL rewrites. Do not infer transport credentials from a similarly named remote. A successful push to the same exact destination in this run is strong evidence for handoff; otherwise use verified authorization for the actual pushing identity. `gh` API access alone does not establish transport push permission.

## Step 2: Conventions

For commit messages, use [the composition instructions](commit-and-push.md#compose-each-message). For PR titles, use the project's title conventions and the PR description reference.

## When isolation is needed

Use `ce-worktree` only when the workflow authorizes isolation. Reuse verified existing isolation under its existing name, respecting the harness's lifecycle and session location. Do not rename or recreate it to enforce a new-workspace rule. If the existing isolation cannot meet a required capability, report the blocker.

For a new `ce-worktree` workspace, capture the local creation date once and select `YYYYMMDD-<meaningful-kebab-case-slug>` from the task, PR or revision. Normalize caller names without adding a second date prefix. Use the same name for the workspace and the destination basename under the owned local `.tmp/` parent. Check both registrations and destinations; append `-2`, `-3`, etc. for real collisions, and keep the chosen identity across retries or resumes. Keep source and PR bookmarks unchanged. From the source workspace's absolute root the native creation is `jj workspace add --colocate --name <chosen-name> --revision <verified-base> <absolute-owned-destination>`. Verify the registered name, absolute path, base, and `jj git colocation status` from the new workspace root. If the harness owns creation, use and verify its native capability; do not bypass it if the required name or colocation is unsupported.

Retire an isolated workspace only when authorized and proved run-owned. Stop its workers, move any active harness session to a surviving workspace, verify the exact registered name/path, preserve required evidence and recovery refs outside the target, and prove integration when required. Check tracked changes, conflicts, ignored and untracked files; never remove unrelated, still-referenced, or non-disposable work. Respect harness lifecycle ownership. From the surviving absolute workspace root use `jj workspace remove <verified-workspace-name>`, then verify both deregistration and directory disappearance. If incomplete, report and preserve the remaining state; do not manually delete it. `jj workspace forget` is for unregistering while keeping files.
