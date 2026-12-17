# Committing the refresh

Skip if no files changed. From the absolute JJ workspace root, inspect `jj status`, the `@` and parent descriptions, and bookmark alignment, including the verified remote default bookmark. Compare to the pre-refresh snapshot and include only the refresh's owned paths or hunks, including any change it made to `CODING_STANDARDS.md`. Do not capture unrelated work. If ownership cannot be isolated safely, report the blocker and leave the changes for the user.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full guide and resolve the history anchor from the intended destination. Run `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'` from the absolute workspace root. Compare recent subjects and bodies for prefixes, casing, tense, separation, wrapping and references. The repository's syntax takes precedence; when history is unavailable, use explicit repository instructions and compatible Go guidance. Summarize the refresh and include each worth-based cut or Delete and each standards change with its quoted evidence in both the change description and any PR body.

The Go excerpt and example illustrate source guidance; use the repository's observed syntax.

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

If `@` contains only the refresh's changes and is its own change, use `jj describe -m "<message composed from the standards above>"`. Otherwise split by the owned paths, or use `jj split --interactive` to select only the refresh hunks where a file is shared. For a PR, keep the refresh as a sibling of any unrelated pending work based on the verified destination (use a parallel split when the current parent is already correct). Verify the resulting revision's ancestry and exact diff before moving or creating any bookmark; stop if unrelated ancestors would be published.

Non-interactive defaults: on the default bookmark, create a task-named bookmark at the isolated refresh revision, push only that bookmark with JJ, then attempt a PR. On a feature bookmark, record the refresh as a separate change on that line of history. If publication fails, report the bookmark and the recovery commands. Resolve `git_dir=$(jj git root)` successfully to a non-empty value and use `GIT_DIR="$git_dir" gh …` from the workspace root for repo-scoped PR operations.

Interactive: ask per Blocking questions, with the recommended option first. On the default bookmark: separate bookmark and PR (recommended; name it) / commit directly to the current line / don't commit. On a clean feature line: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature line: separate only the owned refresh changes (recommended) / don't commit.
