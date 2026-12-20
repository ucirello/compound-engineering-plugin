# Creating the handoff

Required read before writing a handoff.

## Build the handoff

1. Distill the current objective and the user's latest intent. If a focus was supplied, make it the `resume_focus`.
2. Inspect only the workspace state needed to explain what exists now. Use the project's active instructions and conventions already in context.
3. Point to plans, issues, commits, diffs, documentation, and relevant files instead of reproducing their contents.
4. Redact secrets, credentials, and unrelated personal information. Preserve operational paths only when the next agent needs them.
5. Write or publish the document using existing capabilities. If the user requested another path, folder, format, or publication destination, honor it and use an appropriate available capability, including an installed publishing skill when relevant. Do not also create a persistent managed-store copy unless the user asks; a publishing capability may use its ordinary transient working files.

## Default managed storage

When the user did not choose another destination, resolve `HANDOFF_DIR` in the target workspace's absolute directory. Outside a JJ workspace, use the absolute current directory as `workspace_root`. If JJ workspace detection fails unexpectedly, report the error rather than writing elsewhere.

```bash
# In a JJ workspace, starting from its absolute root:
workspace_root=$(cd "$workspace_root" && jj workspace root) || exit 1
HANDOFF_DIR="$workspace_root/.tmp/rocketclaw/ce-handoff"
```

Use the same `HANDOFF_DIR` assignment outside JJ. In a repository, verify `.tmp/` is ignored before writing there; if it is not, ask for a destination or authorization to add the ignore entry. Before creating anything, check each existing component below `workspace_root` for symlinks, unexpected ownership, or an unusable path. Stop on an unsafe component or a permission failure and ask for another destination. Create missing directories under a `077` umask and keep the managed handoff directory and files user-private where supported.

Write a Markdown snapshot at `$HANDOFF_DIR/<topic>.md`, using a readable topic slug. Each workspace has its own managed store. Do not put a timestamp or unique ID in the path by default; `created_at` carries chronology for discovery. Reserve the final candidate filename atomically and exclusively; on collision, retry with the smallest available numeric suffix rather than overwrite a handoff. Never check availability and then write.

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
repo_root_sha: "Repository root revision ID when meaningful"
branch: "Relevant verified JJ bookmark when available"
head: "Captured JJ commit ID when available"
worktree_path: "Absolute JJ workspace path when relevant"
---
```

Required managed-store fields are `artifact_contract`, `created_at`, `title`, `summary`, `keywords`, and `cwd`. Serialize every generated string scalar and string array element with JSON-compatible YAML double quoting and escaping; never interpolate raw session text as an unquoted YAML scalar. Include `resume_focus` when supplied or clear. Include `repository`, `repo_root_sha`, `branch`, `head`, and `worktree_path` only when applicable. Do not add mutable lifecycle fields. At a user-directed destination or in another format, preserve equivalent discovery and orientation metadata when the format supports it; do not let this YAML shape block the requested destination.

Keep the optional field names for `ce-handoff/v1` compatibility. Capture the actual relevant JJ revision, including the working-copy revision when the handoff depends on it, and distinguish that revision from any associated bookmark in the body. Omit optional values you cannot verify; do not use JJ's synthetic root as a repository identifier. Run JJ queries with the target workspace's absolute root as their working directory.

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

Keep the handoff pointer-first. For each required reference, name what specifically matters there — not only the path — and add a line range when that narrows the landing zone. Prefer repository-relative paths for repository files, anchored once by the repository, bookmark, and revision metadata when available. Use absolute paths only for machine-local capture context or uncommitted, untracked, ignored, or temporary state, and label them as machine-local.

## Report

Treat creation as complete only after confirming the destination contains the handoff. Give a succinct, context-specific summary of what the generated handoff captures so the user can verify its substance without opening it; do not impose a fixed summary template. Then report the final path or URL, applicable retention or access limits, and any warnings together. Managed `.tmp/` storage is local and can disappear with workspace cleanup. Automatic discovery uses the receiving session's own managed store; from another workspace use the explicit path if accessible. If the receiver cannot access it, tell the user to transfer or publish the handoff to a receiver-visible location and resume from that explicit source.

End the creation response with one fenced, copyable OpenCode command using the final absolute path or URL:

```text
/ce-handoff resume <source>
```

Quote the source when needed so the command can be pasted verbatim. Do not generate a longer resume prompt.
