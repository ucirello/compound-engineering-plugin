# Commit the scoped debug fix

Use this procedure for `mode:pipeline` and `mode:return-to-caller`. The interactive path delegates to the commit skill. Work from the verified absolute workspace root.

Read the full https://go.dev/wiki/CommitMessage guide. Anchor `jj log` on the verified pre-fix head for the target bookmark and read several complete descriptions, including bodies (for example, `jj log -r "ancestors($pre_fix_head)" --limit 8 --no-graph -T 'commit_id ++ "\n" ++ description ++ "\n\n"'`). Confirm the head and working-copy parent still match the pre-fix record before committing.

**Based on https://go.dev/wiki/CommitMessage and on past commit messages that you can see in `jj log`, compose commit messages adherent to the present standards.**

Compare the observed subject prefixes, case, tense, subject/body separation, wrapping and issue-reference placement. The repository's established syntax is authoritative; use the guide for missing guidance and honor applicable explicit user instructions. Preserve the purpose of the change, the confirmed cause, what the fix does, and any applicable issue link according to local practice. Keep CI repair and ordinary defect fixes recognizable in the repository's own vocabulary.

Subordinate source guidance from the Go guide:

> the name of the package affected by the change goes before the colon
>
> the part after the colon uses the verb tense + phrase that completes the blank in, “this change modifies Go to ____”
>
> the verb after the colon is lowercase
>
> there is no trailing period
>
> the text should be wrapped to ~72 characters (to appease git viewing tools, mainly), unless you really need longer lines (e.g. for ASCII art, tables, or long links).
>
> the Fixes line goes after the body with a blank newline separating the two.

Snapshot and inspect the fix-owned files immediately before committing. Commit only those exact files with `jj commit -m "$message" -- 'file:"path/to/file"' ...`, using one correctly escaped exact literal fileset per verified path. Never substitute an empty scope or include unauthorized user edits. Inspect the new commit (normally the single `@-`) by full ID and verify its parent, complete diff, and the retained unrelated working-copy edits. Advance only the intended feature or PR bookmark to that verified commit with `jj bookmark move "exact:$bookmark" --from "$pre_fix_head" --to "$fix_id"`, after confirming a forward move and its current target. Recheck the bookmark and return the actual full fix commit ID as `head_sha`. If a step fails, preserve the committed or uncommitted fix and report its actual state; do not advance a different bookmark or push an unverified revision.
