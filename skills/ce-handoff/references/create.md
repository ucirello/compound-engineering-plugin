# Creating the handoff

Required read before writing a handoff.

## Build the handoff

1. Distill the current objective and the user's latest intent. If a focus was supplied, make it the `resume_focus`.
2. Inspect only the workspace state needed to explain what exists now. Use the project's active instructions and conventions already in context.
3. Point to plans, issues, commits, diffs, documentation, and relevant files instead of reproducing their contents.
4. Redact secrets, credentials, and unrelated personal information. Preserve operational paths only when the next agent needs them.
5. Write or publish the document using existing capabilities. If the user requested another path, folder, format, or publication destination, honor it and use an appropriate available capability, including loading an installed publishing skill through OpenCode's native skill tool when relevant. Do not also create a persistent managed-store copy unless the user asks; any transient working files belong under the workspace's ignored `.tmp/`, or local `.tmp/` outside a repository.

## Default managed storage

When the user did not choose another destination, resolve the absolute current directory with `pwd -P` in the shell tool, then find its JJ workspace root:

```bash
(cd "$capture_cwd" && jj workspace root)
```

Use `<absolute-workspace-root>/.tmp/rocketclaw/ce-handoff/` as the managed root and run subsequent JJ commands from that absolute workspace root. Outside a JJ workspace, use `<absolute-current-directory>/.tmp/rocketclaw/ce-handoff/`. If JJ workspace resolution fails for a reason other than being outside a workspace, report the error rather than guessing. If the local store is inaccessible or unsafe, report the blocker and ask for another destination.

Write a Markdown snapshot at `<managed-root>/<repo-namespace>/<topic>.md`. Check each existing component from `.tmp/` through the repository namespace: reject symlinks, non-directories, paths not owned by the current user, and resolved paths outside the selected workspace or local root. Create missing components with `umask 077`; keep the handoff store, namespace directory, and files user-private where supported. Do not change permissions on unrelated directories.

Use a readable topic slug as the filename. In a JJ workspace, use a sanitized repository name plus a stable root-commit prefix when available. Derive the name from a verified repository remote or shared repository identity, never include URL credentials, and avoid using the workspace name as the repository name. For example, list real root commit IDs from the absolute workspace root:

```bash
(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r 'roots(::@ ~ root())' -T 'commit_id ++ "\n"')
```

If there are multiple real roots, choose the lexicographically first full ID. If the repository name is unavailable, use `repo` as the namespace's name component; outside a repository, use `general` as the namespace. Workspaces with matching repository identity and history share the namespace label, but each stores handoffs under its own local root and records its own state in frontmatter. Do not put a timestamp or unique ID in the path by default; `created_at` carries chronology for discovery. Reserve the final candidate filename atomically and exclusively; on collision, retry with the smallest available numeric suffix rather than overwrite a handoff. Never check availability and then write.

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
repo_root_sha: "Full first real root commit ID when available"
branch: "Verified bookmark when applicable"
head: "Captured JJ working-copy commit ID when available"
worktree_path: "Absolute JJ workspace root when relevant"
---
```

Required managed-store fields are `artifact_contract`, `created_at`, `title`, `summary`, `keywords`, and `cwd`. Serialize every generated string scalar and string array element with JSON-compatible YAML double quoting and escaping; never interpolate raw session text as an unquoted YAML scalar. Include `resume_focus` when supplied or clear. Include `repository`, `repo_root_sha`, `branch`, `head`, and `worktree_path` only when applicable. Do not add mutable lifecycle fields. At a user-directed destination or in another format, preserve equivalent discovery and orientation metadata when the format supports it; do not let this YAML shape block the requested destination.

Keep these field names for `ce-handoff/v1` compatibility. Use `jj --ignore-working-copy` for read-only revision inspection so creating the handoff does not snapshot local edits. Read the full commit ID at `@` and record only a verified bookmark relevant to the work; JJ does not require a checked-out bookmark. If `@` is empty and `@-` is the change relevant to continuity, identify the parent separately in the body. Distinguish unsnapshotted files from state reachable through the captured ID.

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

Keep the handoff pointer-first. For each required reference, name what specifically matters there — not only the path — and add a line range when that narrows the landing zone. Prefer repository-relative paths for repository files, anchored once by the repository, bookmark, and captured commit ID metadata. Use absolute paths only for machine-local capture context or uncommitted, untracked, ignored, or temporary state, and label them as machine-local.

## Report

Treat creation as complete only after confirming the destination contains the handoff. Give a succinct, context-specific summary of what the generated handoff captures so the user can verify its substance without opening it; do not impose a fixed summary template. Then report the final path or URL, applicable retention or access limits, and any warnings together. The managed `.tmp/` store can be lost when its workspace is cleaned up or removed. Automatic discovery searches the receiver's current workspace store. If it is in a different workspace on the same host, use the explicit absolute source path; if the receiver cannot access that path, tell the user to transfer or publish the handoff to a receiver-visible location and resume from that explicit source.

End the creation response with one fenced, copyable OpenCode slash command using the final path or URL:

```text
/ce-handoff resume <source>
```

Quote the source when needed so the command can be pasted verbatim. Do not generate a longer resume prompt.
