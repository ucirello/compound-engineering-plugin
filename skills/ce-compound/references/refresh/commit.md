# Committing the refresh

Skip if no files changed. Inspect `jj status`, `jj diff`, and bookmarks at `@` and its parent(s), running JJ from the absolute target workspace root. Resolve the exact destination bookmark and change, and check whether any path mixes refresh edits with unrelated edits. Commit only the refresh-owned changes, including any `CODING_STANDARDS.md` changed here. Use `jj commit <verified-owned-paths> -m "<message composed from the standards below>"` for separable changes and verify the resulting commit and remaining working copy. When edits on a path cannot be separated safely, leave them uncommitted and report the blocker.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.** Before composing, read the full guide and compare several recent subjects and bodies with `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Substitute the relevant history head of the verified destination. Observe prefixes, casing, verb tense, subject/body separation, wrapping, and issue references. Repository and user instructions and observed local conventions govern syntax; apply compatible Go guidance for clarity and structure. If there is no history, use explicit instructions and the guide without claiming a local precedent. The change description and PR body summarize the refresh and list each worth-based cut or Delete and each standards change with its quoted evidence.

Go source guidance (illustrative, not a repository template):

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

Non-interactive: at the verified default bookmark, put the refresh commit on a new, unused bookmark named for the refresh, push that bookmark with `jj git push --bookmark`, and attempt the PR with `(cd "$workspace_root" && export GIT_DIR=$(jj git root) && gh pr create ...)` for the verified base/head. If PR creation fails, report the bookmark. At a verified feature bookmark, make a separate refresh change on that history and advance only that bookmark if needed. If targets or ownership are unclear, stop and report the recommended recovery commands without guessing.

Interactive: ask using the blocking question, with the recommendation first. At the default bookmark: new bookmark with commit and PR (recommended, name it in the option) / commit directly to the current bookmark / leave uncommitted. At a clean feature bookmark: commit to it (recommended) / use a separate bookmark / leave uncommitted. With unrelated edits: commit only separable refresh changes / leave uncommitted.
