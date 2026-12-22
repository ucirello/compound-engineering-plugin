# Committing the refresh

Skip if no files changed. Identify the current bookmark and verify the destination revision, remote default bookmark, and whether `@` contains unrelated changes. Run JJ commands from the absolute workspace root. Include **only** paths and hunks this refresh modified, including a `CODING_STANDARDS.md` it changed. Use `jj commit -m "<message composed from the standards below>" -- <owned-paths>` for path-separated changes or `jj commit -i -m "<message composed from the standards below>"` to select owned hunks in mixed files. Review the selected diff; stop and report if the refresh cannot be separated safely.

Non-interactive defaults: on the verified remote default bookmark → put the refresh on a separate bookmark named for what was refreshed (e.g., `docs/refresh-auth-learnings`) and attempt a PR (if PR creation fails, report the bookmark); on a feature bookmark → keep the refresh as a separate change on that line of work. Use `ce-commit-push-pr` for authorized push/PR operations. On JJ failures, put the recommended commands in the report and continue.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: separate bookmark + commit + PR (recommended; specific bookmark name) / commit on the current line of work / don't commit. On a clean feature bookmark: commit on that line (recommended) / separate bookmark / don't commit. When unrelated changes are present on a feature bookmark: commit only selected refresh paths or hunks / don't commit. Point a newly created bookmark at the verified refresh change, never at the new empty `@` or at a change containing unrelated work.

`jj commit` does not advance a bookmark on the parent. When the selected outcome advances an existing bookmark, verify its old target, the refresh revision, and the fast-forward relationship before moving it with `jj bookmark move <verified-bookmark> --to <verified-refresh-revision>`. For a separate bookmark, preserve the existing bookmark and check that the new name is unused. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

## Compose the message

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several recent subjects **and bodies** from the actual destination history, for example `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare package names or prefixes, casing, verb tense, separation and wrapping of the body, and placement of issue references. Repository-local syntax from project instructions and this history always wins; apply compatible Go guidance to clarity, quality, and structure. If there is no history, use explicit project/user instructions and compatible Go guidance without inferring a precedent. Summarize the refresh and list each worth-based cut or Delete and each standards change with its quoted evidence in the message body and the PR body when applicable.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance; the example is not a repository template):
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
