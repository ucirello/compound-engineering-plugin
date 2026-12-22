# Commit a scoped fix in a non-interactive run

Both non-interactive modes commit only verified fix-owned files. Before composing a message, read the full [Go commit message guide](https://go.dev/wiki/CommitMessage), the project's active instructions, and several recent subjects and bodies from the verified pre-fix branch tip:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Compare package names or prefixes, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax established by project instructions and history wins over the Go guidance. Apply compatible advice for clarity and structure. Without history, use explicit project/user instructions and the Go guidance without inventing a precedent. Preserve the mode's semantic requirements and any issue reference the tracker requires in the commit.

Go source guidance (illustrative, not a repository template):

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

Before committing, verify that `@` has the expected parent and that the selected feature or PR bookmark can advance to the fix without rewriting unrelated history. Stop before committing on conflicts, ambiguous scope, or a moved bookmark. Commit with explicit, literal workspace-relative filesets for the verified file list:

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'file:"<fix-owned-path>"')
```

Pass one fileset per file, with paths properly escaped as fileset string literals. Unrelated changes remain in the new working-copy change. Verify the resulting fix commit ID and file scope, then advance only the verified bookmark if needed: `(cd "$workspace_root" && jj bookmark move "$bookmark" --from "$verified_previous_tip" --to "$fix_commit")`. Verify the bookmark at the exact fix ID before reporting success or pushing. If the update fails after committing, retain the local fix and report its ID and incomplete handoff through the current mode; never force the bookmark or claim it was advanced.
