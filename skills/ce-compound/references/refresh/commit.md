# Committing the refresh

Skip if no files changed. From the absolute root returned by `jj workspace root`, identify the intended task bookmark, remote default bookmark, and unrelated changes. Check `jj diff --summary`; select **only** paths modified by this refresh, including `CODING_STANDARDS.md` when changed. If an owned file also contains unrelated edits, use interactive selection (`jj commit -i`) or leave it uncommitted if it cannot be separated safely. Use `jj commit -m "<message composed from the standards above>" -- <owned-filesets>` for separable paths. The message summarizes the refresh; its body, and the pull request body when there is one, lists each worth-based cut or Delete and each standards change with its quoted evidence.

## Compose or revise the change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and use the actual task to verify the relevant history head. From the absolute workspace root, compare recent full subjects and bodies with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Inspect several changes for prefix, casing, verb tense, wrapping, subject/body separation, and issue-reference placement. Project instructions and observed repository syntax always win; apply compatible Go guidance to clarity and structure. If there is no history, use explicit project/user instructions and Go guidance without inventing precedent.

Go source guidance (the example is illustrative, not a repository template):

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

## Route the change

Non-interactive defaults: on the remote's default line, create a bookmark named for the refresh (e.g., `docs/refresh-auth-learnings`) at the verified refresh change, push it with `jj git push --remote <remote> --bookmark <bookmark>`, and attempt a PR. Verify `jj git root` first and run `GIT_DIR=$(jj git root) gh pr create` from the absolute workspace root with the verified head and base. If PR creation fails, report the bookmark. On a feature line, create a separate refresh change and advance the intended feature bookmark only after checking it still points at the expected predecessor. On JJ failures, report the recommended commands and continue.

Interactive: ask (per Blocking questions), with the recommended option first. On the default line: new bookmark + refresh change + PR (recommended; name the bookmark) / commit directly on the current line / don't commit. On a clean feature line: commit on it (recommended) / separate bookmark / don't commit. On a dirty feature line: commit only refresh changes / don't commit. Before moving any existing bookmark, verify its target and the refresh change; leave remote default and source bookmarks intact for the separate bookmark option. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).
