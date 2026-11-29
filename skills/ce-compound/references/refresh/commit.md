# Committing the refresh

Skip if no files changed. From the absolute workspace root, check `jj status`, the relevant bookmarks, and whether there are unrelated changes or conflicts. Include **only** the files this refresh modified, including `CODING_STANDARDS.md` if changed. JJ has no staging area; use `jj commit -m "<message composed from the standards below>" -- <verified-refresh-paths>` after reviewing those paths, and verify the resulting change. Do not accidentally include unrelated edits to those same paths; if they cannot be safely separated, report the blocker.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several full descriptions (subjects and bodies) in the history of this refresh's verified target, for example `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Observe prefixes or package names, casing, tense, subject/body separation, wrapping, and issue placement. Repository-local instructions and observed syntax win; apply compatible Go advice to clarity and structure. With no history use explicit user/project instructions and the guide without inventing precedent. Summarize what the refresh actually did, and list each worth-based cut or Delete and each standards change with quoted evidence in the body and, when applicable, in the PR body.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance, not a repository template):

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

Non-interactive defaults: on the verified default line of work → commit, create a new bookmark on the verified scoped commit, push that bookmark with `jj git push`, and attempt a PR (if PR creation fails, report the bookmark); on a feature line → separate commit and advance the verified feature bookmark only as intended. Use `GIT_DIR=$(jj git root)` from the same absolute workspace root for repository-scoped `gh`. On JJ failure, put the recommended commands in the report and continue, never switch to Git commands.

For the PR route, verify that recording the change leaves the default bookmark at its original commit; if it already points to the working-copy change, do not implicitly rewrite it. Push only the verified new bookmark to the verified remote.

Interactive: ask (per Blocking questions), with the recommended option first. On the default line: new bookmark + commit + PR (recommended; name the bookmark) / commit on the current line / don't commit. On a clean feature line: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature line: commit only verified refresh changes / don't commit.
