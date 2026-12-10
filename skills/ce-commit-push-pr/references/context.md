# Repository context, bookmark, and PR state

Gather this before Step 1 and re-verify the bookmark, remote, and PR state immediately before a push or PR create. Treat probe output as a snapshot. Use separate argv-form probes and retain each exit status. Resolve the absolute root with `jj workspace root`; run every subsequent JJ and repository-scoped GitHub CLI command from that root. See [JJ for Git users](https://docs.jj-vcs.dev/latest/git-experts/) and the [CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

Verify `jj git root` succeeds before running repository-scoped `gh`. For every repository-scoped `gh` command in this skill and its references, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. With an argv-form runner, resolve `jj git root` in a separate call with `cwd=workspace_root`, require success, and pass the result as the `GIT_DIR` environment variable for the `gh` call with the same `cwd`. On a fork, target the verified base repository explicitly with `-R <base-owner>/<repo>` (include the hostname for Enterprise). Resolve the head remote separately via `jj git remote list` and match the repository identity, not just its name.

1. `jj status`, `jj diff -r @`, and `jj log -r '@ | @-'` expose working-copy changes and parents. Inspect bookmarks via `jj bookmark list -a`; JJ has no current branch. Resolve the intended feature bookmark from the user's intent and the actual tip/ancestry, inspecting `@-` as well when `@` is empty or is a working child of the candidate. For multiple plausible bookmarks, establish the exact target before acting.
2. Resolve the default branch with `gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` on the verified base repo. If unavailable, use an explicitly established default and verify the matching remote bookmark via JJ; otherwise stop rather than guessing. Use `jj git fetch --remote <base-remote> --branch <base>` to refresh it when needed, and resolve `<base>@<base-remote>` to a single commit.
3. When there is an intended head bookmark, run `gh pr list --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner` on the base repo. Pass the bookmark name only; `--head <owner>:<bookmark>` is unsupported and an empty filter can list unrelated PRs. Exit 0 with `[]` is no open PR. Non-zero is **unknown**: resolve auth or connectivity and recheck before creating. Match exact head repository and bookmark among results; disambiguate multiple candidates before acting. Record the matched URL and body. For an explicit PR ref, look up that exact ref on its base repo instead.

## Step 1: resolve bookmark and PR state

- **No feature bookmark:** In the full workflow, choose a nonconflicting name from the change content without asking. Create it on the verified selected publish tip after Step 3 isolates the requested files; never put excluded edits under the bookmark. Skip empty-head PR queries until the name is known.
- **Default bookmark with work:** Automatically choose a feature bookmark and follow `references/branch-creation.md` in Step 3. Never push the default bookmark directly. With no pending work, report and stop.
- **Feature bookmark:** Continue with the verified result. Do not advance unrelated or conflicted bookmarks.

## Step 2: conventions

Resolve project instructions. For change descriptions, use the runtime history comparison and Go guidance in `references/commit-and-push.md`. For PR titles, follow the project's PR-title conventions and the title step in `references/pr-description-writing.md`.
