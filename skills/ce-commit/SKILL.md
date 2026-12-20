---
name: ce-commit
description: Save local changes as Jujutsu commits with clear, repository-appropriate messages. Use when the user asks to commit or save working-copy changes.
---

# Jujutsu Commit

Commit logical groups from the current working-copy change. No push or PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each selected group is committed on a local topic bookmark with an explicit file list and an outcome-focused message, and the selected changes are no longer in the working-copy diff. Leave excluded or unrelated work in the working copy.

## Inspect the workspace

Use the target JJ workspace's **absolute root** as the shell tool's working directory for each command. Run commands as separate calls with arguments appropriate to the shell.

1. Read `jj status`, `jj diff`, and `jj diff --name-only` for `@`. JJ snapshots ordinary new files into `@`; inspect any snapshot warnings for files left untracked. Stop if there is nothing to commit. Keep unresolved conflicts out of the selected groups; stop and report the conflict if the intended group cannot be committed without it.
2. Identify `@`, its parents, and its bookmarks with `jj log -r '@ | parents(@)'` and `jj bookmark list -r '@ | parents(@)'`. An empty `@` above a committed change is normal; do not recommit its parent. Inspect `jj log -r 'children(@)'` before rewriting `@`: stop if doing so would rebase unrelated descendants. Do not overwrite an unrelated existing description or commit through an immutable change.
3. Select the topic bookmark before committing. Reuse an unambiguous local task bookmark at `@` or its direct parent. Otherwise choose an unused topic name derived from the change, with a suffix on collision; check `jj bookmark list --all-remotes`. Never advance a default bookmark (`main`, `master`, or the repository's actual default). Use the known repository default or verified `trunk()` and its associated bookmarks; if needed for a GitHub repository, obtain the default with `GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` from the same absolute root, or pass the resolved `jj git root` result as the command's `GIT_DIR` environment variable. Stop if `@` itself carries a default, unrelated, or ambiguous bookmark: committing it would rewrite that bookmark's target. A default bookmark on a parent is left in place.

## Compose the message

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and inspect several recent **full subjects and bodies** from the verified history relevant to this task. Resolve the head to a commit ID: normally use the parent of `@`, or the verified task base or topic history if that better represents the destination. On multiple-parent history, establish which lineage is relevant rather than taking an arbitrary parent. At the target workspace's absolute root, substitute that ID in:

```text
jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Follow explicit user and project instructions and the observed local syntax. Use compatible Go guidance to make the subject concise and outcome-focused and the body explain motivation or trade-offs when needed. If the repository has no prior messages, use explicit user/project instructions and the Go guide without inventing a local convention. If the guide or relevant history cannot be read, surface that limitation before composing.

When a commit maps to a single plan Implementation Unit already in hand, include its U-ID where compatible with local syntax. Do not search for a plan or add an ID for ambiguous or multi-unit changes. Credit people whose authored work is being ported or applied and would not otherwise land under their names, including authors credited by the source changes. Use the repository's accepted form; if it permits human co-author trailers, copy names and emails exactly from the source. Use the body where trailers are disallowed or an email is unavailable.

### Go Wiki excerpts (source guidance; repository syntax governs)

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

## Commit and verify

1. Make one commit unless the files clearly split into distinct concerns; then make two or three file-level groups at most. Honor `exclude:<paths>` in every group. There is no index to stage: the filesets select exactly what stays in the committed change, and remaining edits move to the new `@`. Inspect summary output for renames and include both endpoints if the rename belongs in the group; if an endpoint is excluded, leave the rename out. If a merge cannot be safely represented with the selected files, stop rather than committing an unverified merge.
2. Immediately before each commit, recheck `jj status`, the selected diff, and bookmark targets. Pass the complete message as a single `-m` argument with literal newlines, using the shell's literal quoting or argument-array support. Pass each verified workspace-relative path as its own exact `file:` fileset, quoting the fileset string and the shell argument as needed for special characters. Always include at least one path; a bare commit would take all changes.

   ```text
   jj commit -m '<complete message>' -- 'file:"<first path>"' 'file:"<next path>"'
   ```

3. Verify the new commit from the new `@`'s parent, including its ID, message, and file list (`jj log -r 'parents(@)'` and `jj diff -r '@-' --name-only`). Create the selected new topic with `jj bookmark create <topic> -r <verified-commit-id>`. If reusing a topic that already points to the new commit, leave it there. Otherwise advance only that topic from its verified previous commit to the verified descendant using `jj bookmark move --from <verified-previous-id> --to <verified-commit-id> 'exact:<topic>'`. After each group, check the bookmark target before continuing. If the bookmark or working copy changed unexpectedly, stop and report any commits already made and remaining work.
4. Run `jj status` and report each commit ID and subject, the topic bookmark, and any excluded or other remaining paths. Stop once every intended group is committed.
