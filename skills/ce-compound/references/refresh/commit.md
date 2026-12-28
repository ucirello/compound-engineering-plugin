# Committing the refresh

Skip if no files changed. From the absolute JJ workspace root, verify the task bookmark, the history anchor, and the exact owned diff. Check for unrelated working-copy changes; include only this refresh's edits, including a `CODING_STANDARDS.md` it changed. Before using a selective `jj commit <owned-filesets>`, check that those files contain no mixed-ownership hunks. When they do, select only the owned hunks and inspect the resulting diff before committing. If separation cannot be proved, leave the work intact and report it. See the [JJ command table](https://docs.jj-vcs.dev/latest/git-command-table/).

Non-interactive defaults: at the remote default bookmark → commit on a task-named bookmark and attempt a PR; if PR creation fails, report the bookmark name. At a feature bookmark → separate commit on that bookmark. Verify the refresh commit and bookmark target before any push. Scope repository `gh` commands using `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh ...)`. On JJ failure, put the recommended commands in the report and continue.

Interactive: ask (per Blocking questions), with the recommended option first. At the default bookmark: new bookmark + commit + PR (recommended; specific name) / commit directly to the current bookmark / don't commit. At a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. At a dirty feature bookmark: commit only the verified refresh changes / don't commit.

## Compose the change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide and several recent full descriptions at the verified history anchor: `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping and issue-reference placement. Repository-local syntax always wins; use compatible Go guidance for clarity and structure. Without history, follow explicit project/user instructions and the Go guidance. Summarize the refresh; the commit body and any PR body must list each worth-based cut or Delete and each standards change with its quoted evidence.

Go source guidance, not a mandatory repository template:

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
