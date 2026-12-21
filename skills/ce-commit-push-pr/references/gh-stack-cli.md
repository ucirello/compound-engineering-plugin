# GitHub stack API for JJ-managed bookmarks

Use `gh api` with the verified host and base repository; run from the absolute JJ workspace root and set `GIT_DIR=$(jj git root)` per [Context](context.md). Do not use commands that check out, rebase, or push branches through the stack extension. The [upstream GitHub client](https://github.com/github/gh-stack/blob/main/internal/github/github.go) documents the API routes and payloads used here.

| Operation | REST endpoint | Result |
| --- | --- | --- |
| Capability check | `GET repos/<owner>/<repo>/stacks?per_page=1` | An array. A 404 means unavailable or inaccessible; it does not prove a PR is standalone. |
| Classify a PR | `GET repos/<owner>/<repo>/stacks?pull_request=<number>` | Zero matching stacks means standalone; exactly one verified matching stack supplies membership, order, and root. Ambiguous or failed lookups are residuals. |
| Read an explicit stack | `GET repos/<owner>/<repo>/stacks/<stack-number>` | `number`, `base`, and `pull_requests` in bottom-to-top order. Each entry includes PR number, state, draft status, and head ref/SHA. |
| Create a stack | `POST repos/<owner>/<repo>/stacks` | JSON `{"pull_requests":[<bottom-number>, <next-number>]}`, two or more existing PR numbers in order. |
| Append to a stack | `POST repos/<owner>/<repo>/stacks/<stack-number>/add` | Same JSON shape but only the new contiguous suffix above the verified top. |

For GET use `GIT_DIR=$(jj git root) gh api --hostname <host> '<endpoint>'`. For POST, pass a validated JSON body made of integer PR numbers using `--input <absolute-payload-path>` under the workspace's ignored `.tmp/`. Re-read the stack after every write or uncertain result, including a partial submission. Re-read individual PRs for exact head repository, bookmark and commit and check each immediate base. A successful push, PR creation, or command exit does not by itself establish stack membership.

For stack landing only, `ce-babysit-pr` owns the GitHub asynchronous stack-prefix API route under `posture:stack-land`; this skill never lands. Pass the verified remote stack identity and ordered PR scope to babysitting without relying on a local extension catalog. Never replace stack landing with per-PR merges.
