# Committing the refresh

Skip if no files changed. Resolve the absolute workspace root, the current bookmark or detached change, and the remote-designated default bookmark. Inspect pending work and record exactly which paths this refresh modified, including `CODING_STANDARDS.md` if applicable. Use [JJ's command reference](https://docs.jj-vcs.dev/latest/cli-reference/) for the change operation, running JJ from the absolute workspace root.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full guide and compare several complete descriptions (subjects and bodies) from the verified history the refresh will land on: `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare package or other subject prefixes, casing, tense, the subject/body boundary, wrapping, and issue-reference placement. Repository-local instructions and observed syntax win; apply compatible Go advice for clarity and structure. Where there is no history, follow explicit project/user instructions and compatible Go guidance without inventing a precedent.

Go source guidance, not a mandatory repository template:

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

Summarize what was refreshed. The description body and any PR body list each worth-based cut or Delete and each standards change with its quoted evidence.

Non-interactive defaults: on the default bookmark, publish a separate refresh bookmark named for the topic and attempt a PR through `ce-commit-push-pr`, passing the verified bookmark and the refresh change so its handoff excludes pending work. If PR creation fails, report the bookmark. On a feature bookmark, create a separate refresh change on that line of work. If JJ operations fail, report the recommended commands and continue.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: separate bookmark, refresh change and PR (recommended; name the bookmark) / commit directly on the current line / don't commit. On a feature bookmark with only refresh changes: commit on that line (recommended) / separate bookmark / don't commit. With unrelated changes: commit only refresh paths / don't commit.

Before committing, verify the refresh diff is wholly owned on the selected paths; if a path also has unrelated edits, isolate only the owned hunks or leave it pending and report the blocker. For owned paths use `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- <owned-paths>)`; if no unrelated paths or hunks exist, commit the whole refresh change. Verify the committed diff and the retained unrelated work before advancing any bookmark to the intended change. Leave the default bookmark in place on the separate-bookmark path.
