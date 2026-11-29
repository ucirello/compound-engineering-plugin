# Committing and pushing with JJ

Run from the target workspace's absolute root, as in `context.md`. If working from default history, follow `branch-creation.md` first. Stack mode uses the layer preparation in `stack-submit.md` instead of the ordinary commit and push; Step 5 owns publication.

## Compose descriptions

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide before composing. In the absolute target workspace, resolve the relevant history head from the intended parent or bookmark and pin its commit ID. Examine several full recent descriptions with `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'`. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Project instructions and the observed repository-local syntax always win; apply compatible Go guidance to the message's clarity and structure. With no history, use explicit project/user instructions and compatible Go guidance without inventing precedent. This sample establishes style; it does not replace the range being published.

**Go source guidance (including the example; never a mandatory repository template):**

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

Describe each group's actual change and why it matters; retain any known issue reference with its intended closing or non-closing meaning. If a plan Implementation Unit ID is already in hand and the group maps to that single unit, identify the unit in the message using local syntax. Do not hunt for a plan or guess a unit. Build on others' commits without rewriting away their human authorship or trailers. When the change ports another person's work that would otherwise lose human credit, preserve the recorded identity and credit using local conventions; never guess an email. Do not add skill, model, or harness attribution.

## Commit only the owned paths

Inspect `jj status`, the actual diff, and local untracked/ignored paths. JJ snapshots eligible files into `@` automatically. Determine which complete path changes belong to this request, honoring `exclude:<paths>` even if they were already in `@`. Include both sides of a rename and inspect every commit already in the proposed publish range for excluded changes. If ownership, co-edited paths, or a requested exclusion in published history cannot safely be resolved, stop and report rather than mixing scopes or rewriting history. For clearly distinct concerns, use at most two or three whole-file groups; otherwise use one.

If `@` is the verified mutable unpublished working change holding the next group, from the workspace root run:

```bash
jj commit -m "<message composed from the standards above>" -- 'file:"<owned-path-1>"' 'file:"<owned-path-2>"'
```

Pass the full message as one literal argument, with any newlines intact. JJ leaves the other changes in the new working-copy child; re-inspect that child and verify each committed group's exact diff. A bookmark already attached to the committed working change follows its rewrite: verify that this is only the owned bookmark and that its target is the committed group. Stop on conflict or unexpected bookmark movement. If there is nothing to commit, keep the existing verified feature tip. Do not publish a dirty or empty working child just because it is `@`.

## Push the verified bookmark

Refresh the selected remote and compare the local, tracking, and intended commit IDs. Refuse non-fast-forward movement, conflicts, unknown authority, or unexpected commits unless a separate explicitly authorized operation resolves them. Create a new feature bookmark when needed, or fast-forward the existing owned bookmark with `jj bookmark move --from <verified-old-tip> --to <verified-publish-tip> 'exact:<bookmark>'` unless it is already at the intended tip; verify the exact resulting ID. Never move the default bookmark or unrelated bookmarks. Evaluate the **Project publishing gate** on those exact commits. Immediately recheck workspace, bookmark, remote, commit and PR state, then run:

```bash
jj git push --remote 'exact:<head-remote>' --bookmark 'exact:<bookmark>'
```

If the verified remote tip already equals the publishable tip, skip the push. Verify the remote bookmark and exact commit after success. A failed or uncertain push leaves the PR write blocked until the remote state is verified; never force or blindly retry.
