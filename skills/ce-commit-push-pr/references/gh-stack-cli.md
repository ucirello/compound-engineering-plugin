# GitHub stack discovery and registration

The [GitHub Stacks REST API](https://github.com/github/gh-stack/blob/main/docs/src/content/docs/reference/rest-api.md) manages GitHub stack membership. JJ owns local bookmarks, commits and push operations; do not check out branches or delegate repository mutation to the stack extension.

Set the working directory to the absolute JJ workspace root and supply `GIT_DIR=$(jj git root)` to each repository-scoped `gh` call. Use the verified base repository and its actual host, specifying `--hostname "$base_host"` for `gh api`.

## Classify by PR and read topology

```bash
gh api --hostname "$base_host" "repos/$base_repo/stacks?pull_request=$pr_number"
```

Require a successful authenticated response. An empty array means standalone; one stack object identifies the managed stack; conflicting results or an API failure are unresolved. Probe `GET repos/<base-owner>/<repo>/stacks?per_page=1` for availability before any branch or PR write. A 404 may mean unavailable or inaccessible: verify repository access before classifying it.

For a managed stack, use `GET repos/<base-owner>/<repo>/stacks/<stack-number>`. The `pull_requests` array is in bottom-to-top order and supplies number, state, draft, merged state and head ref/SHA. Read each relevant PR for its full head repository, base branch and author. When a specific parent was named, only extend it if it is the verified top; never silently move to the top.

## Create or extend a stack

Use ordinary `gh pr` commands to create or update the PRs with explicit bases, then register their membership:

- New stack: `POST repos/<base-owner>/<repo>/stacks` with `{"pull_requests":[<bottom-number>,<next-number>,...]}` (2–100 PRs bottom to top).
- Existing stack: `POST repos/<base-owner>/<repo>/stacks/<stack-number>/add` with the ordered **new** PR numbers only. Re-read the verified stack before appending and stop if it no longer matches the expected prefix.

Put the JSON request in a file under local `.tmp/`; pass it to `gh api --method POST --input "$request_file"` with the explicit endpoint and host. Afterward re-read the stack and compare the ordered membership and heads to the plan. On an ambiguous response, re-read before retrying, and only apply a proven missing suffix; a divergent stack or an unverified state is a residual. Do not unstack or replace another stack to work around a conflict.

Landing uses the remote stack merge workflow in `ce-babysit-pr`, under `posture:stack-land` or explicit user action. Never merge an individual managed layer with `gh pr merge`.
