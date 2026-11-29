# GitHub stack metadata for JJ-managed bookmarks

Manage the commit graph, bookmark moves, and transport with JJ. Use the GitHub Stacks API only for remotely verified PR membership and linking; it does not need a local stack catalog or a checkout. See the [GitHub stack client](https://github.com/github/gh-stack/blob/main/internal/github/github.go) for the endpoint and response contract. Run scoped API calls from the absolute workspace root; select the verified host (including enterprise installations) and use the base repository in the path:

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh api --hostname "$host" "repos/$base_repo/stacks?pull_request=$pr_number")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh api --hostname "$host" "repos/$base_repo/stacks/$stack_number")
```

An exit-0 `[]` for the exact PR filter means the PR is standalone. For a unique stack, read its ordered `.pull_requests[].number` bottom to top and verify each relevant PR with scoped `gh pr view`. Multiple matches, an incomplete response, or an error leave membership unknown. A 404 on a verified accessible repository means stacks are unavailable; an inaccessible repository or auth error is not that signal. Never interpret an error as “standalone.”

To link an entirely new stack, POST to `repos/<base-repo>/stacks` with a JSON object containing `pull_requests` (existing PR numbers in bottom-to-top order; at least two). To extend an existing stack, POST to `repos/<base-repo>/stacks/<stack-number>/add` with only the ordered new numbers. Store the JSON in a unique file under the workspace's `.tmp/` and pass it with `gh api --method POST --input <file>` under the same scoped environment. Recheck membership and exact base/head relationships immediately before the POST; bail out if that would change the chosen parent or retarget an existing PR without authority. On any failed or uncertain write, read the server state before attempting another mutation. Never infer success from exit status alone: read the resulting stack and verify its ordered membership.

Never use `gh stack checkout`, `init`, `add`, `submit`, or `sync` to manipulate JJ working-copy state. Never use `gh pr merge` on a managed stack member. Only an explicitly authorized `ce-babysit-pr` stack-land workflow or the user makes landing decisions.
