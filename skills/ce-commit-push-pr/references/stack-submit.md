# Build and submit a JJ-backed PR stack

Use only when explicitly requested or configured. A standing preference can fall back to one PR when the work cannot be divided into independently reviewable layers; an explicit stack request remains required intent. Use `context.md` for absolute working directories, repository-scoped `gh`, and exact remote and PR identity checks.

## Probe and plan before editing

- Resolve the bottom parent to the verified default or the explicit parent PR/branch. For a PR, verify its base repository, head repository, bookmark and `headRefOid`; fetch the exact head branch from its matching remote and compare full IDs. Stop if the fork head cannot legitimately serve as a base in the target repository. Preserve the parent's bookmark.
- If resuming an existing stack, reconstruct its ordered topology from verified PR head/base relationships and JJ bookmark targets. Each upper PR must target its immediate parent's branch. Never adopt a different parent to make publishing succeed. Stop on multiple possible paths, divergent or missing remote targets, a named non-tip parent with existing children, or a stack manager's metadata that cannot be preserved through this route. A standalone parent remains untouched; only include it as an existing managed layer if its author and the requested scope support that.
- Inspect both committed history and the working change against the selected bottom parent. Use the smallest coherent linear layers in dependency order. Prefer existing commit boundaries; for unpublished work, group complete files where possible. Record the original tip, exact intended paths, layer base/head pairs and any exclusions before construction. Require callers to resolve ambiguous ownership or overlapping path splits rather than absorbing unrelated work.
- Resolve archival, monitoring and landing compatibility **before publishing**. Stack archival is blocked while there is no safe layer-aware archive route. An explicitly requested landing uses the documented `ce-babysit-pr` stack-land contract only when it supports this stack's verified topology; otherwise report the unmet capability before publishing. Do not turn a stack-land request into a stand-alone PR merge.

## Construct before Step 4

Reuse verified existing commit boundaries and their messages when possible. For a linear, unpublished working change, follow the exact-path `jj commit` flow in `commit-and-push.md` for each layer. Read `commit-message.md` before composing each new layer message; use the relevant verified parent history and retain known plan-unit context in syntax compatible with that history.

If prior unpublished commits need rearranging, keep a recovery bookmark at the original commit, and leave the source workspace and its unpublished content intact. Use a verified, explicitly colocated, run-owned workspace following `branch-creation.md` and `ce-worktree` requirements. For disjoint whole-file groups, materialize each group in dependency order from the recorded source revision with `jj restore --from <original-tip> --into @ -- <exact-file-filesets>` in the new workspace, then commit that layer by path. Reuse sound existing boundaries for files changed across layers; if their history cannot be preserved or split safely, stop. Do not rewrite published commits.

Create or reuse one uniquely verified feature bookmark at each layer tip, leaving the original and parent bookmarks where they were. Recheck linear ancestry, every layer diff against its immediate parent, and the complete stack diff against the intended original work. Confirm the top tree includes the intended changes and excludes unrelated edits. Stop on conflicts or any discrepancy.

## Submit in Step 5

Publish bottom to top. For each layer, apply the project publishing gate and the verified bookmark push rule in `commit-and-push.md`, then recheck PR presence for that head and repository. Create a missing PR with explicit `--repo`, `--base <immediate-parent-branch>` and `--head <head-branch-or-qualified-fork-head>` and the ordinary body-file flow. Compose the title/body using the verified local `<parent>..<tip>` comparison and the usual evidence/teaching decisions. Pass the explicit PR URL for any later refresh. Verify every created PR advertises the intended base and exact head repository, branch and commit. On a partial failure, retain and report the verified layer URLs and bookmarks; resume by rechecking them, never by creating duplicates.

Keep existing PRs' descriptions unless the invocation explicitly requested a rewrite or the user separately approved it. Never mark an existing draft ready without explicit authorization. Honor requested/project draft status on new PRs. Unready layers that prevent stack-wide monitoring are a residual; do not claim the stack is ready to land.

Report the ordered URL map and transfer monitoring from the bottom open non-draft PR with the verified layer scope and `posture:stack-ready`, or `posture:stack-land` only on explicit land intent and supported topology. Respect opt-out and draft boundaries. `ce-babysit-pr` owns any landing; never issue independent per-layer merges here.
