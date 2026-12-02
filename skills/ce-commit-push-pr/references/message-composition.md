# Commit and pull request composition

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the [Go commit message guide](https://go.dev/wiki/CommitMessage) in full. Use its guidance for explaining what changed and why; follow the repository’s own style for syntax. Before composing any commit, PR title, or PR body, inspect recent **full subjects and bodies** anchored to the verified task history, not an ambient checkout. Use `jj log -r 'ancestors(<verified-base-or-parent-id>, 10)' --no-graph -T 'commit_id ++ "\n" ++ description ++ "\n"'` with a verified exact ID. For an explicit PR use its verified base or parent and its complete head-range messages as evidence. If a local exact ID is unavailable, inspect full subjects and bodies through explicit, repository-scoped API queries on the verified commit history; stop if the relevant evidence remains uncertain. Apply active project instructions first. Match the observed syntax; do not impose a fixed prefix, scope, case, length, footer, or issue-link format.

Go source guidance, subordinate to repository-local syntax:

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

Use an issue-closing reference only when the work completes that issue and the user or project authorizes closing it. Keep the subject focused on the outcome and use the body for motivation, tradeoffs, and context the diff cannot show.
