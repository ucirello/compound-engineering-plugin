# Scoped JJ commit for non-interactive modes

Use this only when the mode authorizes a commit and its verification checks have passed. Use the Phase 3 workspace and pre-fix scope. Verify the exact intended bookmark and its pre-fix target before committing; do not move a default bookmark, an unrelated bookmark, or a bookmark whose relationship to `@` or `@-` is ambiguous. Return through the mode's existing safe path if the chosen action cannot be applied cleanly.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Read the full Go guidance and inspect complete recent descriptions from the verified pre-fix history head:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Compare several subjects and bodies for syntax, casing, tense, separation, wrapping, and issue references. User, project, and established local history conventions take precedence; when no history is available, apply the user and project requirements and the Go guidance.

From the Go wiki (source guidance, not a template):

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

Review the diff and commit only the verified list of fix-owned files. From the workspace root run `jj commit -m "<composed message>" -- <exact fix-owned filesets>`, passing each path as an exact `file:` fileset so unrelated changes remain in the new `@`. Never run it with an empty path list. Verify the resulting full commit ID at `@-`, the committed scope and the working-copy remainder. If the intended bookmark did not already follow the fix, reverify its target and explicitly advance only that bookmark with `jj bookmark move <bookmark> --to <verified-fix-commit>`. Never force a non-forward move. Preserve unrelated tracked and ignored files, and report the actual JJ commit ID in `head_sha`.
