# GitHub stack operations from JJ

Use the [GitHub Stacks REST API](https://github.github.com/gh-stack/reference/rest-api/) through repository-scoped `gh api` for remote topology and submission. Use JJ for all local history and branch transport. The `gh stack` extension's local operations assume a Git checkout and can move branches or the working tree; its local catalog does not describe a stack managed through JJ. An installed extension is not needed for these API calls. Run from the absolute root and set `GIT_DIR` as in `references/context.md`; on Enterprise also pass the verified `--hostname`. In the examples, `repo` is the verified base `owner/repo`.

```bash
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh api "repos/$repo/stacks?per_page=1")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh api "repos/$repo/stacks?pull_request=$pr_number")
(cd "$workspace_root" && GIT_DIR=$(jj git root) gh api "repos/$repo/stacks/$stack_number")
```

The first read probes availability. An unavailable endpoint or an authorization/network failure is a residual; do not infer that a parent is standalone. On a successful filtered lookup for a verified PR, an empty array means standalone; a single stack gives ordered `pull_requests` and the stack base. Multiple results, mismatched membership, or a stale head require disambiguation. The PR resource's own `.base.ref` is its immediate PR base, not the ultimate `.stack.base.ref`. Compare both the GitHub membership and exact branch tips with the intended topology before writes.

To create a stack, `POST repos/$repo/stacks`; to extend, `POST repos/$repo/stacks/$stack_number/add` with the new members only. Both take a JSON body of `{"pull_requests":[...]}` with verified integer PR numbers in bottom-to-top order. Write that JSON under the workspace's ignored `.tmp/` and pass it with `gh api --method POST <endpoint> --input <absolute-json-path>` using the same scope. A new stack requires at least two PRs. An extension must attach to the actual current top; a different parent changes review scope, so stop rather than redirecting. After a failed or uncertain response, read back membership before any retry. Never substitute a sequence of ordinary PR merges for the stack landing operation; `ce-babysit-pr` owns that operation when explicitly authorized.
