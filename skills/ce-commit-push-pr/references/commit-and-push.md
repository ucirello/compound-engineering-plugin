# Committing and pushing

If [stack construction](stack-submit.md) already committed the layers, continue to Step 4; Step 5 submits the stack. For work on the default bookmark, first follow [branch creation](branch-creation.md). Run every JJ command from the target workspace's absolute root.

Scan changed files for naturally distinct concerns. Use whole-file groups (2–3 commits at most), or one commit when the split is unclear. Honor `exclude:<paths>`: keep those paths and all unrelated work out of every published commit, and report the exclusions. When a plan Implementation Unit ID is already in hand and applies to this commit, include it using the repository's conventions. Do not hunt for a plan; omit the ID when there is no applicable unit or the commit spans units.

Add commits on top of other people's work, preserving their authors and trailers. If a commit incorporates human work that will not otherwise land under its author's name, preserve author and co-author credit using the repository's conventions: copy verified identities from the original commits or patch, and credit by name when no email is recorded. Do not add model or harness attribution.

## Compose each message

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and inspect several recent complete subjects **and bodies** in the actual task's history, for example `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Resolve the history anchor from the task's verified parent, branch tip or PR head. Keep the style sample separate from any exact review range. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and history always wins. Apply compatible Go guidance within that pattern: keep the subject concise, explain the motivation in the body where needed, wrap readably, and distinguish related issues from issues actually closed. If there is no history, use explicit project/user instructions and the Go guide without inventing a precedent.

**Go source guidance and example** (illustrative, subordinate to repository-local syntax):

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

## Commit and publish

Ensure `@` is the intended unpublished working change, not someone else's change, has the intended parent, and is conflict-free. For each group, pass the full message literally as one argument and list only exact workspace-relative path filesets (`file:<path>`):

```bash
jj commit -m "<message composed from the standards above>" -- "file:<owned-path-1>" "file:<owned-path-2>"
```

JJ leaves remaining paths in the new `@` on top. Inspect each committed diff, then record the exact final owned tip (often `@-`) and verify that the entire outgoing range excludes unrelated or unpublished work. A clean empty `@` does not mean no commits to push.

Apply the **Project publishing gate** to that exact tip. Verify the local bookmark, its reported tracking state, the fetched remote tip and the repository URL. Create a new feature bookmark or set an existing one to the verified tip only when the move is a verified fast-forward and does not overwrite unrelated state. Re-read its exact target, then push just that bookmark to the verified, authorized remote:

```bash
jj git push --remote 'exact:<verified-head-remote>' --bookmark 'exact:<verified-feature-bookmark>'
```

If the bookmark is already at the verified remote commit, the push is a no-op. Stop on conflicts, a changed destination, an unapproved rewrite, denied permissions, or unknown push authority. After a successful push, verify the remote bookmark's exact commit before applying or handing off the PR.
