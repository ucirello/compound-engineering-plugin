---
name: ce-commit
description: Create local Jujutsu commits with clear, repository-appropriate messages. Use when the user asks to commit or save working-copy changes without pushing.
---

# Jujutsu Commit

Create well-crafted local commit(s) from the current working copy. No push or PR; use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and a message that states the outcome, and only unrelated or excluded changes remain uncommitted. **Stop when:** there are no in-scope changes to commit.

## Context and bookmark

Resolve `workspace_root` as the target JJ workspace's absolute root with `jj workspace root` from the target directory. Stop if it is not a JJ workspace. Run every subsequent JJ command with that root as its working directory. Run commands separately and interpret failures before proceeding. JJ snapshots the working copy and has no staging step.

1. Run `jj status` and `jj diff -r @` to inspect working-copy changes and the parent(s). Use status to account for new files as well as modifications and deletions. If everything is clean or excluded, report that and stop. Do not proceed through unresolved conflicts, a stale workspace, or ambiguous ownership.
2. Use `jj log -r '@ | parents(@)'` and `jj bookmark list --all-remotes` to identify the task bookmark on `@` or its parent, if any. Ground it in caller context and actual revision placement; JJ can have multiple bookmarks and does not have a checked-out branch. Resolve the default bookmark from repository instructions or verified remote metadata. Use `jj git remote list` to identify remotes; if the GitHub repository is verified and the default is still unknown, resolve the backend path with `jj git root` from the target workspace first. Only if that succeeds, run `gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` there with `GIT_DIR` set to that path (Bash: `(cd "$workspace_root" && GIT_DIR=$(jj git root) && GIT_DIR="$GIT_DIR" gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name')`). Compare bare local names; protect `main` and `master` as well. If the default remains unknown, do not advance an existing bookmark whose role is uncertain.
3. If there is no verified task bookmark, or the bookmark is a protected/default bookmark, create a fresh, non-conflicting feature bookmark on `@` (`jj bookmark create "<feature-bookmark>" -r @`) and verify it before committing. Derive its name from the change content and suffix it on collision. Do not move default, source, or unrelated bookmarks. If `@` already carries any bookmark that must remain unchanged, or the selected bookmark cannot safely advance, stop and report the blocker before rewriting `@`.

## Compose each message

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Before composing, read the full Go guide and the project's applicable commit instructions. Resolve and verify the task's history head: for ordinary working-copy edits, use the actual parent of `@`; for task-specific history, use the verified task line. Verify the revision resolves to the intended commit and record its commit ID. If there are multiple parents or candidate lines, identify the relevant line from task evidence rather than guessing or jumping to a default remote branch.

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Read several complete subjects and bodies (or all available if fewer), noting prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Explicit user instructions and repository-local standards take precedence; apply compatible Go guidance to make the message clear and useful. If no prior examples exist, use explicit instructions and compatible Go guidance without claiming a repository precedent.

**Go source guidance (illustrative; repository-local syntax wins):**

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

State what is now possible or fixed rather than listing files. Explain motivation or trade-offs when they are not obvious, and follow project rules for when a body is needed. Include a known Implementation Unit ID when it clearly applies to the whole commit, in a form compatible with the project; do not search for a plan or infer an ID. Preserve human credit for ported or applied work that would otherwise land without its authors' names. Copy recorded names and addresses accurately and use the project's form for human credit, including in prose if trailers are not used. If an address is missing, name the person in prose rather than guessing.

## Commit and confirm

1. Select only paths authorized by the request or caller and keep all `exclude:<paths>` paths out. If the changes clearly split into distinct concerns, make two or three commits at most, grouped at file level; if ambiguous, make one. Include both sides of a rename in the same group when both are authorized. If a file mixes unauthorized edits with the intended change, resolve ownership before committing the file; do not split it into hunks.
2. Immediately before committing each group, recheck `jj status`, the group diff, and the selected bookmark. Inspect any existing working-copy description: preserve its relevant content when it describes this group. If committing would overwrite a description that belongs to work staying uncommitted, or you cannot establish which work it describes, stop and resolve that before proceeding.
3. Run `jj commit` with the complete unmodified message as one argument and a nonempty list of explicit root-relative file matches. Use the shell tool's argument interface if available, or quote each argument for the active shell. Never run a bare commit or supply a broad matches-all expression.

   ```bash
   (cd "$workspace_root" && jj commit -m "<message composed from the standards above>" -- 'root-file:<owned-path-1>' 'root-file:<owned-path-2>')
   ```

4. Verify the resulting commit (`@-` immediately after this operation) with `jj diff --summary -r @-` and check `jj status` for residual work. A feature bookmark set on the old `@` follows that change as it becomes the commit; one on an earlier verified ancestor must be advanced explicitly with `jj bookmark set "<feature-bookmark>" -r "<verified-new-commit>"`. Verify the bookmark target after each group and stop on unexpected state; never force it. Check that the commit contains only the intended files and the excluded work remains outside it before continuing. Report commit IDs and subjects, noting excluded paths left uncommitted.
