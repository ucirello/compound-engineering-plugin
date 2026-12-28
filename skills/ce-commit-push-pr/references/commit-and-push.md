# Committing and pushing

If `stack-submit.md` already built its layers, skip ordinary commit and push; Step 5 submits them. If starting on the default bookmark, follow `branch-creation.md` first.

## Compose the JJ change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide and read several recent subjects **and bodies** in the target workspace before composing. Resolve the history head from the actual task (for example, the verified feature parent or layer base); from the target workspace's absolute root run `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`, substituting the verified revision. This is a style sample, never a substitute for an exact review range. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by active instructions and history always wins. Apply compatible Go guidance to clarity, structure, and brevity; without history, use explicit project/user instructions and Go guidance without inventing precedent.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance, including the illustrative example, not a mandatory repository template):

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

When a plan Implementation Unit ID is already in hand and the change belongs to that unit, include the ID in the message following the repository's syntax. Do not hunt for a plan or claim a unit when the change spans units or the ID is unclear.

Build on top of other people's commits; do not rewrite their authorship or trailers. When your change carries human work that will not otherwise land under its authors' names, credit the authors and co-authors from their commits or patch, using the repository's credit format. Copy recorded identities exactly; when an email is unknown, credit the contributor by name in the body rather than guessing.

## Commit the owned paths

Scan changed files for naturally distinct concerns and create separate changes (2–3 max) only when clear. Group at whole-file level; otherwise one change is fine. Resolve ownership first and honor `exclude:<paths>`: leave those paths in the working copy, uncommitted, and report them. Do not use a pathless commit, and do not commit `@` when it is an existing shared or already-published change. If ownership overlaps within a file or the working-copy change cannot safely be committed as a new change, stop.

From the absolute workspace root, for each group:

```bash
jj commit -m "<message composed from the standards above>" 'file:"file1"' 'file:"file2"'
```

Pass the full message as one literal argument. Use one exact `file:` fileset per owned path (escape any fileset metacharacters); JJ keeps the named changes in the described commit and moves the remaining changes into the new working-copy commit. Verify the result and that excluded paths remain outside the publish set. A clean working copy with an already-pushed feature head needs no new commit or push.

## Publish the exact verified tip

Record the full commit ID of the last owned commit. Re-check the feature bookmark and publishing remote. Create a new bookmark with `jj bookmark create "<bookmark>" -r "<verified-tip>"`, or advance an existing bookmark with `jj bookmark set "<bookmark>" -r "<verified-tip>"` only from its verified previous tip to a descendant. Never use backwards movement, a forced update, or the default bookmark. Fetch and verify the remote bookmark (or verify its absence for a new bookmark); a divergent or ambiguously owned remote bookmark blocks the push. Inspect all commits the remote will receive, not just the last commit, for scope. Apply the **Project publishing gate** to that state, then re-verify bookmark, remote, and PR state immediately before:

```bash
jj git push --remote "<verified-head-remote>" --bookmark "exact:<bookmark>"
```

Keep the bookmark on the verified published commit, leaving `@` and any unrelated edits out of the push. Confirm the remote now reports that exact commit. Do not publish a moving working-copy revision.
