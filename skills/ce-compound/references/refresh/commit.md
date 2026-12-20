# Committing the refresh

Skip if no files changed. From the absolute `jj workspace root`, inspect the active workspace and bookmark, its verified upstream counterpart or default-branch head, and any unrelated changes with `jj status` and `jj diff --summary`. Honor existing workspace ownership and PR bookmarks. Identify only the refresh paths (including changed `CODING_STANDARDS.md`), and verify the selected patch before committing. If a path mixes refresh work with unrelated edits, use interactive hunk selection where available; otherwise leave it uncommitted and report why. Do not silently include unrelated edits.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.** Read the full guide, then inspect several actual subjects and bodies with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'` from the absolute workspace root. Use the repository's syntax first and the Go guidance where compatible. The commit body, and the pull request body when there is one, list each worth-based cut or Delete and each standards change with its quoted evidence.

Source guidance (subordinate to repository syntax):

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

For a fresh undescribed working copy, `jj commit -m "$description" -- <refresh-paths>` records only those paths and leaves the rest in the next working-copy change. If `@` already carries unrelated described work, preserve its description and use a separately verified, path-selective change (for example, `jj squash --from @ --after @- -m "$description" -- <refresh-paths>` when `@-` is the single intended parent and inserting the change will not rewrite unrelated descendants). Verify the resulting change and remaining working-copy diff; if isolation is unsafe, leave the change uncommitted and report the blocker.

Non-interactive defaults: on the default branch, commit the refresh on a new descriptive bookmark, push only that bookmark to the verified remote with `jj git push --bookmark <bookmark> --remote <remote>`, and attempt the PR. Run repository `gh` as `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh …)` with the verified base and head. If PR creation fails, report the bookmark. On a feature branch, record the separate refresh change on that branch, advancing its verified local bookmark only when needed for the chosen outcome. If any JJ operation fails, report the failure and the applicable recovery command.

Interactive: ask (per Blocking questions), with the recommended option first. On the default branch: separate bookmark, commit and PR (recommended; name the bookmark) / commit on the current branch / leave uncommitted. On a clean feature branch: commit on it (recommended) / separate bookmark / leave uncommitted. On a dirty feature branch: commit only the refresh paths / leave uncommitted.
