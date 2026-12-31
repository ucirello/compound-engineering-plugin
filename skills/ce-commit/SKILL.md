---
name: ce-commit
description: Create a local Jujutsu commit with a clear, value-communicating message. Use when the user asks to commit or save working-copy changes with a repo-appropriate message.
---

# Jujutsu Commit

Create well-crafted local commits from the current working copy. No push or PR — use `ce-commit-push-pr` for the full ship flow.

**Done when:** each logical change is committed with an explicit file list and an outcome-focused message, and only out-of-scope changes remain in the working copy. If there is nothing to commit in scope, report that and stop.

## Context

Use the absolute path from `jj workspace root` as the shell tool's working directory for every JJ command. Run each command separately. JJ snapshots eligible working-copy files as part of normal operation; there is no staging step. See the [JJ CLI reference](https://docs.jj-vcs.dev/latest/cli-reference/).

- Run `jj status` and `jj diff` to inspect the working copy; use status to check for newly added paths and conflicts. If there is no JJ workspace, stop.
- Inspect `@` and its parents with `jj log --no-graph -r '@ | parents(@)'` and check candidate bookmarks with `jj bookmark list`. Establish which local feature bookmark belongs to this work, if any, and where it points. Do not infer the active bookmark from an unrelated label on an ancestor.
- Check project instructions and remote tracking bookmarks for the default branch name. If needed, from that same absolute workspace root use `GIT_DIR=$(jj git root) gh repo view --json defaultBranchRef --jq '.defaultBranchRef.name'` (or set the equivalent process environment from `jj git root` in the tool). Use the bare branch name; protect `main` and `master` as well.

## Message composition

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before composing, read the full Go guide and compare several recent commit **subjects and bodies**. Resolve the relevant history head from the actual task and verified workspace ancestry (normally the parent of `@` on the target line of work). From the workspace's absolute root, run `jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"'` with the verified revision substituted. Look for prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Project instructions and repository-local syntax established from that history always win where they differ from Go guidance. Apply compatible Go guidance for clarity, quality, and structure. If there is no history, follow explicit project and user instructions along with the Go guidance; do not invent a local precedent.

The following Go source guidance illustrates the Go project's conventions and is subordinate to the target repository's runtime syntax:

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

Name the outcome in the subject. Explain motivation or trade-offs in the body when useful. If one implementation unit is already known, retain its U-ID where the repository's syntax permits it; do not search for a plan or infer a unit across changes. If carrying someone else's work that would otherwise land without credit, preserve genuine human authorship using the repository's conventions. Copy any recorded identity exactly; if no email is recorded, credit the person by name in the body. Do not add model or harness attribution.

## Workflow

1. **Select scope.** Honor `exclude:<paths>` and the caller's owned paths. Leave unrelated, ignored, or excluded files alone and report exclusions. If files clearly split into distinct concerns, make two or three logical commits at file granularity; if ambiguous, make one. Include both sides of an in-scope rename. If a file combines authorized and unrelated edits, or a rename crosses the scope boundary, stop for that file rather than committing it wholesale.
2. **Choose the bookmark.** Reuse a verified local feature bookmark at `@` or its direct parent when it belongs to this work. Otherwise choose an unused feature bookmark name from the change content, with a non-conflicting suffix if needed; create it at the first verified scoped commit. Never move the default or another task's bookmark. If an unrelated or protected bookmark already points at `@`, or a scoped commit would rewrite previously published work or affect unrelated descendants, stop before rewriting and report the blocker.
3. **Commit named files only.** Refresh status, diff, and bookmark positions immediately before each commit. Compare the current exact fileset's diff with the intended group; stop if concurrent changes, conflicts, or ambiguous ownership prevent an exact match. Record the pre-commit operation ID from `jj op log -n 1` and the current change ID for recovery. Pass the full composed message as one literal multiline argument and one exact fileset per file:

   ```text
   jj commit -m "<message composed from the standards above>" -- 'root-file:"path/to/first-file"' 'root-file:"path/to/second-file"'
   ```

   The quoting above is shell syntax; when passing an argument array, pass `root-file:"path/to/first-file"` as a single argument. Escape special characters in JJ string literals as needed. Never use a bare `jj commit`, a directory prefix, or a wildcard fileset. If a temporary message file is needed, keep it under the target workspace's `.tmp/`.
4. **Verify and anchor.** JJ keeps the selected files in the committed change and moves the remaining changes into the new `@`. Inspect the saved change by its recorded change ID with `jj diff --summary -r <change-id>` and verify the full description and resulting commit ID with `jj log --no-graph -r <change-id>`. Confirm with `jj status` and `jj diff` that the expected remainder is still in `@`. Create the chosen bookmark with `jj bookmark create <name> -r <verified-saved-commit>` if needed. If the verified feature bookmark is at the saved commit's parent, fast-forward it with `jj bookmark move <name> --from <verified-old-commit> --to <verified-saved-commit>`; never use a backward or sideways move. Check the bookmark after each group. If verification or bookmark placement fails, stop, preserve the state and report the saved change ID and operation ID. Inspect `jj op log` and `jj op show <operation-id>` before recovery; never roll back over unrelated or concurrent work, or blindly retry a commit that may already have succeeded.
5. **Report.** Give the saved commit IDs and subjects, the feature bookmark, and any paths left out.
