# Committing and pushing

If stack mode already built and committed its layers, skip the ordinary commit and push; Step 5 submits them. If the work is on the default bookmark, follow [Branch creation](branch-creation.md) before continuing.

## Compose each change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before writing, read the full Go guide and the project instructions, then inspect several recent subjects **and bodies** from the verified history relevant to the task (such as the actual feature parent or resolved base; never assume a fixed remote or default name). For example, with `history_head` set to the captured commit ID:

```sh
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, case, verb tense, subject/body separation, wrapping and issue-reference placement. Repository-local syntax from project instructions and history always wins. Apply compatible Go guidance for clarity and structure within that syntax. If there is no history, use project/user instructions and the guide without inventing precedent. Keep the style sample separate from the exact publication/review range.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance, not a required repository template):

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

If exactly one plan Implementation Unit ID is already in hand and applies, include it according to the repository's conventions; do not hunt for a plan. Keep others' commits intact. If a new commit carries a human contributor's work that would otherwise lose credit, preserve their attribution under the repository's conventions. Copy recorded names and addresses exactly; if an address is unavailable, credit them by name in prose rather than guessing.

## Commit and publish exact work

Use whole-file groups for distinct logical concerns (at most 2–3 groups), one when ambiguous. Inspect the current diff, name every owned path, and leave unrelated work and all `exclude:<paths>` paths in the workspace. JJ snapshots work automatically; the snapshot alone does not authorize publishing all of it. If the working change is itself published or shared, do not rewrite it.

For each owned group, use narrowly scoped `jj commit -m "<message composed from the standards above>" -- <owned-paths>` from the absolute workspace root. Inspect the resulting parent and verify the expected file set and complete description; the remaining changes stay in `@`. Verify the full outgoing range contains only the intended work, including pre-existing commits. Reuse the exact existing tip when there is nothing to commit; never publish an empty working-copy child.

Apply the **Project publishing gate** to the resulting exact commit state. Re-verify the feature bookmark and push remote's repository and fetched tip immediately before pushing. Set the feature bookmark to the verified commit (`jj bookmark create <bookmark> -r <tip>` when new, or `jj bookmark set <bookmark> -r <tip>` for an already-owned advancing bookmark). Stop if the remote moved outside the verified ancestry or the bookmark or push authority is uncertain. Push only the exact bookmark with `jj git push --remote <head-remote> --bookmark 'exact:<bookmark>'`; do not force or push the default bookmark. Verify the published bookmark and commit. When already pushed, this is a no-op.
