# Committing and pushing

If `references/stack-submit.md` already built the stack layers, skip ordinary Step 3. Step 5 publishes the stack.

If working from the default bookmark, follow `references/branch-creation.md` for the fresh-base and carry-forward decision before committing. Use the absolute workspace root resolved in `context.md`.

## Compose each change description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and compare several recent **subjects and bodies** from the relevant task history. Resolve the history anchor from the actual feature tip or verified base for the change being described; do not substitute a style sample for the reviewed base/head range or assume a particular default bookmark.

```bash
jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax from project instructions and observed history always wins; use compatible Go guidance for clarity, structure, and explaining why. If there is no history, follow explicit project/user instructions and compatible Go guidance without claiming a repository precedent.

**Go source guidance (illustrative; not a repository template):**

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

When a single plan Implementation Unit ID is already in hand for the change, include it using the repository's conventions; omit it when the change spans units, the ID is unclear, or no plan is in hand. Do not hunt for a plan. Add commits on top of other people's commits rather than rewriting away their authors or trailers. When porting someone else's work that would not otherwise land under their name, credit the human author and credited human coauthors using the repository's conventions, copying identities exactly from those commits or the patch. When no email is recorded, credit by name; never guess an address.

## Commit owned files and publish

Scan for naturally distinct concerns and group by whole file. Use two or three changes at most when clearly separable, or one when ambiguous. Honor `exclude:<paths>`: leave those files in the working copy exactly as found and report them. JJ snapshots eligible working files automatically; only explicitly selected files belong in the changes this run publishes. Do not use a bare `jj commit`, a broad fileset, or interactive hunk selection.

For each group, pass the entire dynamically composed message as one `-m` argument and an explicit list of verified repo-relative filesets. For unusual path names, use `file:` filesets encoded as string literals. Record the resulting commit ID from `@-` before the next group; `@` becomes the working change containing the remaining edits.

```bash
jj commit -m "$message" -- file1 file2 file3
```

Pass the multiline `$message` as data, preserving its newlines and line breaks (including in PowerShell); do not interpolate it into command source. Verify the selected paths and confirm excluded or unrelated changes are absent from the resulting outgoing range.

If the working change is already a published tip, do not rewrite it just to commit or push; use the safe decision path if the requested grouping would rewrite published history. If there are only pre-existing feature commits to push, retain their descriptions and authors and use the verified feature tip. Otherwise advance only the intended bookmark to the last owned commit using `jj bookmark set -r <verified-tip-id> -- <branch-name>`. Do not move unrelated bookmarks or use `--allow-backwards`.

Apply the **Project publishing gate** to that exact tip. Immediately before pushing, verify the selected bookmark, push remote and repository, full tip ID, current remote head (or confirmed absence), and existing PR association. An already-pushed tip with no owned changes to commit is a no-op. A conflicting or diverged bookmark, a non-fast-forward update, or uncertain push authority is a blocker; do not force, overwrite another branch, or guess. For a verified push:

```bash
jj git push --remote "exact:$head_remote" --bookmark "exact:$branch_name"
```

Verify the exact pushed commit on the remote and carry that identity into Step 5.
