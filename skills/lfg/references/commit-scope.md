# Committing LFG-owned changes

Use this procedure for review fixes, a missing implementation commit, or final local-only commits. Run JJ from the absolute target workspace root. Review `jj status` and `jj diff`, identify the exact owned changes, and leave unrelated edits, including pre-run changes on the defect route, outside the commit. Use `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- <owned-paths>)` with explicit literal-path filesets. If the same file contains unrelated edits, select only owned hunks with `jj commit --interactive` and verify the selection; if ownership cannot be established, stop and report it. Verify the committed diff against its parent and that remaining changes stayed in the working copy.

Before composing the message, read the full https://go.dev/wiki/CommitMessage and examine several complete recent subjects and bodies from the verified task history anchor, e.g. `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Apply compatible Go guidance to clarity and structure; repository-local syntax always wins. If there is no history, follow explicit project/user instructions and the Go guidance without inventing a local precedent.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

From the Go guide (source guidance, not a mandatory repository template):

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
