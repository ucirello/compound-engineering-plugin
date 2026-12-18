# Committing the refresh

Skip if no files changed. Check the current bookmark and unrelated changes. Commit **only** the files this refresh modified, including `CODING_STANDARDS.md` when changed. Use explicit owned paths with `jj commit` from the absolute workspace root and verify the resulting change's file list before publication. If unrelated edits share one of those paths, isolate the refresh hunks before committing; if ownership cannot be separated safely, report the blocker. The message summarizes the refresh. Its body, and the pull request body when there is one, lists each worth-based cut or Delete and each standards change with its quoted evidence, because reviewers and later readers rely on that trail.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Read the full Go guide before composing. From the absolute workspace root, resolve the history head relevant to the refresh and read several complete descriptions with `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, case, tense, subject/body separation, wrapping, and issue-reference placement. Follow explicit project/user instructions and the observed repository syntax where it differs from Go; apply compatible Go guidance for clarity and structure. If there is no history, follow explicit instructions and Go guidance without inventing a local precedent.

Go source guidance (the example is illustrative, subordinate to the repository pattern):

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

Non-interactive defaults: on the repo's verified default bookmark → put the refresh commit on a distinct bookmark named for what was refreshed and attempt a PR (use the applicable `ce-commit-push-pr` publication instructions; report the bookmark if PR creation fails); on a feature bookmark → make a separate refresh commit on that bookmark's lineage and advance it only to the verified refresh commit. On JJ failures, put the recommended commands in the report and continue without guessing a revision or moving unrelated work.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: separate bookmark and PR (recommended; show its name) / commit on the current bookmark / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature bookmark: commit only refresh changes / don't commit.
