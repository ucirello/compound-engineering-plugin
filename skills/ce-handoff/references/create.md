# Creating the handoff

Required read before writing a handoff.

## Build the handoff

1. Distill the current objective and the user's latest intent. If a focus was supplied, make it the `resume_focus`.
2. Inspect only the workspace state needed to explain what exists now. Use the project's active instructions and conventions already in context.
3. Point to plans, issues, commits, diffs, documentation, and relevant files instead of reproducing their contents.
4. Redact secrets, credentials, and unrelated personal information. Preserve operational paths only when the next agent needs them.
5. Write or publish the document using existing capabilities. If the user requested another path, folder, format, or publication destination, honor it and use an appropriate available capability, including an installed publishing skill when relevant. Do not also create a persistent managed-store copy unless the user asks; keep any transient publishing files under local `.tmp/` as below.

## Default managed storage

When the user did not choose another destination, use `<base>/.tmp/rocketclaw/ce-handoff/<repo-namespace>/<topic>.md`. In a JJ workspace, resolve `<base>` with `jj workspace root` from the absolute current directory; run subsequent JJ commands from that absolute workspace root. Outside JJ, use the absolute current directory. Use the no-repository path only when no JJ workspace exists, not when workspace lookup fails for another reason. In JJ, ensure `.tmp/` is ignored before writing; if it is not, explain the blocker and ask for an ignored destination or authorization for the ignore change. Do not fall back to a system-wide temporary directory.

Before writing, check each existing path component beneath `<base>`: reject symlinks, non-directories, components not owned by the current user, and resolved paths escaping `<base>`. Create missing directories with `umask 077` and keep the handoff subtree user-private (directories `0700`, files `0600` where supported). Do not loosen permissions on existing directories or use an unsafe or unwritable path; report the blocker and ask for another destination.

Use a readable topic slug as the filename. In JJ, use a sanitized repository name (not the workspace basename) plus a stable root-commit prefix as the repository namespace; otherwise use `general`. Separate workspaces have separate local stores; their metadata can identify the same repository without assuming the stores are shared. Do not put a timestamp or unique ID in the path by default; `created_at` carries chronology for discovery. Reserve the final candidate filename atomically and exclusively; on collision, retry with the smallest available numeric suffix rather than overwrite a handoff. Never check availability and then write.

For the root-commit prefix, use the first real root in the working-copy history, not JJ's synthetic all-zero root. From the absolute workspace root, use `jj log --ignore-working-copy --no-graph -r 'children(root()) & ::@' -T 'commit_id ++ "\n"'`; if multiple roots are returned, sort their full IDs and take the first. If none is available, use the sanitized repository name alone and omit `repo_root_sha`.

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
repo_root_sha: "First root commit when available"
branch: "Captured JJ bookmark when available"
head: "Captured JJ working-copy commit ID when available"
worktree_path: "Captured JJ workspace path when relevant"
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

Keep the handoff pointer-first. For each required reference, name what specifically matters there — not only the path — and add a line range when that narrows the landing zone. Prefer repository-relative paths for repository files, anchored once by the repository, bookmark, and commit metadata. Use absolute paths only for machine-local capture context or uncommitted, untracked, ignored, or temporary state, and label them as machine-local.

## Report

Treat creation as complete only after confirming the destination contains the handoff. Give a succinct, context-specific summary of what the generated handoff captures so the user can verify its substance without opening it; do not impose a fixed summary template. Then report the final path or URL, applicable retention or access limits, and any warnings together. Managed `.tmp/` storage is local and can disappear when its workspace is removed. Automatic discovery uses the receiving session's local managed store. If that differs but the receiver can read the file, use the explicit path; otherwise tell the user to transfer or publish the handoff to a receiver-visible location and resume from that explicit source.

End the creation response with one fenced, copyable command using the final path or URL and the rendering rule in the body:

```text
<rendered resume invocation>
```

Quote the source when needed so the command can be pasted verbatim. Do not generate a longer resume prompt.
