# Committing the refresh

Skip if no files changed. Resolve the absolute root with `jj workspace root` and run the remaining repository commands there. Inspect `jj status`, the current change and its parent, their bookmarks, and the verified remote default bookmark. Use that evidence to distinguish default, feature, and ambiguous targets; an empty `@` can sit immediately above the bookmark. Verify the exact refresh hunks and paths, including any changed `CODING_STANDARDS.md`, and preserve unrelated changes. If an owned path mixes refresh and unrelated hunks, select only the refresh hunks interactively or report the blocker in an unattended run.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Read the full Go guide before composing. From the target workspace root, read several recent full descriptions from the verified history head for this refresh, for example `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`. Compare prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository instructions and observed syntax win; use compatible Go guidance for clarity and structure. Without history, follow explicit project and user instructions and the Go guidance. Summarize what changed. In the description body and the PR body, list each worth-based cut or Delete and each standards change with its quoted evidence.

**Source guidance from the Go wiki (illustrative, subordinate to repository syntax):**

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
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g., for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Non-interactive defaults: on the verified remote default bookmark, create a bookmark named for what was refreshed (e.g., `docs/refresh-auth-learnings`), commit, and attempt a PR. If PR creation fails, report that bookmark. On a verified feature bookmark, make a separate commit on it. If the target is unclear or a JJ operation fails, report the blocker and the remaining commands, then continue to the report.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: new bookmark + commit + PR (recommended; name it) / commit on the default bookmark / don't commit. On a clean feature bookmark: commit on it (recommended) / use a separate bookmark / don't commit. On a dirty feature bookmark: commit only verified refresh changes / don't commit.

To commit, use `jj commit -m "<message composed from the standards above>" -- <owned-paths>` from the absolute root, or `jj commit -i` with the composed message for mixed hunks. Verify the new commit and the remaining working-copy diff. Create the chosen new bookmark at the verified commit or advance the chosen existing bookmark to it with `jj bookmark move`; preserve other bookmarks. For a PR, push only the designated bookmark with `jj git push --remote <verified-remote> --bookmark <bookmark>` (allow creation only for a verified new bookmark), then run `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create ...)` with the exact pushed head and verified base. See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/).
