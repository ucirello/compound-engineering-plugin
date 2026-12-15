---
name: ce-commit
description: Save local Jujutsu changes in logical commits with clear, repository-appropriate messages. Use when the user asks to commit or save working-copy changes.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working copy. No push, no PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, the feature bookmark points to the last commit, and `jj status` confirms that none of the committed changes remain in the working copy. **Stop when:** there are no changes to commit.

## Context

Resolve the target workspace's absolute root with `jj workspace root`. Set the shell tool's working directory to that root for every command below so paths are workspace-relative. Run JJ commands as separate calls. Interpret failures before continuing.

| Command | Purpose |
| --- | --- |
| `jj status` | Snapshot and inspect the working copy, parents, and conflicts. If outside a JJ workspace, stop. |
| `jj diff --summary` and `jj diff` | Identify changed paths and inspect the current change relative to its parent(s). |
| `jj log --no-graph -r '@ \| @-'` and `jj bookmark list --all` | Identify bookmarks on the working-copy change or its parents and check for name collisions. |
| `jj git remote list` | Identify the relevant remote, if any. |

Determine the default bookmark from repository instructions or verified remote metadata. For a GitHub remote, only query the intended repository: in the absolute workspace root, first verify that `jj git root` succeeds, then run `GIT_DIR=$(jj git root) gh repo view <verified-owner/repo> --json defaultBranchRef --jq '.defaultBranchRef.name'`. Use the bare default name when comparing local bookmarks. Treat `main` and `master` as protected too; if the default is unknown, do not move an existing bookmark whose role is uncertain.

## Message standards

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several recent **full subjects and bodies** in the relevant local history. Resolve the history head from the task and working-copy ancestry (normally the verified parent of `@` for a new local commit). For a merge, inspect the relevant parent histories. From the target workspace's absolute root, use `jj log --no-graph -r '::<verified-history-head> ~ root()' -n 10 -T 'description ++ "\n"'`, substituting the verified revision. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Keep this history sample separate from the diff that defines commit scope.

Repository-local syntax established by project instructions and recent history always wins where it differs from Go guidance. Honor explicit user instructions. Apply compatible Go guidance to clarity, brevity, and structure within the observed pattern. Without history, use explicit project/user instructions and Go guidance without inventing a local precedent.

Verbatim excerpts from https://go.dev/wiki/CommitMessage (source guidance; the example is not a mandatory repository template):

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

## Workflow

1. **Check scope** — inspect `jj status` and the diff, including newly snapshotted files. If there are no changes to commit, report that and stop. Honor `exclude:<paths>` throughout; leave those paths and all other unrelated work uncommitted and report the exclusions. Resolve uncertain ownership or conflicts affecting the selected paths before committing.
2. **Choose the feature bookmark** — reuse a verified task bookmark on `@` or its direct parent. Otherwise choose an unused feature bookmark name, using a non-conflicting suffix if needed. Choose a new bookmark when starting from the default bookmark on a parent, or when there is no existing task bookmark. If a default or unrelated bookmark points directly to `@`, stop before rewriting it and report the blocker.
3. **Group files** — if the selected files clearly split into distinct concerns, make separate commits (whole files only, 2–3 max). If ambiguous, make one commit. Include both old and new paths of a rename in the same group when both are selected; leave the rename uncommitted if only one side belongs in scope.
4. **Compose** — follow Message standards. State the outcome rather than listing files; explain motivation or trade-offs when they are not apparent from the subject. If a single plan Implementation Unit ID is already in hand and applies to the whole group, include it in the message using the repository's style. Do not search for a plan. Credit human contributors when their work would not otherwise land under their names. Follow the repository's attribution conventions; use the body if attribution trailers do not fit. Copy recorded identities exactly and never guess an email.
5. **Commit only the named files** — immediately before each commit, recheck `jj status`, the selected paths and the relevant bookmark targets. Pass the full composed message, including its line breaks, as one literal `-m` argument without shell expansion. Pass a separate exact-path fileset for each selected file, quoting and escaping for both the shell and JJ fileset syntax. For example:

   ```bash
   jj commit -m '<message composed from the standards above>' -- 'file:"file1"' 'file:"file2"'
   ```

   Never omit the filesets or use broad matches. JJ leaves the selected paths in the committed change and moves the rest into the new working-copy change. Verify the commit ID and its exact diff before continuing. Create the chosen new bookmark at that verified commit with `jj bookmark create <name> --revision <verified-commit>`. If the task bookmark was already on the committed change it stays there; otherwise advance only that bookmark from its verified preceding revision to the new commit. Use `jj bookmark move --from <verified-preceding-revision> --to <verified-commit> 'exact:<name>'` and verify the resulting target before continuing. If commit or bookmark state differs from what you verified, stop and report the partial result rather than rerunning the commit.
6. **Confirm** — run `jj status`, verify the feature bookmark points to the last commit, and report each commit ID and subject, along with any excluded or unrelated changes still in the working copy.
