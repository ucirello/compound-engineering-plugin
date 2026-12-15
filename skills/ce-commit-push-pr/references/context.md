# Context and branch resolution

Obtain the absolute root with `jj workspace root`; stop if the target is not a JJ workspace. Run every subsequent command from that root. Resolve and verify `jj git root` separately, then pass its result as `GIT_DIR` on each repository-scoped `gh` call (equivalently, `GIT_DIR=$(jj git root) gh ...` once the root is known). On a fork, also use explicit `-R <base-owner>/<repo>` for base-repository queries and writes. Do not assume the base and head remotes are the same.

Run each probe separately with literal argv and inspect its exit status independently: `jj status`, `jj diff --summary`, `jj log -r '@ | @-'`, `jj bookmark list --all-remotes`, `jj git remote list`, and scoped `gh repo view --json defaultBranchRef`. Stop on dirty/conflicted state that cannot be safely separated, divergent bookmarks, or an ambiguous remote/branch. Do not guess a default branch after a failed probe; use independently verified project configuration or stop.

## Step 1: Resolve branch and PR state

- Use the verified bookmark at `@` or its applicable ancestor. An empty `@` directly above `@-` is ordinary JJ state: inspect the parent's bookmarks and select the exact intended feature head and remote before deciding there is no branch or PR. A nonempty `@` may hold unpublished work above that same bookmark. Multiple plausible bookmarks require disambiguation.
- For a default bookmark with work, follow `references/branch-creation.md`. With no feature work, report and stop. For genuinely unbookmarked work, derive a non-conflicting feature bookmark name from the changes and create it at the selected commit in Step 3. A full workflow authorizes this routine action; never advance the default bookmark.
- With a known feature name, query the verified base repository: `gh pr list --head <branch> --state open --json number,url,body,isDraft,headRefName,headRefOid,headRepository,headRepositoryOwner`. Use the branch name alone: `--head <owner>:<branch>` can return a misleading empty list; never query an empty name. Match the head repository, owner, and exact bookmark name, not array position. Stop if identity cannot be confirmed. Stale PR OIDs require re-verification before acting.
- Exit-zero `[]`, or verified results belonging only to other heads, means there is no matching PR. Nonzero exit means **unknown**: resolve authentication or connectivity and retry before treating it as absent. Keep the URL and body for an existing PR.

These probes are snapshots. Re-verify the exact bookmark, remote, and PR identity immediately before pushing and before creating or editing a PR. For a remote bookmark advanced by another writer, re-evaluate the range instead of overwriting their changes.

## Step 2: Conventions

Use the verified feature tip's ancestry for full-message history (see `commit-and-push.md`). Follow applicable project rules and observed syntax for commit messages and PR titles; for PR titles follow the description reference as well.
