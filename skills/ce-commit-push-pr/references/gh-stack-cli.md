# GitHub stack operations for JJ-managed layers

Use the [GitHub Stacks REST API reference](https://github.github.com/gh-stack/reference/rest-api/) for topology and linking. The stack lives on GitHub; bookmarks and commit construction stay in JJ. Run repository-scoped `gh` with `GIT_DIR=$(jj git root)` from the target absolute workspace root as described in `context.md`. Use the verified GitHub host and base repository explicitly.

## Resolving the stack

Use scoped `gh api --hostname "<host>" "repos/<owner>/<repo>/stacks?per_page=1"` to probe availability. A `404` can mean unavailable stacks or inaccessible repository, so check repo identity and access first. To identify membership, query `repos/<owner>/<repo>/stacks?pull_request=<n>`, then read `repos/<owner>/<repo>/stacks/<stack-number>` for the verified ordered `pull_requests` array, trunk and head refs. Cross-check each relevant PR with `repos/<owner>/<repo>/pulls/<n>` for exact head repository, SHA, immediate base, author and draft status. A successful empty membership result means standalone; an error is unknown. The stack's trunk differs from an upstack PR's immediate base.

Use read-only probes rather than `gh stack checkout` or a local stack inferred from the backend checkout. Do not use `gh stack init`, `add`, or `submit` to manipulate JJ's working-copy state or publish refs.

## Linking after push and PR creation

Verify the PR chain before any stack mutation. New stack: `POST repos/<owner>/<repo>/stacks` with `{"pull_requests":[<bottom-number>,<next-number>]}` in bottom-to-top order (at least two PRs). Existing stack: `POST repos/<owner>/<repo>/stacks/<verified-stack-number>/add` with only the new suffix in order. Use `gh api --method POST --input "<absolute-request-file>"` with a JSON request file under the workspace's ignored `.tmp/`. Re-check membership before each write and after incomplete responses. Never relink unchanged layers, detach a PR from another stack, or silently insert after a different parent. If the requested topology cannot be represented safely, return a residual.

## Landing

Hand off `posture:stack-land` only for explicit land intent. Pass the verified host, base repository, stack number, bottom open non-draft PR URL, and per-layer pushed-head context. `ce-babysit-pr` owns landing under its `references/stack.md` and `references/stack-commands.md`: after revalidating the stack and settling the bottom-most open layer, it submits GitHub's asynchronous REST merge for that PR and expected head OID, records and follows the exact merge request on resume, and reconciles the surviving layers through JJ only after a fresh host read confirms `MERGED`. An accepted or queued request is not a merge. Preserve draft, readiness, and human decision gates; the publisher does not issue a merge command.
