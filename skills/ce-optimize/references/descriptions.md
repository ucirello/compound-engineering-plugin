# Change descriptions

Before composing any candidate, result-only, or report commit description, read the full [Go commit-message guide](https://go.dev/wiki/CommitMessage) and compare several recent full subjects and bodies from the actual verified history anchor for this change:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository instructions and the observed repository syntax always win; apply compatible Go guidance for clarity and structure. If no history exists, use project/user instructions and Go guidance without inventing a repository precedent.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Go source guidance (not a repository template):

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

Describe only the verified owned revision with `jj describe -r "$verified_revision" -m "<message composed from the standards above>"` from the workspace's absolute root. Preserve the optimization target and hypothesis in candidate descriptions, identify the iteration for remote candidates and result-only descriptions, and identify the evidence being exported in a report description.
