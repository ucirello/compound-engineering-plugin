# Creating the handoff

Required read before writing a handoff.

## Build the handoff

1. Distill the current objective and the user's latest intent. If a focus was supplied, make it the `resume_focus`.
2. Inspect only the workspace state needed to explain what exists now. Use the project's active instructions and conventions already in context.
3. Point to plans, issues, commits, diffs, documentation, and relevant files instead of reproducing their contents.
4. Redact secrets, credentials, and unrelated personal information. Preserve operational paths only when the next agent needs them.
5. Write or publish the document with OpenCode's available tools. If the user requested another path, folder, format, or publication destination, honor it and use an appropriate available capability, including loading an installed publishing skill in OpenCode when relevant. Do not also create a persistent managed-store copy unless the user asks; keep any transient working files under the capture root's `.tmp/`.

## Default managed storage

When the user did not choose another destination, resolve the capture root with this shell block from the session's absolute working directory. Use the JJ workspace root when one exists; otherwise use the absolute working directory. If workspace lookup fails for another reason, report the error rather than selecting a different store.

```bash
workspace_root=$(jj workspace root) || exit 1
CAPTURE_ROOT="$workspace_root"
HANDOFF_ROOT="$CAPTURE_ROOT/.tmp/rocketclaw/ce-handoff"
```

Outside a JJ workspace, set `CAPTURE_ROOT` with `pwd -P` and use the same relative store path.

Use `$HANDOFF_ROOT/<repo-namespace>/<topic>.md` for the Markdown snapshot. From the capture root, validate `.tmp` and each descendant directory through the repository namespace in order: reject symlinks, non-directories, and directories not owned by the current user. Create missing directories with `umask 077`; keep the handoff store and repository namespace at mode `700` where supported. If validation or creation fails, report the failing path rather than falling back to another store.

Use a readable topic slug as the filename. In a JJ workspace, use a sanitized repository name plus a stable prefix of a real root commit (omit JJ's synthetic `root()`); otherwise use `general`. Derive the name from the repository identity, not a linked workspace basename, when that identity is known. From the absolute workspace root, `(cd "$workspace_root" && jj log --no-graph -r 'roots(::@ ~ root())' -T 'commit_id ++ "\n"')` lists the real roots of the captured history. If there is more than one, use the lexicographically first full ID consistently; if there is none, omit the prefix. With no reliable repository name, use `general` as the name component. Keep the namespace and slug to single sanitized path components. Do not put a timestamp or unique ID in the path by default; `created_at` carries chronology for discovery. Reserve the final candidate filename atomically and exclusively; on collision, retry with the smallest available numeric suffix rather than overwrite a handoff. Never check availability and then write. Keep the directory and file user-private where the platform supports permissions.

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
repo_root_sha: "Selected real root commit ID when available"
branch: "Verified active JJ bookmark when available"
head: "Captured JJ working-copy commit ID when available"
worktree_path: "Captured JJ workspace root when relevant"
---
```

Required managed-store fields are `artifact_contract`, `created_at`, `title`, `summary`, `keywords`, and `cwd`. Serialize every generated string scalar and string array element with JSON-compatible YAML double quoting and escaping; never interpolate raw session text as an unquoted YAML scalar. Include `resume_focus` when supplied or clear. Include `repository`, `repo_root_sha`, `branch`, `head`, and `worktree_path` only when applicable. Do not add mutable lifecycle fields. At a user-directed destination or in another format, preserve equivalent discovery and orientation metadata when the format supports it; do not let this YAML shape block the requested destination.

The legacy field names keep `ce-handoff/v1` readable across versions. From the absolute workspace root, run `(cd "$workspace_root" && jj log --no-graph -r '@' -T 'commit_id ++ "\n"')` for `head`; use `jj log` there to inspect any applicable bookmark. If `@` is an empty working-copy change above the bookmarked revision, distinguish `@` from its parent in the body; omit `branch` if no bookmark can be verified as relevant. See the [JJ workspace and log reference](https://docs.jj-vcs.dev/latest/cli-reference/#jj-workspace).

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

Keep the handoff pointer-first. For each required reference, name what specifically matters there — not only the path — and add a line range when that narrows the landing zone. Prefer repository-relative paths for repository files, anchored once by the repository and captured revision metadata. Use absolute paths only for machine-local capture context or uncommitted, untracked, ignored, or temporary state, and label them as machine-local.

## Report

Treat creation as complete only after confirming the destination contains the handoff. Give a succinct, context-specific summary of what the handoff captures so the user can verify its substance without opening it; do not impose a fixed summary template. Then report the final path or URL, applicable retention or access limits, and any warnings together. The managed `.tmp/` store is local and can disappear with its capture workspace. Automatic discovery searches the receiving session's own capture root. For a different workspace that can see the same file, give the absolute source path; otherwise tell the user to transfer or publish the handoff to a receiver-visible location and resume from that explicit source.

End the creation response with one fenced, copyable command using the final path or URL and the rendering rule in the body:

```text
<rendered resume invocation>
```

Quote the source when needed so the command can be pasted verbatim. Do not generate a longer resume prompt.
