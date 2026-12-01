# Committing the refresh

Skip if no files changed. Resolve the absolute workspace root with `jj workspace root` and run every JJ command below from there. Inspect `jj status`, `jj diff`, and the bookmarks on `@` and `@-`. Verify which bookmark represents the task and which remote and bookmark are the repository default. Do not move an ambiguous bookmark or rewrite somebody else's changes.

## Message standards

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and several recent subjects **and bodies** using `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Resolve the exact history anchor from the verified task and destination (for example, the current feature bookmark's commit or the base of a new bookmark). Check prefixes or packages, casing, tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and history wins; apply compatible Go guidance to clarity and structure. If there is no history, use explicit project/user instructions and Go guidance without inventing precedent.

Verbatim Go source guidance (the example illustrates the source, not a required repository template):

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

Summarize what was refreshed. In the message body, and in the pull request body when there is one, list each worth-based cut or Delete and each standards change with its quoted evidence.

## Routing and execution

Non-interactive defaults: from the repository default bookmark, create a bookmark named for what was refreshed (e.g., `docs/refresh-auth-learnings`), commit, and attempt a PR (if PR creation fails, report the bookmark). On a feature bookmark, put the refresh in a separate commit on it. On JJ failure, put the scoped recommended commands and the failure in the report and continue.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: new bookmark + commit + PR (recommended; name it) / commit directly to the current bookmark / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. When the feature workspace contains unrelated changes: commit only the refresh changes / don't commit.

Verify the working-copy parent matches the selected route's base before committing. Use `jj commit -m "<message composed from the standards above>" -- <refresh-paths>` with only the files changed by the refresh, including `CODING_STANDARDS.md` if applicable. If a path contains unrelated hunks, use `jj commit -i` with the same scope and verify the selected hunks before completing; if you cannot isolate them safely, report the blocker and leave the changes in place. Verify the refresh commit and the remaining working-copy diff. Set a new bookmark with `jj bookmark create "$bookmark" -r "$refresh_commit"`, or move an existing one only if the route calls for it, using `jj bookmark move "exact:$bookmark" --from "$verified_old_commit" --to "$refresh_commit"`. For the PR route, push only that bookmark with `jj git push --bookmark "exact:$bookmark" --remote "exact:$remote"`, then open the PR for the verified base/head from the absolute workspace root with `GIT_DIR=$(jj git root)` exported for `gh pr create`. Keep PR body files under local `.tmp/`.

For late discoverability edits, return here to verify the target and apply these same message standards to any edited or new description. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/) for scoped commit, squash and bookmark operations.
