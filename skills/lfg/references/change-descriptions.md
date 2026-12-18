# Persist only the run's changes

Before composing a description, read the full [Go commit message guide](https://go.dev/wiki/CommitMessage) and compare several full subjects and bodies from the relevant repository history. Resolve the history head from the task and target workspace, then run `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow repository-local syntax from project instructions and history where it differs from Go guidance; apply compatible guidance to clarity and structure. With no history, use explicit project and user instructions and the Go guide without assuming a local precedent.

Go source guidance (the example illustrates the source's conventions):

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

Inspect the working-copy diff and select the exact run-owned changes. For wholly owned changed paths, use `(cd "$workspace_root" && jj commit -m "$message" -- "${owned_filesets[@]}")` with nonempty exact path filesets (for example, `literal:src/example.py`). For paths with mixed ownership, select only run-owned hunks with `jj commit --interactive`; if ownership cannot be determined or safely separated, report the blocker and preserve the edits. Verify the committed change and remaining working-copy diff before proceeding. JJ snapshots the working copy automatically; a snapshot alone doesn't mean a change is ready to publish.
