---
name: ce-commit
description: Record authorized paths in a local Jujutsu change using the repository's description conventions.
---

Resolve the target with `jj workspace root` and run subsequent JJ commands from that absolute directory. Read applicable repository instructions. Verify the working-copy change, its parent, its bookmarks, and the diff for the exact paths the user or calling workflow authorized. Inspect the other changed paths so you can verify they survive. If the selected diff is empty, report that there is nothing to record. Stop if the target, ownership, or requested scope is ambiguous, if a conflict prevents verifying the change, or if recording it would overwrite another description or rewrite a bookmarked change without authorization. Never discard unrelated work.

Before composing, read the full [Go Commit Message guide](https://go.dev/wiki/CommitMessage). Resolve the history head relevant to this change, normally the verified parent of the change being described. Examine several recent complete descriptions, including subjects and bodies:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository instructions and the observed local syntax take precedence over the Go guidance; apply compatible advice to clarity and structure. If there is no history, use explicit project and user instructions and the Go guidance without inventing a precedent. Describe the actual change and keep any required issue reference.

Source guidance from the Go wiki; the example is illustrative, not a mandatory repository template:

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

When recording a local change, supply only the verified workspace-relative paths. For a single file:

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "$owned_path")
```

Pass additional authorized paths as separate arguments; never omit the path list for a file-scoped request. Verify that `@-` holds the intended description and only the intended changes, and that unrelated changes are still present in `@`. If the caller only requested a description of an existing verified change, use `jj describe -r "$verified_change" -m "<message composed from the standards above>"` from the same root instead of creating a new working-copy change. Report the recorded change and return to the caller. Do not create bookmarks or push.
