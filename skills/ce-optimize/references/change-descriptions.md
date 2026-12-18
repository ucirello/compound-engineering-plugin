# Compose a change description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Read the full Go guide before composing. From the absolute target workspace root, resolve the relevant verified history head (the optimization tip for a keep or report, or the verified dispatched base for a worker). Use `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')` to read multiple recent complete subjects and bodies. Compare prefixes or package names, capitalization, tense, subject/body separation, wrapping, and issue-reference placement. The repository's project instructions and demonstrated syntax win; apply compatible Go guidance for clarity and structure. Without history, use explicit user and project instructions and the Go guide. Compose for the actual scoped diff and the semantic purpose named by the calling step. Do not add model or tool attribution.

Source guidance from the Go guide (illustration, subordinate to the repository's pattern):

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

Verify the working-copy diff against the intended parent and owned scope. In an isolated workspace with exactly the intended paths, use `(cd "$workspace_root" && jj describe -m "<message composed from the standards above>")` to finalize the candidate description, read back the diff and full ID, and use `jj new "$verified_candidate"` there only when a separate child is needed. If the workspace holds other changes, isolate the intended scope first without discarding or publishing other paths.
