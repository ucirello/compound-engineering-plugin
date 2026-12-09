# GitHub stack commands for JJ bookmarks

Use [the `gh stack` CLI reference](https://github.com/github/gh-stack#commands). Jujutsu owns local revisions, bookmarks, and pushes. Repository-scoped `gh` commands always use the verified `GIT_DIR=$(jj git root)` context from `references/context.md`, with the correct GitHub host and base repository.

## Classify and verify by PR identity

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" gh api --hostname "$base_host" "repos/$base_owner/$base_repo_name/stacks?pull_request=$pr_number")
```

This is [the Stacks REST query used by the extension](https://github.com/github/gh-stack/blob/main/internal/github/github.go). A successful empty array means the PR is standalone. A unique entry with a matching PR member supplies the stack's `number`, `base`, and bottom-to-top `pull_requests[].number`; resolve each PR's base, head repo, head branch, head commit, and state independently before acting. Multiple memberships, a malformed response, an inaccessible repo, or a failed query are residuals. A 404 is not proof of a standalone PR.

## Link after publishing with JJ

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) && test -n "$GIT_DIR" && GIT_DIR="$GIT_DIR" GH_REPO="$base_repo" gh stack link --base "$trunk" "$bottom_pr_url" "$next_pr_url")
```

Use the explicit host/owner/repo as `base_repo`, also for fork stacks. Pass **the full PR URLs** in verified bottom-to-top order, including the existing members when extending a stack. Branch arguments can push implicitly; bare numbers may resolve ambiguously. Pre-verify each PR's expected base, membership, head, and draft state: linking can correct bases, so refuse an unexpected base instead of letting it retarget a PR silently. Supply no `--open`; readiness is set at PR creation or by explicit user intent, not by changing pre-existing drafts as a side effect. Query the stack again by PR identity after link to verify its order and state.

`gh stack link` is the extension's route for external bookmark managers such as JJ. It creates remote stack membership, not a local stack catalog. Do not depend on the locally checked-out branch for topology or use branch-switching, implicit-push, or rebase commands as substitutes.

## Landing

Never use `gh pr merge` on a managed member. `gh stack merge` accepts an explicit remote stack number or PR number, including when there is no local registration. Landing is owned by `ce-babysit-pr` under `posture:stack-land` with its existing authorization and readiness checks, or by the user.
