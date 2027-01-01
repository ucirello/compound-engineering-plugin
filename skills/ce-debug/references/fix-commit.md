# Commit the verified fix

Use this reference for the local handoff and both non-interactive modes. Resolve the relevant history head to an exact commit ID from the current task (such as the verified pre-fix branch or PR head). Before composing a message, read the full [Go commit message guide](https://go.dev/wiki/CommitMessage) and read several recent subjects **and bodies** from the absolute target workspace:

```sh
(cd "$workspace_root" && jj --ignore-working-copy log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Compare prefixes/package names, casing, verb tense, subject/body separation, wrapping, and placement of issue references. The repository's observed syntax and explicit project/user instructions win when they differ from Go. Apply compatible guidance to clarity and structure; if there is no history, use the explicit instructions and Go guidance without inventing a precedent. Describe the verified bug fix (including its CI context when relevant) and preserve the applicable issue reference.

Go source guidance, illustrative rather than a repository template:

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

Recheck `jj status` and the exact fix-owned paths against the pre-fix record. Do not commit a whole file mixing the user's edits with the fix unless the interactive gate explicitly authorized it. If scope is empty or ambiguous, stop before committing. Run `jj commit -m "<message composed from the standards above>" -- <explicit fix-owned filesets>` from the absolute target workspace. Use `file:"..."` filesets for literal paths when necessary, and do not let a directory-wide match include unrelated files. Confirm `@-` is the resulting fix commit and `@` retains any excluded changes; return the full fix commit ID, not the new working-copy ID.

Create the selected unused feature bookmark on that exact fix commit with `jj bookmark create <name> -r <fix-id>`. For an existing authorized bookmark, verify its target and relation to the fix commit before moving it, then use `jj bookmark advance <name> --to <fix-id>` when needed and verify the final target. Stop and report an unexpected bookmark move or divergence; do not force it. Follow the caller's push authority separately.
