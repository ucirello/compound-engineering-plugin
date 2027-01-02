# Committing and pushing

If `references/stack-submit.md` already built and committed the stack layers, skip the ordinary single-bookmark commit and push. Step 5 publishes the layers and applies per-layer descriptions.

If you are on the default branch, creating the feature branch has to handle three things: a stale local `<base>`, unpushed commits on local `<base>`, and uncommitted changes that collide with the fresh remote base. Read `references/branch-creation.md` and follow its decision flow before continuing.

Scan changed files for naturally distinct concerns. If they clearly group into separate logical changes, create separate commits (2–3 max). Group at file level only. When ambiguous, one commit is fine.

Commit each group by exact workspace-relative file path. **Honor `exclude:<paths>` when the invocation carries it.** Leave and report excluded files. Inspect the whole outgoing range, including existing commits, so an excluded path already present in a commit cannot slip into the push. Report an unsafe scope rather than rewriting someone else's work.

Add your commits on top of other people's commits on this bookmark; never rewrite theirs in a way that drops their author or trailers. When new work carries a human contributor's work that would otherwise land without their name, preserve their credit using the repository's conventions. Copy identities exactly from commits or patches; when no email is recorded, credit by name. When a plan Implementation Unit ID is already in hand and the commit belongs to that unit, include it in the message using the repository's conventions. Do not hunt for a plan or add a unit ID for cross-unit or unclear work.

## Compose each change description at runtime

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before writing any message for ordinary shipping, stack layers, or explainer archival, read the full Go guide and the active project instructions. Resolve the history anchor from the actual task (the intended parent lineage of the change being described). From the target workspace's absolute root, examine several full descriptions, including both subjects and bodies:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, case, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and JJ history always wins over conflicting Go guidance. Within that observed pattern, apply compatible Go advice for clear subjects, useful bodies, readable wrapping, and accurate links. If there is no history, use explicit project/user instructions and compatible Go guidance without inventing precedent. Keep this history sample separate from the actual range to publish or describe.

Go source guidance (illustrative, subordinate to repository-local conventions):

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

## Commit the selected paths

Check that `@` is the mutable working change intended for this group, with no unresolved conflicts. For an already described change, verify its ownership and intent before renaming or splitting it. Pass the entire message as one literal argument, and use exact `file:` filesets, including both endpoints of each intended rename:

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'file:src/example.py' 'file:docs/example.md')
```

The selected paths stay in the new commit; all other changes remain in its working-copy child. Verify `@-` contains only the selected group and verify remaining work was preserved. Repeat for each group. Remember the last accepted commit, or the already committed verified tip when there was nothing to commit. Create the intended feature bookmark at that tip if needed, or move only that bookmark by exact name after checking its previous target and confirming this is a forward update. Do not move the default, an unrelated bookmark, or the feature bookmark onto a residual working change.

Apply the **Project publishing gate** to the exact outgoing state. Immediately before publishing re-verify the bookmark's full target ID, remote URL, current remote branch tip, and outgoing range. Verify the remote tip is an ancestor for updates; a JJ lease by itself does not authorize a non-fast-forward update. A new remote branch must still be absent, and permission must be known. Never redirect a failed push to a guessed remote or bookmark.

```bash
(cd "$workspace_root" && jj git push --remote "<verified-head-remote>" --bookmark "exact:<feature-bookmark>")
```

Verify the actual remote branch points to the intended commit. If no intended changes remain and all commits are already pushed, this step is a no-op.
