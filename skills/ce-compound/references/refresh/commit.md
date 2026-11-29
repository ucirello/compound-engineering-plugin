# Committing the refresh

Skip if no files changed. Run repository commands from the absolute `jj workspace root`. Use `jj status`, `jj diff --summary`, and `jj log` to verify the current bookmark and base, including the parent when `@` is an empty working-copy change. Identify unrelated changes before committing. Include **only** files this refresh modified, including any `CODING_STANDARDS.md` it changed. Stop if unrelated edits are intermingled on an owned path and cannot be separated safely.

Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.

Before writing the description, read the full Go guide and compare several recent subjects **and bodies** from the verified relevant history head in the target workspace:

```bash
(cd "$workspace_root" && jj log --no-graph -r '::<verified-history-head>' -n 10 -T 'description ++ "\n"')
```

Check prefixes or package names, casing, verb tense, subject/body separation, wrapping, and issue-reference placement. Repository-local instructions and observed syntax win; use compatible Go guidance to improve clarity and structure. With no history, follow explicit project or user instructions and the Go guidance without inventing a precedent. Summarize what the refresh updated, consolidated, or removed. The body, and the PR body when there is one, lists each worth-based cut or Delete and each standards change with its quoted evidence.

Go source guidance (illustrative, subordinate to the repository pattern):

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

Non-interactive defaults: on the remote's verified default bookmark, create a bookmark named for what was refreshed (e.g., `docs/refresh-auth-learnings`), commit, and attempt a PR (if creation fails, report the bookmark name). On a feature bookmark, make a separate commit on that bookmark. On JJ failures, put the recommended commands in the report and continue.

Interactive: ask (per Blocking questions), with the recommended option first. On the default bookmark: new bookmark + commit + PR (recommended; name the bookmark) / commit directly to the current bookmark / don't commit. On a clean feature bookmark: commit to it (recommended) / separate bookmark / don't commit. On a dirty feature bookmark: commit only refresh paths / don't commit.

Use `jj commit -m "<message composed from the standards above>" -- <verified-owned-paths>` with an exact `root-file:` fileset per path, leaving unrelated changes in `@`. Verify the resulting commit's changed paths and use its verified ID as the target for `jj bookmark create` or for a forward `jj bookmark move` of the chosen existing bookmark; do not move an ambiguous or divergent bookmark. When the chosen route calls for a PR, use `jj git push --remote "<verified-remote>" --bookmark "<refresh-bookmark>"` (add `--allow-new` for a new remote bookmark), verify the pushed head, and run repository-scoped `gh` from the same absolute root with `GIT_DIR=$(jj git root)`, for example `(cd "$workspace_root" && GIT_DIR=$(jj git root) gh pr create --head "<verified-head>" --base "<verified-base>")`.

For a consented instruction-file edit after this step, include only that path. Fold it into the same unpublished refresh commit with `jj squash --from @ --into "<verified-refresh-commit>" --use-destination-message -- <exact-instruction-file-fileset>` if that is still the verified parent. Otherwise create a separately described, path-scoped follow-up using the same message guidance. If the refresh bookmark was already pushed, publish the follow-up to that verified bookmark so the open PR includes it. If the user chose not to commit, leave the edit uncommitted.
