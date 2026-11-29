# Committing and pushing

If `references/stack-submit.md` built the stack layers, skip the ordinary commit and push; Step 5 submits the stack. For default-bookmark work, follow `references/branch-creation.md` first.

## Message standards (ordinary, stack, and explainer commits)

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and run from the target workspace's absolute root `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Resolve the anchor from the actual task (e.g. the verified parent of the work or the relevant branch tip); this sample never replaces the review range. Compare several complete subjects **and bodies** for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax from project instructions and this history always wins; apply compatible Go guidance for clarity, structure, and the reasons behind the change. With no history, follow explicit project/user instructions and Go guidance without inventing precedent.

Source guidance from the Go wiki, not a mandatory repository template:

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

## Scope and execution

Scan changed files for naturally distinct concerns. If they clearly group into separate logical changes, create separate commits (2–3 max). Group at file level only. When ambiguous, one commit is fine. Honor `exclude:<paths>`: never include them and report them as left out. Include an already-known single plan Implementation Unit ID using repository conventions; do not hunt for a plan or invent an ID. Apply the message standards above for every group.

Add your changes atop other people's changes, not by rewriting their authorship or trailers. When carrying human work that will not otherwise land under its author's name, preserve that credit using repository conventions. For human trailers, copy identities exactly from the original changes or patch; credit by name when no email is recorded. Never attribute work to a model or harness.

Verify `@` is based on the intended feature tip, identify all owned paths including both endpoints of owned renames, and commit exactly the group. Stop if finalizing `@` would also rewrite a default, published, or unrelated bookmark, or unrelated descendants. With `file:` filesets, pass each path literally, not as a glob. Supply the full composed message as one literal argument (for multiline content use the shell tool's argv or a safely quoted variable).

```bash
jj commit -m "<message composed from the standards above>" -- "file:<owned-path-1>" "file:<owned-path-2>"
```

`jj commit` leaves unmatched changes in the new `@` and does not advance bookmarks to that new change. Verify each finalized revision and the unmatched diff; never move the bookmark to an `@` that still contains excluded or unrelated changes. Record the exact finalized head ID (if already committed, use the verified existing head).

Then apply the **Project publishing gate**. Immediately before pushing, re-confirm the intended remote and bookmark, the exact finalized head, and the PR state per Context. Refresh the exact remote bookmark; distinguish a verified absent remote branch from an unavailable query. Create the feature bookmark at that head or move the intended existing bookmark forward to it only after verifying ancestry, remote ownership, and no intervening update. Require any existing remote tip to be an ancestor of the finalized head; JJ's lease is not permission to rewrite published work. Launch only the exact bookmark push:

```bash
jj git push --remote "<head-remote>" --bookmark "exact:<feature-bookmark>"
```

Verify the pushed bookmark's exact commit. If the working copy is clean and the verified head is already pushed, this step is a no-op.
