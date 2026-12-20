# Compose commits from verified history

At the absolute root of the target JJ workspace, verify the appropriate history head (the pinned base for the job and the target repository's integration history). Read the full [Go Commit Message guide](https://go.dev/wiki/CommitMessage) and inspect multiple subjects and bodies:

```sh
jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'
```

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Use the repository's required syntax and conventions first; apply compatible Go guidance without inventing precedent. This applies to worker commits, repairs, contract/policy changes, and any merge commit or other commit composed during landing. Pass this instruction to callees that compose a commit.

Source guidance (Go CommitMessage, subordinate to repository syntax):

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
