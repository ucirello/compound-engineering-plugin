# Discoverability check

After the report, apply the **Discoverability Check** section of `references/refresh-and-discoverability.md`. It defines what a reader must learn, the smallest addition and its tone, the consent step, and the `CONCEPTS.md` variant. Follow its interactive Full path in an interactive refresh, with these differences:

- **Instruction files:** look for the project's root agent-instruction surface, whatever this project uses (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or an equivalent). If there is none, skip the check.
- **Questions:** ask as `references/refresh/modes.md` describes under Blocking questions.
- **Non-interactive:** emit a "Discoverability recommendation" line in the report instead of editing instruction files. The scope of a non-interactive refresh is doc maintenance, not project config.
- **Late edit:** if this check edited an instruction file after Commit already ran, fold only the discoverability edit into the verified unpublished refresh change (`jj squash --into <refresh-change> -- <instruction-path>`; use interactive selection if the file also contains unrelated edits). If the refresh was already pushed, add a separate scoped change that describes the discoverability edit using the composition instructions in `references/refresh/commit.md` and update the PR bookmark. If the user chose "don't commit", leave the edits uncommitted alongside the rest.
