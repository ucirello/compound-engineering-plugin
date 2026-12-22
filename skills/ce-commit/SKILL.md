---
name: ce-commit
description: Save a logical local JJ change with a clear, repository-appropriate description. Use when the user asks to commit or save working-copy changes.
---

# JJ Commit

Save logical local changes from the current workspace. For pushing or opening a PR, use `ce-commit-push-pr`.

1. Resolve the absolute target root with `jj workspace root`, then run commands with that root as their working directory. Inspect `jj status`, `jj diff --summary`, `jj diff`, and `jj log -r '@ | @-'` to understand pending changes and bookmarks. Stop if there are no changes to save. Report conflicts before saving them as completed work.
2. Verify the relevant trunk and any existing feature bookmark from repository instructions and `jj bookmark list --all-remotes`. If consulting the remote default through `gh`, use `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')`. Do not advance the default bookmark. If no suitable feature bookmark exists, select a meaningful unused name and place it on the saved revision. If the target or bookmark movement is ambiguous, preserve existing bookmarks and report it.
3. Partition clearly distinct concerns by file into at most two or three changes; otherwise save one. Only save named owned paths. Honor `exclude:<paths>` and report exclusions.

## Compose each description

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Read the full Go guide before composing. Resolve the actual history anchor for this task and read multiple recent subjects and bodies from the target root, for example `(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')`. Compare prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Explicit project and user instructions and the repository's observed syntax take precedence; use compatible Go guidance for clarity and structure. If there is no history, follow explicit project/user instructions and compatible Go guidance without inventing a precedent.

Go source guidance (illustrative, not a mandatory repository template):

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

State the outcome and explain motivation or trade-offs when useful. Include an already-known implementation unit ID if the change belongs to exactly one unit; do not hunt for a plan. Preserve accurate human authorship when carrying someone else's work, using the repository's established way of recording credit and exact known identities; never guess an email.

## Save and verify

Immediately before saving, recheck the pending set and bookmarks. From the absolute workspace root, run `jj commit -m "<message composed from the standards above>" -- <owned-paths>` with each owned path passed as an explicit literal fileset. JJ leaves remaining changes in the new working-copy change. Repeat for other groups after inspecting the remaining diff, and only move the verified feature bookmark to the intended completed revision. Use `jj status` and `jj log` to verify the saved paths, remaining work, and bookmark; report saved IDs and subjects.
