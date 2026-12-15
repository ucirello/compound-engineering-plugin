# Committing and pushing

For single-PR publication, follow `context.md` for absolute-root commands and `branch-creation.md` when starting on the default bookmark. Stack mode constructs layers per `stack-submit.md`; its Step 5 owns publication.

## Compose every change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and project instructions. Resolve the history anchor from the actual task: use the relevant verified feature tip or parent for a stack layer, or the verified base for fresh work. Inspect several recent subjects **and bodies** from that anchor (use the full commit ID in `history_head`):

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping and issue references. Repository-local syntax from project instructions and JJ history wins; use compatible Go guidance for clarity and structure. With no usable history, use explicit project/user instructions and Go guidance without inventing precedent. A style sample does not replace the verified publication or PR range.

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

Describe what the owned group changes. Include a plan Implementation Unit ID when already known and the group belongs to that one unit; place it according to the observed conventions. Omit it when unclear or spanning units, and do not hunt for a plan. Build on other people's commits without rewriting their authorship or trailers. When porting work that would otherwise lose human credit, preserve names and known identities using the repository's conventions (including its human credit trailers where applicable); never guess an email.

## Commit selected paths and publish the verified tip

Make one commit unless the changed files clearly form distinct concerns, then group at file level (2–3 commits max). Inspect the whole working-copy diff against its parent before selecting each group. Honor `exclude:<paths>`: never select those paths and report them as left out. Do not include ignored files, credentials, build artifacts, or unrelated work. Do not commit a published change, an ambiguous parent, or a group that cannot be safely isolated.

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- "<owned-path-1>" "<owned-path-2>")
```

Pass the full message as a single literal argument (argv preferred), and exact repo-relative file selections, using literal filesets where needed. `jj commit` leaves unselected changes in the new `@`; capture and verify each committed tip and the remaining paths before the next group. Never publish that residual `@`.

Create the feature bookmark at the final verified commit ID, or advance the verified existing bookmark with `jj bookmark move --from "<old-tip-id>" --to "<new-tip-id>" "exact:<feature>"` after checking the target is a descendant and the bookmark still points to the expected old tip. For a new name use `jj bookmark create --revision "<new-tip-id>" "<feature>"` after verifying no unrelated local or remote bookmark already uses it.

Apply the **Project publishing gate** to the exact outgoing commit state. Before pushing, re-verify the local bookmark, signature of the outgoing scope (commit IDs and paths), push remote and PR state. Fetch the exact remote head for an existing branch, verify it is an ancestor of the intended tip, and stop on changed or ambiguous state. If already pushed, this step is a no-op. Otherwise push only the named feature bookmark:

```bash
(cd "$workspace_root" && jj git push --remote "exact:<push-remote>" --bookmark "exact:<feature>")
```

Verify the resulting remote head before Step 5.
