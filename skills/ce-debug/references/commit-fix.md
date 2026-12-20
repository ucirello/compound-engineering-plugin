# Commit the fix in non-interactive modes

Before composing, read the full [Go commit message guide](https://go.dev/wiki/CommitMessage) and compare several recent subjects **and bodies** from the verified pre-fix history head recorded in Phase 3. Run `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue placement. Repository-local syntax always wins; use compatible Go guidance for clarity and structure. With no history, use explicit project and user instructions and the Go guidance without inventing precedent.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Describe the defect and its correction; if the issue-of-record tracker requires an association in the commit message, preserve that requirement using the repository's conventions.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance, subordinate to repository syntax):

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

Before committing, verify that the owned paths still match the Phase 3 scope and that the intended bookmark is at the expected pre-fix revision. If there are no owned changes or the target is uncertain, stop under the mode's failure rules. Run `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "${owned_path_filesets[@]}")` with explicit literal path filesets for every owned file. Verify the exact commit ID and changed paths of the resulting `@-`, and verify that unrelated edits remain in `@`. If the intended bookmark has not already advanced to the verified fix commit, advance only that bookmark by fast-forward using `(cd "$workspace_root" && jj bookmark set "$bookmark" -r "$fix_commit")`. Never move a default, unexpected, or unrelated bookmark for this step.
