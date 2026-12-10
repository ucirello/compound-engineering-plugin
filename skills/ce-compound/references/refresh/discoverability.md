# Discoverability check

After the report, apply the **Discoverability Check** section of `references/refresh-and-discoverability.md`. It defines what a reader must learn, the smallest addition and its tone, the consent step, and the `CONCEPTS.md` variant. Follow its interactive Full path in an interactive refresh, with these differences:

- **Instruction files:** look for the project's root agent-instruction surface, whatever this project uses (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or an equivalent). If there is none, skip the check.
- **Questions:** ask as `references/refresh/modes.md` describes under Blocking questions.
- **Non-interactive:** emit a "Discoverability recommendation" line in the report instead of editing instruction files. The scope of a non-interactive refresh is doc maintenance, not project config.
- **Late edit:** if this check edited an instruction file after Commit ran, fold only that edit into the verified local unpublished change with `jj squash --into "$refresh_revision" -- "$instruction_path"` from the absolute workspace root, if the path has no unrelated edits. For an already-pushed branch, add a scoped follow-up commit that describes the discoverability edit, then push the verified bookmark so the PR includes it. Follow the complete Go-guide and repository-history procedure in `references/refresh/commit.md` before composing the follow-up. If the user chose "don't commit", leave the edits uncommitted alongside the rest.
