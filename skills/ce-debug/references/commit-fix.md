# Compose and record a scoped fix

The non-interactive debug modes commit from the target workspace's absolute root. Before editing, verify that the working-copy change is a single child of the recorded branch head, and that committing it cannot rewrite an unrelated bookmark, a published commit or a separately owned change. When necessary, create an empty child of a verified clean branch head before editing. If the workspace cannot be prepared safely, use the mode's existing blocked or needs-human path. Recheck the head, owned paths, and conflicts before committing.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several recent commit subjects **and** bodies from the verified pre-fix history head for this task:

```sh
(cd "$workspace_root" && jj log --no-graph -r "::$verified_history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and actual history wins where it differs; honor explicit user requirements and apply compatible Go guidance for clarity and structure. If there is no history, use explicit project and user instructions and the guide without inventing a precedent. Describe what changed and why, including the root cause and relevant CI or issue context.

Verbatim source guidance from the Go guide (illustrative, not a required repository template):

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

Run `(cd "$workspace_root" && jj commit -m "$message" -- "${owned_filesets[@]}")` with a nonempty list of individually quoted exact-path filesets for the authorized fix files, never a directory filter or all paths. Resolve the exact new fix commit from `@-` and verify its parent is the recorded branch head, its diff contains only the authorized paths, and unrelated edits remain in `@`. Move only the verified feature or PR bookmark forward with `(cd "$workspace_root" && jj bookmark set "$verified_bookmark" -r "$fix_commit")` after confirming it still points at the recorded head. Never force a move. Verify the bookmark points exactly at the fix commit; use its full commit ID for `head_sha`. On a partial failure, report the actual commit/bookmark state and preserve pending work rather than rerunning a completed commit.
