# GitHub stack API

The GitHub `gh stack` extension requires the Git executable. Use JJ for local layer construction and transport and `gh api` for remote registration. These endpoint and response contracts come from [the upstream stack client](https://github.com/github/gh-stack/blob/main/internal/github/github.go).

Use the absolute target workspace root and the verified GitHub hostname and base repository (`owner/repo`). `github_repo` below excludes the hostname.

```bash
GIT_DIR=$(jj git root) gh api --hostname "$github_host" --paginate --slurp "repos/$github_repo/stacks"
GIT_DIR=$(jj git root) gh api --hostname "$github_host" "repos/$github_repo/stacks?pull_request=$pr_number"
GIT_DIR=$(jj git root) gh api --hostname "$github_host" "repos/$github_repo/stacks/$stack_number"
```

The list and filtered lookups return arrays (combine all pages for the paginated probe). A successful empty filtered array proves the PR is standalone. A nonzero exit, including 404, does not prove that; check the authenticated repo and API support. For an existing stack use `.number`, `.base.ref`, `.open`, and `.pull_requests[]` ordered bottom to top. Verify each entry's `.number`, `.state`, `.draft`, `.merged_at`, `.head.ref` and `.head.sha` against its explicit PR metadata.

For a new stack, send at least two verified PR numbers in order. For an existing stack, append only the previously verified missing contiguous suffix, after re-reading the current membership. For example (numbers illustrative):

```bash
GIT_DIR=$(jj git root) gh api --hostname "$github_host" --method POST "repos/$github_repo/stacks" \
  -F 'pull_requests[]=101' -F 'pull_requests[]=102'
GIT_DIR=$(jj git root) gh api --hostname "$github_host" --method POST "repos/$github_repo/stacks/$stack_number/add" \
  -F 'pull_requests[]=103'
```

Re-read the returned stack number and check its entire order and exact heads. On a timeout, reread membership to determine whether the operation committed. An unfamiliar response, changed topology or permission denial is a residual; do not retry against a different target or attempt individual PR merges as a substitute.
