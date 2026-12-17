# Repository context, bookmark, and PR state

Gather this before Step 1 and re-verify the exact local tip, head remote and PR state immediately before pushing or creating a PR. Probe output is a snapshot.

Resolve `workspace_root` to the absolute path from `jj workspace root` in the selected workspace. Run every subsequent JJ command from there (shell `cd` or shell-tool working directory, not `jj -R`). Use separate calls and read each exit status. For every repository-scoped `gh` example in this skill, set its working directory and environment as follows; if `jj git root` fails or is empty, stop and diagnose it before invoking `gh`:

```bash
(cd "$workspace_root" && git_dir=$(jj git root) && test -n "$git_dir" &&
  GIT_DIR="$git_dir" gh repo view "<base-owner>/<repo>" --json defaultBranchRef --jq '.defaultBranchRef.name')
```

`GIT_DIR=$(jj git root)` scopes `gh` to this workspace's backend. Pass explicit base repository or PR URLs when on a fork. Treat shell examples as argument lists; pass externally supplied names as literal arguments, never interpolate them into shell source or unchecked revset syntax.

## Step 1: resolve bookmark and PR

- Read `jj status`, `jj diff --summary`, `jj log --no-graph -r '@ | @-'`, `jj bookmark list --all-remotes`, and `jj git remote list`. Match the task to a unique local feature bookmark and verified head remote by exact revisions, tracking, and repository identity. JJ has no current branch; inspect bookmarks on `@` and `@-`, including when `@` is empty, and verify ancestry for existing feature commits. A bookmark on a shared ancestor does not establish intent. Stop on competing candidates rather than guessing.
- Resolve the actual base repo from the project and remote identities, then its default bookmark from `gh repo view` as above. If metadata is unavailable, use a locally verified default (e.g. explicitly configured by the project); unresolved base is a decision, and blocks a pipeline. Verify push authority for the selected head remote independently. Never push the default bookmark directly.
- If there is work but no applicable feature bookmark, derive a conflict-free feature name and create it at the verified parent or existing feature tip, without switching workspaces. The full workflow already authorizes that. For work starting on the default, use `references/branch-creation.md`. No work on the default means report and stop.
- For the selected nonempty head name, query `gh pr list -R <base-owner>/<repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepositoryOwner`. Use the name only: an empty value removes the filter, and `<owner>:<bookmark>` silently produces `[]`. Confirm head repository identity as needed using `gh pr view` or the API. Select only the unique exact head repository and name match; unresolved or ambiguous candidates block mutation. Capture its URL and body for composition.
- Only exit-0 `[]` from the verified base means no open PR. A non-zero exit is unknown; diagnose auth/connectivity and recheck, never create based on that error. When the query returns same-named PRs from other forks, establish repository identity before deciding whether there is a match.

## Step 2: conventions

Determine the repository's actual message conventions via `references/commit-and-push.md`. For PR titles, apply the project PR contract first and inspect recent titles and history for the observed style; `references/pr-description-writing.md` owns composition.
