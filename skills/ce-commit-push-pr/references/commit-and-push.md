# Committing and pushing

If stack construction supplied the committed layers, Step 5 submits them; skip this single-bookmark push. Otherwise, when starting from the default bookmark, first follow `branch-creation.md`. When no bookmark is present, use the verified feature ancestry and unused name resolved in Context.

## Message standards for every commit

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Read the full Go guide before composing. Resolve one verified history anchor appropriate to this task (the relevant base or established branch tip, not an assumed default) and read the full subjects and bodies of several commits. For example:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping and issue placement. Explicit project/user instructions and repository-local syntax established by the history win when they differ from Go. Apply compatible Go guidance to clarity, structure and explaining why. With no history, use the project/user instructions and Go guidance without inventing a local precedent. Reuse this procedure for stack layers, archival commits and PR text intended to supply a squash message.

Go source guidance, illustrative rather than a required repository template:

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
> - we do not use Signed-off-by lines. Don’t add them. Our Gerrit server & GitHub bots enforce CLA compliance instead.
> - similarly, we do not use Co-authored-by and Assisted-by lines. Don’t add them.
> - when referencing CLs, prefer saying “CL nnn” or using a go.dev/cl/nnn shortlink over a direct Gerrit URL or git hash, since that’s more future-proof.
> - when moving code between repos, include the CL, repository name, and git hash that it was moved from/to, so it is easier to trace history/blame.

Describe the group's actual work. When one Implementation Unit ID is already in hand and applies to the whole group, record that ID in the repository's style; do not hunt for a plan. Preserve other people's commits and their authorship. When including work that would otherwise lose human credit, copy verified author/trailer identities from the original commits or patch and credit those people in the repository's style. Never guess an email; name the person when only the name is known.

## Path-scoped commit and exact bookmark push

Group naturally distinct changes by whole file (2–3 groups at most; one is fine). Inspect each path, including new files, and honor `exclude:<paths>` throughout. Do not commit an entire working copy by default. For each group, use literal file arguments and the full dynamically composed message as one argv value:

```bash
jj commit -m "$message" -- 'file:"path/to/owned-file"' 'file:"path/to/other-owned-file"'
```

JJ leaves unselected changes in the new `@`. Verify the committed paths and description at `@-` and check that unselected work remains. Record the full committed tip. For a feature bookmark that is absent, use `jj bookmark create <branch> -r <verified-tip>`. If it exists, verify its old target and that the new tip descends from it before `jj bookmark move <branch> --from <verified-old-tip> --to <verified-tip>`. Do not move other bookmarks, or put an empty `@` or excluded work on the bookmark. If work is already committed, verify the intended exact feature tip and skip committing.

Apply the **Project publishing gate** to the exact tip. Recheck bookmark, remote repo, remote branch and expected existing head, PR identity and push authority. Stop on divergence or unknown authority. Then `jj git push --remote <head-remote> --bookmark <branch>`. If the exact verified feature tip is already pushed, do not push again.
