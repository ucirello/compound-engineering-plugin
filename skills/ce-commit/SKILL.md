---
name: ce-commit
description: Record an authorized, scoped Jujutsu change using the target repository's commit-message standards.
---

# Record a Change

Resolve the target workspace's absolute root with `jj workspace root`, then run JJ from that directory. Inspect `jj status` and the diff. Verify which paths and edits belong to the requested work and whether the repository has conflicts. Preserve unrelated work; do not commit a mixed-ownership path unless the intended edits can be selected and verified. Do not create an empty change or record conflicted content.

## Compose the description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide before writing. Resolve the history head appropriate to the work from actual repository state and read several recent complete subjects and bodies. For example:

```sh
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Check repository instructions and compare the samples for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax wins where it differs. Apply compatible Go guidance to clarity and organization. If there is no history, use explicit project and user instructions with Go guidance without inventing a precedent.

Verbatim Go source guidance; this example illustrates Go's own convention:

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

## Record and verify

If the request is to describe the existing change and its full diff is verified in scope, use `jj describe -m "<message composed from the standards above>"`. If the request is to finish the change while retaining unrelated paths in the working copy, use `jj commit -m "<message composed from the standards above>" -- <verified-owned-paths>` from the absolute workspace root. If path scope would include other edits, use interactive selection only when authorized and verify the selected diff before recording.

Verify the resulting commit ID, description, and diff with JJ. Report the revision and any remaining unrelated work. Push only if separately authorized.
