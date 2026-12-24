# Committing and pushing

If stack mode already built its layers, skip the ordinary feature commit and push. Step 5 alone submits the stack. On the default line, first follow `references/branch-creation.md`.

## Compose each full change description

Read https://go.dev/wiki/CommitMessage in full and inspect several recent **full subjects and bodies**, anchored at the verified history relevant to these paths (the feature tip's existing committed history or the resolved base for new feature work):

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head_id" -n 10 -T 'description ++ "\n"')
```

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

The project's instructions and actual history control case, tense, separator, wrapping and issue syntax. If no history exists, use explicit project/user instructions and compatible Go guidance without inventing precedent. Go's package style and its `Fixes`/`For` conventions are source guidance, not a mandatory repository template. From the Go wiki:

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

Explain what changed and why. Retain an already-known implementation unit ID when the commit belongs to that unit, using the repo's style; omit it when spanning units, uncertain, or no plan is already in hand. Preserve human contributor credit for imported work that will otherwise lose its authorship; copy exact identities from the source commits, human trailers, or patch, using the repo's credit convention. If an email is missing, credit by name, never guess. Preserve authorship and trailers of existing commits by leaving those commits intact.

## Commit only intended changes

Inspect `jj diff -r @`. Confirm `@` is the intended working change, not a published commit or a revision carrying the default or an unrelated bookmark that would move when rewritten. Group by whole files into at most two or three logical commits; one is fine when ambiguous. Enumerate exact paths for each group, including both ends of a rename, and honor `exclude:<paths>`; don't include excluded paths, secrets, unrelated work or generated artifacts. Stop if a whole-file grouping would include someone else's edits. Use one argv argument for the composed multiline description, without shell re-evaluation:

```bash
(cd "$workspace_root" && jj commit -m "$composed_message" -- 'file1' 'file2')
```

Use literal `file:` filesets for paths that would otherwise be interpreted as fileset syntax, and verify the selection before committing. Selected paths remain in the committed change; unselected paths move into the new `@` on top and remain on disk. Repeat on `@` for each group. Record the intended last committed tip as a verified full ID; an empty `@` or an `@` containing excluded work is never the push target. Confirm intended diff, descriptions, preserved exclusions and absence of conflicts.

## Publish the verified feature bookmark

Apply the **Project publishing gate** to that exact tip. Re-confirm the feature bookmark name, current and expected previous tip, exact remote, remote branch state, PR state and push authority. Create a new bookmark with `jj bookmark create <name> -r <tip>` or advance only the verified feature bookmark with `jj bookmark move <name> --from <previous-tip> --to <tip>`, using the workspace cwd. Advance only to a descendant of the live remote tip; if the remote has moved, the bookmark is conflicted/divergent, or authority is unknown, preserve state and report the blocker. Never push the default bookmark. If the selected remote is already at the verified tip, the push is a no-op.

```bash
(cd "$workspace_root" && jj git push --remote "$head_remote" --bookmark "$feature_bookmark")
```

Check the successful push's exact bookmark and commit against the remote, and check PR identity again before applying or handing off. Report any excluded paths left in `@`.
