# Committing and pushing

If stack mode already built the layers, continue to Step 4; Step 5 owns stack submission. On the default line or with bookmarkless work, follow `branch-creation.md` first.

## Compose each change description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before writing anything, read the full Go guide and examine several recent subjects **and bodies** from verified task history:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Resolve the history head from the task: for example, the verified parent of the first new change or the relevant base tip for a new line. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue placement. Project instructions and observed repository syntax always win; apply compatible Go guidance to clarity and structure within that syntax. Without history, use explicit instructions and compatible Go guidance without claiming precedent.

The following is quoted source guidance from the Go guide; the example is not a repository template:

> Commit messages, also known as CL (changelist) descriptions, should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

```text
net/http: handle foo when bar

[longer description here in the body]

Fixes #12345
```

> Notably, for the subject (the first line of description):
> - the name of the package affected by the change goes before the colon
> - the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to **___**”
> - the verb after the colon is lowercase
> - there is no trailing period
> - it should be kept as short as possible (many git viewing tools prefer under ~72 characters, though Go isn’t super strict about this).

> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Describe the actual group, and identify its plan Implementation Unit if exactly one unit is already known. Do not hunt for a plan. Preserve credit for real contributors whose ported or applied work would otherwise lose authorship. Use the project's credit conventions; copy recorded identities exactly and never invent email addresses. Keep existing authors and their trailers on their original commits.

## Commit scoped groups and publish

Inspect all changed paths. Group clearly distinct work by whole file into two or three changes at most; use one when unclear. Never select the whole working copy implicitly. Honor `exclude:<paths>` and report what stayed out. Include both old and new paths for a rename where needed. Stop on conflicts or mixed ownership within a selected file.

For each group, pass the full composed description as one argument and the chosen paths as separate literal filesets:

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "file:<owned-path>")
```

Record the finalized commit ID and verify its files against the group. `jj commit` leaves other files in the new working-copy change above it. Advance the verified feature bookmark to the last authorized finalized commit, using `jj bookmark move "exact:<feature>" --from "<old-tip-id>" --to "<commit-id>"` only after confirming this is a forward move from the expected tip. Never push `@` by assumption; it may be empty or contain unrelated work.

Re-fetch the exact head bookmark when it exists, verify the head remote and PR identity, and inspect the entire outgoing range. Confirm the move is a fast-forward unless a specific history rewrite was approved. Apply the **Project publishing gate** to the exact resulting commit state. Then push only the intended bookmark from the absolute workspace root:

```bash
(cd "$workspace_root" && jj git push --remote "<head-remote>" --bookmark "exact:<feature>")
```

Verify the pushed head ID and record whether the remote actually advanced; a clean, already-pushed line is a no-op. A moved remote, uncertain push authority, or rejected update stops with a residual. Preserve unrelated work and do not retry with a forced update.
