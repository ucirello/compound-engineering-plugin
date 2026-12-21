# Compose JJ change descriptions

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing any candidate, result-marker, or report description, read the full Go guide and the recent subjects **and bodies** of several commits in the actual task history:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Resolve the history head from the task's verified target history. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository instructions and observed local syntax win; apply compatible Go guidance to make subjects concise, explain the motivation in the body, and place issue references where the project expects them. Without history, use explicit project/user instructions and Go guidance without inventing precedent. Use `jj describe -m "<message composed from the standards above>"` (from the absolute workspace root) when describing an existing verified change. Include only the intended files and record the candidate hypothesis, result-marker purpose, or report purpose as applicable. Omit generated attribution.

Go source guidance (illustrative, subordinate to repository-local syntax):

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
