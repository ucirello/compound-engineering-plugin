# Committing the refresh

Skip if no files changed. From the absolute workspace root, verify the target bookmark, its relationship to `@`, and whether the tree contains unrelated edits. An empty `@` directly above the bookmark is aligned. Commit only refresh-owned edits, including `CODING_STANDARDS.md` if changed by this refresh. For mixed-ownership paths, use `jj commit --interactive` to select only refresh hunks; if safe selection is unavailable, report the blocker and leave the work intact.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Read the full Go guide and inspect several recent subjects and bodies from the verified history head for the actual destination: `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, casing, tense, subject/body separation, wrapping, and placement of issue references. Repository-local instructions and observed syntax win; apply compatible Go guidance for clarity and structure. With no history, use explicit project and user instructions and Go guidance without inventing precedent. Summarize the refresh. Its body and any PR body list each worth-based cut or Delete and each standards change with its quoted evidence.

Go source guidance (the following illustrates Go's style and is not a required repository template):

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

For wholly owned paths, use exact workspace-relative filesets: `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "${owned_filesets[@]}")`. Verify the result at `@-` and that unrelated edits remain. Create a new bookmark at the verified commit for a separate branch, or move the verified existing bookmark there when authorized. For a PR, push only the authorized bookmark with `jj git push` from the workspace root and use `(cd "$workspace_root" && git_dir=$(jj git root) && GIT_DIR="$git_dir" gh pr create ...)` with verified head and base. See https://docs.jj-vcs.dev/latest/cli-reference/. Report the bookmark if PR creation fails. If a JJ operation fails or the base, bookmark, or ownership is ambiguous, report the blocker and recommended commands; do not discard or guess.

Non-interactive defaults: on the remote's verified default branch, create a bookmark named for what was refreshed (e.g., `docs/refresh-auth-learnings`), commit, and attempt a PR. On a feature branch, create a separate commit on its verified bookmark.

Interactive: ask (per Blocking questions), with the recommended option first. On the default branch: new bookmark + commit + PR (recommended; give the name) / local commit on the current bookmark / don't commit. On a clean feature branch: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature branch: selectively commit only refresh edits / don't commit.
