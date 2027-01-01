# Commit polish changes locally

Before composing each commit message, read the [Go Commit Message guide](https://go.dev/wiki/CommitMessage) and read several full descriptions from the verified feature tip or relevant base. Run JJ from the absolute workspace root resolved in `references/run.md`.

```bash
(cd "$workspace_root" && jj log --no-graph -r "::$history_head" -n 10 -T 'description ++ "\n"')
```

Apply explicit project and user instructions and repository-local conventions for prefixes, casing, and issue references. Where compatible, apply the guide's advice: keep the first line “as short as possible,” use a verb phrase that completes “this change modifies Go to ___,” and wrap the body to “~72 characters” when practical. Separate subject and body with a blank line and explain why the change was needed. Use the guide as guidance, without copying its example as a template. If there is no project history, use the explicit instructions and compatible Go guidance.

Inspect the working-copy diff and identify every file owned by this commit, including new files. If a file mixes this work with unrelated edits, separate the changes before committing or report the blocker. Pass exact workspace-relative file selectors and the composed full message as a single argument:

```bash
(cd "$workspace_root" && jj commit -m "$message" -- 'file:"path/to/first-file"' 'file:"path/to/second-file"')
```

Verify the description and committed files at `@-`, confirm unselected changes remain in `@`, and record the full commit ID. If a verified feature bookmark is part of the selected feature, confirm its tip and ancestry before moving it to the exact commit using `jj bookmark move <bookmark> --from <verified-old-tip> --to <verified-commit-id>`; stop if its tip moved unexpectedly or the move would include unrelated changes. Leave other bookmarks alone. The commit stays local.
