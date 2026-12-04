# Committing the refresh

Skip if no files changed. From the absolute workspace root, use `jj status`, `jj diff --summary`, and `jj bookmark list` to identify the refresh-owned paths, unrelated working-copy changes, and the task bookmark and its verified remote default. An empty `@` may be directly above the relevant bookmark; inspect `@-` too. Keep unrelated changes out of the refresh commit. If the same file has mixed ownership, use JJ's selective diff editing only when the hunks can be cleanly separated; otherwise report the blocker.

## Compose the change description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full linked Go guide and examine several recent **subjects and bodies** from the verified task history head, e.g. `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, case, verb tense, subject/body separation, wrapping, and issue-reference placement. Project instructions and the established local pattern win when they differ; apply compatible Go guidance to clarity and structure. If there is no history, use explicit project and user instructions and the Go guidance without assuming a pattern.

Verbatim Go source guidance (the example is illustrative):

> Commit messages, also known as CL (changelist descriptions), should be formatted per https://go.dev/doc/contribute#commit_messages. For example,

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

Summarize what the refresh changed. Its body, and the pull request body when there is one, lists each worth-based cut or Delete and each standards change with its quoted evidence, because reviewers and later readers rely on that trail.

## Save and publish

Commit **only** the refresh changes, including any `CODING_STANDARDS.md` this refresh changed. Use explicit literal root-relative filesets for the owned paths, e.g. `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'root-file:"docs/solutions/example.md"')`. Verify the resulting commit and the unrelated working-copy remainder before moving any bookmark or publishing. If changes are entangled with a different described task change, preserve it; do not rewrite a published commit or move an unrelated bookmark to isolate refresh edits.

Non-interactive defaults: on the remote default bookmark, create a refresh-named bookmark (e.g. `docs/refresh-auth-learnings`) on the verified refresh commit and attempt a PR; if the PR fails, report the bookmark. On a feature bookmark, record a separate commit on that verified line of work. Set the new bookmark, or move only the explicitly selected task bookmark, from the absolute workspace root after verifying the refresh commit and its ancestry. Stop if moving it would publish unrelated work or displace another change. For an authorized PR, verify the remote, base and head, use `(cd "$workspace_root" && jj git push --remote "$remote" --bookmark "$bookmark")`, then use `(cd "$workspace_root" && GIT_DIR=$(jj git root) && export GIT_DIR && gh pr create --head "$bookmark" --base "$base_bookmark" ...)` with the intended PR title/body. For JJ or publishing failures, preserve the refresh and report the actual failure and recommended commands.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: named separate bookmark + commit + PR (recommended) / commit directly to the current line of work / don't commit. On a clean feature line: commit there (recommended) / separate bookmark / don't commit. On a dirty feature line: commit only the refresh paths / don't commit.

See the [JJ command reference](https://docs.jj-vcs.dev/latest/cli-reference/) for commit, bookmark and push syntax.
