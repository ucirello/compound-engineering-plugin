# Committing the refresh

Skip if no files changed. From the absolute workspace root, resolve the working-copy parent, applicable bookmark, remote default bookmark, and unrelated changes. Capture the exact refresh paths, including any changed `CODING_STANDARDS.md`, and inspect their diffs. If a path also holds unrelated edits, stop and report the overlap rather than committing it.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Read the full Go guide before composing. Resolve the history anchor from the verified task base or working-copy parent, then run `(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')` to compare several complete subjects and bodies. Observe prefixes, casing, tense, separation, wrapping, and issue placement. Repository instructions and observed syntax win; apply compatible Go guidance for clarity. When there is no history, use explicit instructions and compatible Go guidance without inventing a pattern.

Source guidance from the Go guide (example only):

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

Summarize the refresh. In the description body and PR body, when applicable, list every worth-based cut or Delete and every standards change with its quoted evidence.

Commit only verified refresh paths with `(cd "$workspace_root" && jj commit -m "$description" -- "${refresh_paths[@]}")`, using exact literal filesets for those paths. Verify the new parent is the refresh change and unrelated changes remain outside it. Before moving or creating a bookmark, verify its exact current target and the intended new revision; never move an unrelated, divergent, or uncertain bookmark. For PR delivery use `jj git push` for the verified bookmark and remote, then `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create ...)` against the verified head and base. If a step fails, preserve the completed state and report the bookmark/change IDs and remaining recommended commands.

Non-interactive defaults: from the default bookmark, use a separate descriptive bookmark for the refresh and attempt a PR; from a feature bookmark, make a separate refresh change and advance that bookmark only when verified safe. If PR creation fails, report the pushed bookmark. Interactive: ask using the blocking-question flow. On the default bookmark offer separate bookmark plus PR (recommended; name it), commit directly, or skip committing. On a clean feature bookmark offer commit to it (recommended), separate bookmark, or skip. On a dirty feature bookmark offer a selective refresh-only commit or skip.
