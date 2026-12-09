---
name: ce-commit
description: Save local changes in Jujutsu with a clear, repository-appropriate description.
---

# Commit Local Changes

Save each logical change with an explicit file list and a description that explains the outcome. For pushing or opening a PR, use `ce-commit-push-pr`.

1. Resolve the absolute workspace root with `jj workspace root`. Run all subsequent commands there, using the shell tool's working directory or `(cd "$workspace_root" && jj ...)`. Inspect `jj status`, `jj diff -r @`, and the local and tracked bookmarks with `jj bookmark list --all-remotes`. Stop for an empty or conflicted `@`; preserve ignored and unrelated work.
2. Identify the verified default bookmark from the repository's configuration or hosting metadata. If using GitHub, run repository-scoped calls from the absolute workspace root with `GIT_DIR=$(jj git root)` after verifying that the root lookup succeeds. A commit-only operation must not advance a default or unrelated bookmark. If `@` has such a bookmark, stop before rewriting it and resolve how to preserve it. Otherwise, reuse the verified task bookmark or pick a meaningful unused task bookmark name from the change, adding a collision suffix as needed. Leave default and unrelated bookmarks in place.
3. If the changed files clearly split into separate concerns, make two or three file-level commits; if ambiguous, make one. Respect caller-provided `exclude:<paths>` and report the excluded files. Recheck status and selected paths immediately before committing.
4. Compose the full description as below. Describe the outcome and why it matters; include relevant motivation or trade-offs, the applicable implementation-unit ID when already known, and accurate human authorship when carrying someone else's work. Use repository-approved credit syntax; copy known identities exactly and never guess an email. Do not hunt for a plan to manufacture a unit reference.
5. Name every owned path with exact `file:` filesets, so unrelated files remain in the new working copy. Use the full composed description as a single quoted argument:

   ```bash
   (cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'file:path/to/owned-file' 'file:path/to/another-owned-file')
   ```

   Verify the saved `@-` before creating or moving the task bookmark to it. `jj commit` does not move bookmarks forward across a split. Move only the verified task bookmark and only along this run's changes; stop on ambiguous ownership. Repeat as needed and confirm with `jj status` and `jj log`. Report saved commit IDs, subjects, and any excluded files.

## Description standards

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and examine several recent subjects **and bodies**, from the actual target workspace and with a history head verified for this task. For example, run `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')` after substituting the verified head. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Project instructions and the observed repository-local syntax always win; apply compatible Go guidance for clarity and structure. If there is no history, use explicit project and user instructions and the Go guide without inferring a repository convention.

The following is quoted Go source guidance, subordinate to repository conventions and illustrative rather than a required template:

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
