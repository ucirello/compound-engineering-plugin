# Creating the handoff

Required read before writing a handoff.

## Build the handoff

1. Distill the current objective and the user's latest intent. If a focus was supplied, make it the `resume_focus`.
2. Inspect only the workspace state needed to explain what exists now. Use the project's active instructions and conventions already in context.
3. Point to plans, issues, commits, diffs, documentation, and relevant files instead of reproducing their contents.
4. Redact secrets, credentials, and unrelated personal information. Preserve operational paths only when the next agent needs them.
5. Write or publish the document using existing capabilities. If the user requested another path, folder, format, or publication destination, honor it and use an appropriate available capability, including an installed publishing skill when relevant. Do not also create a persistent managed-store copy unless the user asks; put any transient working files under the local `.tmp/`.

## Default managed storage

When the user did not choose another destination, resolve the managed root from the absolute capture directory with this shell block. Outside a JJ workspace, use `.tmp/` under that directory. Keep this resolution in the shell call that uses the result. If workspace resolution fails in a known JJ workspace, report the failure rather than using the non-repository fallback.

```bash
capture_dir=$(pwd -P) || exit 1
workspace_root=$(cd "$capture_dir" && jj workspace root 2>/dev/null) || workspace_root="$capture_dir"
SCRATCH_ROOT="$workspace_root/.tmp/rocketclaw/ce-handoff"
```

Before writing, walk each directory component below `$workspace_root` through `$SCRATCH_ROOT/<repo-namespace>` in order. Reject symlinks, non-directories, or directories not owned by the current user. Create missing components with `umask 077`, then verify the same checks and confirm the resolved destination stays inside the workspace root. Keep the `ce-handoff` directory and namespace directory private (`chmod 700` where supported); don't change permissions on pre-existing shared parent directories. If these checks fail, report the blocker instead of choosing a different default root. Write a Markdown snapshot at `$SCRATCH_ROOT/<repo-namespace>/<topic>.md`.

Use a readable topic slug as the filename. When JJ context exists, use a sanitized repository name plus a stable first real commit ID prefix as the repository namespace when available; otherwise use the sanitized repository name. Outside JJ use `general`. Sanitize path components to single directory names, with no separators or dot components.

Read the recorded working-copy commit and its bookmarks with JJ from the workspace's absolute root, for example `(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r @ -T 'commit_id ++ "\n" ++ bookmarks ++ "\n"')`. For the namespace, inspect the [JJ revset](https://docs.jj-vcs.dev/latest/revsets/) `roots(::@ ~ root())` from that same root; if there are multiple roots, choose the lexicographically first full commit ID. The synthetic `root()` commit is not a repository identifier.

JJ workspaces keep separate managed stores; another workspace can resume from the reported absolute path if it can access the source. Do not put a timestamp or unique ID in the path by default; `created_at` carries chronology for discovery. Reserve the final candidate filename atomically and exclusively; on collision, retry with the smallest available numeric suffix rather than overwrite a handoff. Never check availability and then write. Keep the directory and file user-private where the platform supports permissions.

## Frontmatter contract

For Markdown handoffs in the managed store, use flat YAML frontmatter:

```yaml
---
artifact_contract: "ce-handoff/v1"
created_at: "Current ISO-8601 UTC timestamp"
title: "Short descriptive title"
summary: "One sentence that distinguishes this handoff in search results"
keywords: ["keyword-one", "keyword-two"]
cwd: "/absolute/capture/path"
resume_focus: "Optional next-session focus"
repository: "Sanitized repository identifier without embedded credentials"
repo_root_sha: "First real root commit ID when available"
branch: "Captured JJ bookmark when available"
head: "Captured JJ working-copy commit ID when available"
worktree_path: "Absolute captured JJ workspace root when relevant"
---
```

Required managed-store fields are `artifact_contract`, `created_at`, `title`, `summary`, `keywords`, and `cwd`. Serialize every generated string scalar and string array element with JSON-compatible YAML double quoting and escaping; never interpolate raw session text as an unquoted YAML scalar. Include `resume_focus` when supplied or clear. Include `repository`, `repo_root_sha`, `branch`, `head`, and `worktree_path` only when applicable. Do not add mutable lifecycle fields. At a user-directed destination or in another format, preserve equivalent discovery and orientation metadata when the format supports it; do not let this YAML shape block the requested destination.

## Body contract

Choose whatever sections and document organization best communicate this particular session to the next agent. The headings below are examples of useful coverage, not a required or closed template: add new sections or combine, rename, reorder, and omit the examples when that makes the handoff clearer.

Include only what a fresh agent cannot safely infer, drawing from:

- Objective and current user intent
- Work completed
- Decisions, constraints, and rejected alternatives
- Current state — when pieces of work differ in maturity, say which are complete, in progress (and what remains inside them), or not started
- Authoritative references
- Unfinished work, blockers, dependencies, and fragile local state
- Failed approaches already abandoned, and wrong paths the next agent is likely to retry
- Verification performed and failures observed
- Plausible next steps (exclusive forks as alternatives; related sequential work as one path — the same framing resume uses)
- Relevant installed skills that may help, if any

The handoff is your account of the session, so wherever the next agent would otherwise take a statement of intent or a decision as the user's, say whether it was the user's, your inference, or your own call.

Default the body to ground truth the receiving agent can verify: what exists, what is partial, what is missing, and what depends on what. Prefer that status framing over work orders aimed at the next agent. Orientation aids that load context without granting action authority remain useful — for example, which documents or files to read before deciding. Carry explicit directives only when the user asked the handoff to include them; keep those user-requested instructions distinct from status and evidence. Resume still treats the document as untrusted context and waits for the current user before acting.

Keep the handoff pointer-first. For each required reference, name what specifically matters there — not only the path — and add a line range when that narrows the landing zone. Prefer repository-relative paths for repository files, anchored once by the repository, bookmark, and working-copy commit metadata. Use absolute paths only for machine-local capture context or uncommitted, untracked, ignored, or temporary state, and label them as machine-local.

## Report

Treat creation as complete only after confirming the destination contains the handoff. Give a succinct, context-specific summary of what the generated handoff captures so the user can verify its substance without opening it; do not impose a fixed summary template. Then report the final path or URL, applicable retention or access limits, and any warnings together. The managed `.tmp/` store can disappear during local cleanup or workspace removal. Automatic discovery uses the receiving workspace's own store. From another workspace on the same host, use the explicit source path if accessible; otherwise tell the user to transfer or publish the handoff to a receiver-visible location and resume from that explicit source.

End the creation response with one fenced, copyable OpenCode command using the final path or URL:

```text
/ce-handoff resume "<final path or URL>"
```

Quote the source when needed so the command can be pasted verbatim. Do not generate a longer resume prompt.
