# Committing the refresh

Skip if no files changed. From the absolute JJ workspace root, inspect the current change, its parents and bookmarks with `jj status`, `jj diff --summary`, and `jj log`. Verify the remote's actual default bookmark before selecting a route. An empty `@` above a bookmarked revision does not by itself establish what route applies.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and compare several recent full descriptions (subjects and bodies) from the verified history head, for example `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Identify the repo's actual prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow project instructions and repository-local syntax whenever they differ from the Go guidance, applying compatible Go guidance to clarity and structure. With no history, use explicit project/user instructions and compatible Go guidance. Summarize what was refreshed; the body, and the PR body if there is one, lists each worth-based cut or Delete and each standards change with its quoted evidence.

**Go source guidance (illustrative, not a repository template):**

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
>
> For the body (the rest of the description):
> - the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
> - the Fixes line goes after the body with a blank newline separating the two. (It is acceptable but not required to use a trailing period, such as Fixes #12345.).
> - there is no Markdown in the commit message.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.

Commit **only** the refresh paths, including deleted files and any changed `CODING_STANDARDS.md`: `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- <verified-refresh-paths>)`. If a path mixes refresh edits and unrelated edits, do not include it as a whole; isolate the refresh hunks or report the blocker. Verify the committed revision and its exact scope, and preserve any unrelated working-copy changes. For a bookmark route, create the distinct refresh bookmark or advance only the chosen existing bookmark after verifying its expected tip and ancestry; do not rewrite or push another bookmark.

Non-interactive defaults: on the default bookmark, create a separate bookmark named for what was refreshed, commit, and attempt a PR to the verified default branch; on a feature bookmark, create a separate refresh commit on that line of history. Push only the authorized bookmark to the verified remote (`jj git push --bookmark` with that remote, from the absolute workspace root). Before a repository-scoped PR call, verify the remote/repository and obtain its Git backend: `(cd "$workspace_root" && git_dir=$(jj git root) && GIT_DIR="$git_dir" gh pr create ...)`. If PR creation fails, report the bookmark; if commit/push is blocked, report the reason and recommended scoped commands.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: separate bookmark + commit + PR (recommended; name it) / commit directly on the current line / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature checkout: commit only the verified refresh paths / don't commit.
