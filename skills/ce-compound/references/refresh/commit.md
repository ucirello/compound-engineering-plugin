# Committing the refresh

Skip if no files changed. From the absolute workspace root, verify the current task bookmark, its intended base/default, and the refresh-only diff. Commit only refresh changes, including any `CODING_STANDARDS.md` changed by the refresh. If a file mixes unrelated and refresh edits, use JJ interactive selection and inspect the selected diff; if separation cannot be verified, stop and report the blocker.

Read https://go.dev/wiki/CommitMessage in full and the project's active instructions. Read several real subjects and bodies from the verified task-relevant history anchor:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Go Wiki excerpt (an example of a project's conventions):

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

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards. Project style controls case, verb form, separators, wrapping and issue references. Summarize the refresh; the commit and PR bodies list each worth-based cut or Delete and each standards change with its quoted evidence.

Non-interactive defaults: on the verified default, commit the refresh separately, create a descriptive bookmark at that commit and attempt a PR; on a verified feature bookmark, commit the refresh separately and advance that bookmark after verifying ancestry. On failure, report the bookmark, completed steps and exact remaining commands. If the bookmark or base cannot be verified, report the blocker.

Interactive: ask (per Blocking questions), with the recommendation first. On the default: separate bookmark + commit + PR (recommended; name the bookmark) / commit directly / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. With unrelated changes: commit only selected refresh changes / don't commit.

Use `(cd "$workspace_root" && jj commit -m '<dynamically composed message>' -- <verified refresh filesets>)`. Verify the committed change and that unrelated changes remain separate before creating or advancing a bookmark. Use `jj git push --bookmark` for the verified bookmark and run `gh pr create` from the same absolute root with `GIT_DIR` set to the successful result of `jj git root`. Reuse any existing isolation and follow `ce-worktree` for any authorized creation or retirement.
