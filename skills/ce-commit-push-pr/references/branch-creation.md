# Feature bookmark creation from the default base

Work from the absolute workspace root per `references/context.md`. Record the local default bookmark, original working-copy change and actual base remote. Never move or publish the default bookmark.

1. Fetch `jj git fetch --remote <base-remote> --branch <base>` using the exact name. Verify `<base>@<base-remote>` resolves to a single commit. Preserve locally authored work; do not proceed if fetch leaves divergent, abandoned, or unresolved work.
2. Inspect `jj log -r '<verified-remote-base>..<verified-local-base>'` for local-only default commits. If present, show the commits and ask whether to carry them or leave them on the local default. Carry forward from the exact local tip; leave behind by basing only the task changes on the exact remote tip. Pipeline stops with the decision rather than guessing. If there are no local-only commits, use the verified remote base.
3. If the working change needs a different parent, verify it is owned, mutable and has no unrelated descendants or bookmarks that would move; inspect tracked, ignored and untracked files that could collide. Use `jj rebase -r @ -o <verified-base>` only when it is safe for the entire working change. If ownership, excluded edits, collisions or conflicts prevent a safe move, stop and report the affected paths; do not stash, overwrite or discard them. The publishing step creates the feature bookmark on the committed tip, leaving the default unchanged.

If fetch fails, use the verified local tip only when its identity and intended ancestry are clear, report that base freshness was not verified, and skip the unpushed-default comparison. This fallback does not waive push/PR verification. If the local tip is not provable, stop.
