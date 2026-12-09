# Committing and pushing

If `references/stack-submit.md` already built the stack layers, skip ordinary single-bookmark commit and push. Step 5 publishes the stack. For feature work on the default bookmark, follow `references/branch-creation.md` first.

## Compose every change description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full [Go guide](https://go.dev/wiki/CommitMessage). Resolve the history head relevant to the intended change or layer in the target workspace. Read and compare several recent full subjects **and bodies**, for example:

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Use the verified target history, excluding the work being newly described from the sample. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Project instructions and observed repository-local syntax always win. Use compatible Go guidance to make the subject concise and actionable and the body explain why the change is needed and what reviewers should know. With no local history, follow explicit project/user instructions and then Go guidance; do not invent a repository precedent. Keep the actual review range separate from the style sample.

Verbatim excerpts from the Go guide follow as source guidance, not a repository template:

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

Mention the plan Implementation Unit ID when one is already in hand and the change belongs to that unit. Do not hunt for a plan; omit it when the change spans units, the unit is unclear, or none is in hand. Preserve other people's commits, authors, and trailers. If your change incorporates human work that would not otherwise land under its author's name, credit its authors and named coauthors using the repository's practice. Copy identities exactly from commits or the patch where applicable; if an email is absent, give name credit without inventing one.

## Commit groups and publish the verified bookmark

Group work by file into naturally distinct concerns (up to two or three changes); one is fine if no clear split exists. Select explicit exact file paths in each group. Honor `exclude:<paths>` even when JJ already snapshotted them: leave them in `@`, exclude them from every group, and report them. Stop if an excluded path is already committed in the proposed range or shares a file with owned changes and cannot be excluded safely. Confirm the selected paths and their content with `jj diff -r @` before each change, then pass the full description as one literal argument:

```bash
(cd "$workspace_root" && jj commit -m "$message" -- 'file:"path/to/owned-file"' 'file:"path/to/another-owned-file"')
```

After each commit, verify the new completed revision (`@-` when it is the single parent), its parent and its exact paths, and check that the remaining working-copy content is intact. Do not leave the publishing bookmark on a dirty `@`. Advance only the intended feature bookmark to the last verified completed revision using `jj bookmark move <bookmark> --to <commit-id>`; if it already points there, leave it. If JJ reports a backwards, divergent, conflicted, or shared-bookmark move, stop and reconcile without forcing. When no new commit is needed, use the already verified feature tip.

Apply the **Project publishing gate** to the exact tip. From `workspace_root`, verify bookmark identity and tip, head remote URL, push authority, and any existing PR head again. Refresh the exact tracked remote branch where present, check that the update is a fast-forward, and use `jj git push --dry-run` with the same remote and bookmark selection to review the proposed update. Stop on divergence, uncertain state, or any difference from the intended push. Push just the verified bookmark:

```bash
(cd "$workspace_root" && jj git push --remote "$head_remote" --bookmark "exact:$bookmark")
```

If the exact revision is already pushed, this step is a no-op. Re-verify the remote and published commit after a successful push.
