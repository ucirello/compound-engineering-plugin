# Save a local polish change

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and examine several recent descriptions, including subjects and bodies, from the verified feature history head for this run:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow repository-local instructions and observed syntax; use compatible Go guidance for clarity and structure. With no history, use the project and user instructions and the Go guidance without inventing a local precedent.

Go source guidance (illustrative, not a repository template):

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

Review `jj status` and `jj diff` from the absolute workspace root. Use exact repo-relative file paths for this step's edits. Stop and report if an in-scope file also contains unrelated edits, or if the working-copy change has conflicts, an unrelated description, or unrelated bookmarks that would be rewritten. Do not create an empty commit when there are no owned edits.

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "file:<owned-path>")
```

Provide one `file:<owned-path>` argument per file. The selected edits stay in the described commit and other file changes remain in the new `@` on top. Verify the saved commit and residual working-copy diff. If the verified local feature bookmark was on the saved change's parent, or on an ancestor with only verified feature work intervening, move only that exact bookmark forward to the saved commit. Check its source again and use `jj bookmark move --from <verified-bookmark-tip> --to <saved-commit> 'exact:<feature-bookmark>'` from the absolute workspace root. If the bookmark already points to the saved commit, leave it there. Report unexpected bookmark movement or uncertain intervening changes and preserve the saved commit for recovery; never force-move a bookmark or push.
