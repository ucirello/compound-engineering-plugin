# Committing the refresh

Skip if no files changed. Run repository commands from the intended absolute JJ workspace root. Determine the current bookmark (if any), verified history head, remote default bookmark, and unrelated working-copy edits using `jj status`, `jj bookmark list --all-remotes`, and `jj log`. When needed, query the remote default with `GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef`. Do not infer a feature bookmark from a detached working copy or advance an ambiguous bookmark.

Read the full [Go Commit Message guidance](https://go.dev/wiki/CommitMessage) and recent complete descriptions with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Compare several subjects and bodies for syntax, casing, tense, blank-line separation, wrapping, and issue references. Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. The project's instructions and repository history take precedence. Without usable history, apply user/project requirements and compatible Go guidance.

Go source guidance:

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

Summarize the refresh. In the description body and any PR body, list each worth-based cut or Delete and each standards change with quoted evidence.

Non-interactive defaults: on the default bookmark, commit only the refresh, create a new descriptive bookmark for it, push that bookmark, and attempt a PR. On a feature bookmark, make a separate refresh commit and advance that bookmark if its verified target is the parent of the new commit. If detached or ambiguous, record the resulting revision and leave existing bookmarks alone.

Interactive: ask (per Blocking questions), showing the recommendation first. On the default bookmark: new bookmark, commit, and PR (include the proposed bookmark name) / commit on the current bookmark / don't commit. On a clean feature bookmark: commit on it / use a separate bookmark / don't commit. On a dirty feature bookmark: commit only refresh changes on it / don't commit.

Preview the intended path set with `jj diff`. Commit with `jj commit -m "<composed description>" -- <exact refresh paths>`, including old and new rename paths and any changed `CODING_STANDARDS.md`. If a path mixes unrelated edits with refresh edits, select only refresh hunks using `jj commit --interactive ...`, or leave those changes uncommitted and report why if they cannot be selected safely. Verify the resulting refresh revision and pending changes before moving a bookmark. Use `jj bookmark create <new-bookmark> -r <refresh-revision>` for a separate bookmark or `jj bookmark set <verified-bookmark> -r <refresh-revision>` to advance the verified current bookmark. For the PR path, use `jj git push --remote <verified-remote> --bookmark <new-bookmark>` and `GIT_DIR=$(jj git root) gh pr create --base <verified-default> --head <new-bookmark>` with the composed PR title and evidence body. If a step fails, report the revision, bookmark if created, and the exact failed step and recommended commands; preserve the local work.
