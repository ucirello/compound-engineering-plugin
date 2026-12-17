# Committing and pushing

If `references/stack-submit.md` built the stack, skip the single-bookmark path; Step 5 submits it. For work on the default bookmark, follow `references/branch-creation.md` first.

## Compose every change description

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide and the applicable repository instructions before composing. Resolve the history anchor from the task (the verified destination history for new work or the existing verified feature history when adding to it). Run this from the target workspace; sample history separately from any exact PR comparison:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Substitute the verified revision for `<verified-history-head>`. Compare several full subjects and bodies for prefixes, casing, tense, subject/body separation, wrapping, and issue-reference placement. Repository-local syntax wins; use compatible Go guidance for clarity and structure. If there is no history, use explicit project/user instructions and compatible Go guidance without inventing a precedent.

Go source guidance, illustrative and subordinate to the observed repository pattern:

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

Include a known, uniquely applicable implementation-unit ID in the repository's style; do not hunt for a plan or force one ID onto multiple units. Preserve human contributor credit when their work would otherwise land without their name; use the project's convention and copy any recorded identities exactly. Never guess an email. Add new work above other people's commits rather than rewriting theirs.

## Commit only owned paths

Scan for distinct logical concerns; use at most two or three whole-file groups, one when ambiguous. Honor `exclude:<paths>`: leave those edits intact and report them. If owned and unrelated edits cannot be separated by path, stop rather than including them. Verify `@` descends from the intended exact feature parent and is not a published or unrelated change.

For each group, pass its exact files as separate `file:` filesets (quote each argument; verify deletions and both sides of renames):

```bash
(cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'file:path/to/owned-file' 'file:path/to/another-owned-file')
```

Pass the entire message as a literal multiline argument. `jj commit` keeps selected changes in the committed parent and moves remaining changes to the new `@`; never omit the path list. Verify that the resulting parent contains exactly the intended group and unselected changes remain intact. Capture its full commit ID. Move only the verified feature bookmark to the last committed group with `jj bookmark set "<feature>" -r "<captured-commit-id>"`, after checking the prior bookmark tip is an ancestor. When committing nothing new, use the exact verified existing feature tip, never `@` merely because it is current.

Apply the **Project publishing gate** to that revision. Just before pushing, re-verify the head repository, explicit remote, bookmark and exact commit, and that moving the remote bookmark would be a fast-forward (or its name is verified unused). Use `jj git push --remote "<head-remote>" --bookmark "exact:<feature>"`. If the exact target is already pushed, skip the push. Stop on rejected or uncertain authority, divergent history, or changed topology; never force an unapproved rewrite.
