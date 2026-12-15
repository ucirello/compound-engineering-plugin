# Committing and pushing

If stack mode constructed layers, skip the ordinary commit and push; Step 5 submits the stack. For work on the default bookmark, first follow `references/branch-creation.md`.

Review `jj status` and the full diff. Group clearly separate concerns at whole-file boundaries (two or three changes maximum); otherwise use one change. Commit exactly the intended paths. Honor `exclude:<paths>` and leave those edits and unrelated files in the working copy; name the exclusions in the report. Review new files for generated output, build artifacts, and secrets. Do not rewrite someone else's existing commits or remove their credit. When carrying others' work that would otherwise lose attribution, credit their recorded names and identities per project conventions; never invent an email. Include an already-known plan unit ID when applicable, without searching for a plan or guessing.

## Message composition

Read https://go.dev/wiki/CommitMessage in full. From the absolute target workspace root, resolve the exact ancestry anchor: the verified feature tip before this commit, or the verified selected base/parent for a new feature without previous commits. Use a full OID, not the mutable working-copy ref or a hard-coded branch. Read recent complete descriptions:

```bash
jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"'
```

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Compare multiple subjects and bodies for syntax, casing, tense, separation, wraps, and issue references. Project instructions and observed repository syntax take precedence; if there is no history, follow user/project guidance plus compatible Go guidance. Apply this same procedure to each stack layer and archival change using its verified parent or previous tip.

Go Wiki source guidance (illustration, not a project template):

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

## Commit only the selected files

Pass the entire message as a single literal argv value, including any body. In any shell or tool, avoid reinterpreting its contents. Use a `root-file:` fileset per file (include both names for a move); do not pass directory prefixes or omit the filesets.

```bash
jj commit -m "$message" -- 'root-file:"path/to/first-file"' 'root-file:"path/to/second-file"'
```

Record the resulting commit at `@-`. Verify its paths and parent, and verify remaining edits are in `@` before selecting another group. Capture the final intended OID explicitly; never publish the residual `@`. A clean `@` over already committed work needs no new commit.

## Push the exact feature tip

Create a new feature bookmark at the verified OID with `jj bookmark create "<feature>" -r "<tip-oid>"`, or move the existing bookmark only from its captured, still-current OID using `jj bookmark move "exact:<feature>" --from "<previous-oid>" --to "<tip-oid>"`. Verify the resulting target; a skipped move is not success. Never point it at excluded or unrelated work. Verify the remote URL, push authority, current remote bookmark, and ancestry before publishing. A remote head must be absent (verified) or an ancestor of the intended OID; stop on unknown state, a non-fast-forward, or a conflicted bookmark.

Apply the **Project publishing gate** for the exact committed state. If excluded edits coexist locally, do not count checks affected by those edits as proof for the published state. Re-verify the bookmark before pushing:

```bash
jj git push --remote "<head-remote>" --bookmark "exact:<feature>"
```

Verify the published bookmark's exact OID on the head remote before creating or handing off a PR. If already pushed and there is no new work, this step is a no-op.
