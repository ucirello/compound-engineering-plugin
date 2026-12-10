# Committing and pushing with JJ

In stack mode, `references/stack-submit.md` constructs the layers instead; Step 5 publishes them. On the default bookmark with pending work, follow `references/branch-creation.md` before committing. Run all commands from the verified absolute workspace root (see `references/context.md`).

## Change descriptions

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing any message (including stack layers and explainer archival), read the full Go guide and compare several recent complete descriptions, both subjects and bodies, from the history relevant to that commit. Resolve `<verified-history-head>` from the actual task, such as the intended parent or the verified feature history the new commit extends. For example, run `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Keep this style sample separate from the range used to inspect the actual change. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and placement of issue references. Repository-local syntax established by project instructions and `jj log` always wins; within that pattern, use compatible Go guidance for quality, clarity, and structure. If the repository has no history, use explicit project/user instructions and Go guidance without inventing precedent.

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

When a single Implementation Unit is already known for a commit, record its U-ID using the observed syntax; do not hunt for plans or guess a unit. Extend other people's commits without rewriting away their human authorship or trailers. When incorporating someone else's work that will not otherwise land under their name, credit them according to repository conventions, using identities copied from the commits or patch. Never guess an email; credit by name in the body when none is recorded. Omit model and harness attribution.

## Isolate and publish

Inspect working-copy changes and the entire proposed range. Group distinct concerns at file level (2–3 commits maximum; when ambiguous, one is fine). Name only intended files, even for one group. Honor `exclude:<paths>` and keep unrelated edits outside the published ancestry; if already in an ancestor, stop rather than pushing them. Don't take over another person's working change or rewrite published history without authorization.

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- '<exact-path-fileset>' '<exact-path-fileset>')
```

Use literal `file:` filesets or `file()` for paths that contain fileset metacharacters. JJ commits the selected paths and leaves the rest in a new working change. After each group verify `@-` is the intended commit and inspect its diff before proceeding. Excluded files can remain in `@`; report them. Keep the verified published tip separately from `@`. If there are no new selected files, use the exact existing feature tip after verifying its range; when already pushed, this step is a no-op.

Create the feature bookmark on that tip if absent; otherwise move only the verified intended bookmark with `jj bookmark move <bookmark> --from <verified-old-tip> --to <publish-tip>`. If the intended bookmark already points at the selected tip, leave it there. Reconfirm the remote/head repository, bookmark target, existing PR state, and push authority; stop on uncertainty or an unexpected remote change. Apply the **Project publishing gate** against the exact commit state, then push only the intended bookmark:

```bash
(cd "$workspace_root" && jj git push --remote "$head_remote" --bookmark "$head_bookmark")
```

Verify the remote bookmark commit matches the selected tip before relying on the push. Never push the working change merely because it is `@`.
