# Compose a change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

At runtime read the full Go guide and the repository's local instructions. Resolve the history head appropriate to the change (the verified optimization parent for local work or the dispatched base for a remote candidate); sample representative subjects and full bodies separately from any exact measurement or review range:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Replace `<verified-history-head>` with the resolved commit ID. Compare prefix, casing, tense, subject/body separation, wrapping and issue references. Repository-local requirements and established conventions take precedence; when no representative history exists, use explicit repository instructions and compatible Go guidance. Describe what changed and why, including the relevant experiment or report evidence where useful. Set a description only on the verified revision containing the intended owned paths, for example `(cd "$workspace_root" && jj describe -m "<message composed from the standards above>")` when that revision is `@`.

### Go guide excerpt (source example, not a required template)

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
