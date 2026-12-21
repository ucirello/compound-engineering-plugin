# Committing the refresh

Skip if no files changed. From the target absolute workspace root, inspect `jj status`, `jj diff`, and the bookmarks on `@` and `@-`; resolve the actual integration bookmark and verify the base. Record only refresh modifications, including any affected `CODING_STANDARDS.md`. If unrelated edits coexist, use `jj split` with the exact owned filesets (or select verified refresh hunks interactively if paths are shared). Verify the selected and remaining diffs before describing or moving a bookmark. If the refresh cannot be separated safely in the current mode, report the blocker and leave all edits intact. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and several recent subjects **and bodies** from the actual task history: `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Follow repository-local instructions and observed syntax first (prefixes, casing, verb tense, subject/body separation, wrapping and issue placement). Use compatible Go guidance for clarity and motivation. If history is empty, use explicit project/user instructions and compatible Go guidance without inventing a local precedent. Summarize the refresh; in the body and any PR body list each worth-based cut or Delete and each standards change with its quoted evidence.

Go source guidance (illustrative, subordinate to repository syntax):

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
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Describe the verified refresh revision with `(cd "$workspace_root" && jj describe -r "<refresh-revision>" -m "<message composed from the standards above>")`. Keep unrelated work in its own working-copy change; if the refresh itself is `@`, create its empty successor with `jj new` from the workspace root once the refresh is recorded.

Non-interactive defaults: on the verified default bookmark, create a new bookmark named for what was refreshed, point it at the refresh revision, push with `jj git push --bookmark <refresh-bookmark> --remote <verified-remote>` and attempt a PR with `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create ...)` using explicit verified head and base targets. On a feature bookmark, record a separate refresh revision on that line. If a JJ or PR operation fails, report the bookmark, blocker, and recommended commands and continue.

Interactive: ask per Blocking questions with the recommended option first. On the default bookmark: separate bookmark + commit + PR (recommended, name it) / commit to the current line / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature bookmark: isolate and commit only the refresh changes / don't commit. Move only the authorized bookmark, and only after verifying its target and the selected revision.
