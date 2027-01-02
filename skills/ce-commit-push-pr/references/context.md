# Resolve workspace, bookmark, and PR state

Resolve the absolute workspace root with `jj workspace root`. From there, run each JJ probe as a separate argv-form call with `cwd=workspace_root` (shell examples use `(cd "$workspace_root" && jj ...)`). Never invoke the Git executable. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/) and [bookmark guide](https://docs.jj-vcs.dev/latest/bookmarks/).

Every repository-scoped `gh` call in this skill and its references runs from that same root with `GIT_DIR` set to the successful output of `jj git root`. Obtain it in a separate argv-form call; stop if it fails. Shell equivalent for scoped calls:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh repo view --json defaultBranchRef)
```

Keep each probe separate and use its exit status. Do not pipe, chain, or group the snapshot probes in ways that obscure individual failures.

| Probe | Information |
|---|---|
| `jj status` and `jj diff --summary -r @` | Working change, changed files, and conflicts. Check filesystem paths for ignored or unsnapshotted work before changing the working copy. |
| `jj log --no-graph -r '@ | @-'` and `jj bookmark list --all-remotes` | Working change, parent(s), candidate local and remote bookmark names and targets. |
| `jj git remote list` | Configured remote URLs. Verify which remote is the PR base and which writable remote is the head. |
| `gh repo view -R <base-owner>/<repo> --json defaultBranchRef` | Base repo's default branch. If unavailable, use a verified project default, never a guessed name. |
| `gh pr list -R <base-owner>/<repo> --head <bookmark> --state open --json number,url,title,body,state,isDraft,headRefName,headRepository,headRepositoryOwner` | Open PR candidates. Use the verified bookmark name only. |

## Step 1: Resolve the bookmark and PR

Use an explicitly named bookmark only after verifying it belongs to this change and intended head repository. JJ does not have a single checked-out branch. Inspect `@` and `@-`, including an empty `@` above the published commit. A bookmark on `@-` can identify the feature with an uncommitted child, too. Resolve ambiguity from task intent, ancestry, tracked remote bookmarks, and PR evidence. If several candidates cannot be distinguished, stop and report them. Never issue a PR lookup with an empty `--head`.

In the full workflow with unbookmarked work and a clear parent, select a unique feature bookmark name without asking. Create it on the last intended commit in Step 3 with `jj bookmark create "<feature-bookmark>" -r "<verified-feature-tip-id>"`. When the identified bookmark is the default, work goes through `branch-creation.md`; with no work, report and stop. Do not create a bookmark for a description-only or update request. Check the selected name for a collision on both the local and intended remote repository, including a PR from the intended head repository; never adopt unrelated work to reuse a name.

An exit-0 empty PR list means no open PR; a non-zero result means unknown. Check auth/connectivity and re-check; do not create a duplicate after an unknown result. Query the base repository explicitly on a fork. `--head` accepts a branch name, not `<owner>:<branch>`. Match the exact head repository and bookmark, verify with `gh pr view` as needed, and stop on an ambiguous match. Record the URL and body for any rewrite. Treat snapshot output as a hint: re-check the bookmark, remote and PR before pushing or creating.

## Step 2: Determine style

For change descriptions, follow the full runtime composition procedure in `commit-and-push.md`, including reading the Go guide and comparing several full JJ descriptions at the actual task history anchor. PR title style comes from the PR instructions and `pr-description-writing.md` and does not prescribe a commit-message template.
