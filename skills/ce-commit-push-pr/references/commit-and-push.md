# Committing and pushing

If stack mode already constructed the layers, skip ordinary commit/push and continue to Step 5 through Step 4. Otherwise follow the absolute workspace-root command convention in `references/context.md`. For work on the default base, first follow `references/branch-creation.md`.

Scan the changed files for naturally distinct concerns. Make one commit when ambiguous, or two to three whole-file groups when clearly distinct. Honor `exclude:<paths>`: leave and report those files; never include unrelated working changes. Inspect the full diff and each selected group. When a plan Implementation Unit ID is already in hand and this commit covers only that unit, include its U-ID in the message in a way consistent with repository conventions; do not hunt for a plan.

## Message standards (ordinary, stack, and explainer commits)

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and examine several recent subjects **and bodies** from the actual target ancestry: `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Resolve the history head from the task (for instance, the verified parent for the change being described); a style sample never replaces a reviewed base/head range. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping and issue-reference placement. Project instructions and repository-local syntax always win; apply compatible Go guidance to clarity and structure. With no history, use explicit project/user instructions and Go guidance without inventing a precedent.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance, not a mandatory repository template):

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

Add commits on top of other people's commits; never drop their author or trailers by rewriting their work. When a new commit carries someone else's work that would not otherwise land under their name, credit the exact human identities and emails recorded on the source commits, trailers or patch. Use the repository's human-credit convention and preserve their names in the body if trailers are not supported. Never guess an email.

## Commit and publish the exact tip

For each group use `(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- <owned-path-filesets>)`. Pass the complete multiline message as one literal argument. Use exact `file:` filesets for individual paths and verify the group is nonempty; a pathless call commits the whole working change. JJ leaves all unselected changes in a fresh `@` above the committed group. Capture each committed tip, and verify the resulting chain excludes all unrelated and excluded paths. If an existing bookmark followed the working change through a split, verify its target and never publish it until it names the intended committed tip.

Apply the **Project publishing gate** to that exact tip. Re-confirm head repository, remote, bookmark, local tip and open-PR state. Verify the remote tip is an ancestor of the intended commit when updating an existing branch; if it diverges, stop rather than rewriting an existing remote branch. Create the feature bookmark with `jj bookmark create <bookmark> -r <verified-tip>` if absent, or move only the verified feature bookmark with `jj bookmark move <bookmark> --to <verified-tip>`. Push only that name:

```bash
(cd "$workspace_root" && jj git push --remote "<verified-head-remote>" --bookmark "<verified-bookmark>")
```

If the exact intended tip is already pushed, no push is needed. Do not publish an empty `@` or unrelated changes above the intended tip.
