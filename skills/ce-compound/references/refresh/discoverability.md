# Discoverability check

After the report, apply the **Discoverability Check** section of `references/refresh-and-discoverability.md`. It defines what a reader must learn, the smallest addition and its tone, the consent step, and the `CONCEPTS.md` variant. Follow its interactive Full path in an interactive refresh, with these differences:

- **Instruction files:** look for the project's root agent-instruction surface, whatever this project uses (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or an equivalent). If there is none, skip the check.
- **Questions:** ask as `references/refresh/modes.md` describes under Blocking questions.
- **Non-interactive:** emit a "Discoverability recommendation" line in the report instead of editing instruction files. The scope of a non-interactive refresh is doc maintenance, not project config.
- **Late edit:** if this check edited an instruction file after Commit already ran, work from the absolute workspace root and verify the exact refresh revision and owned edit. Fold only that edit into the unpublished refresh with `jj squash --from @ --into <verified-refresh-revision> --use-destination-message -- <instruction-file>` when the file contains only this edit; use interactive selection for a mixed file. If already pushed, make a follow-up change covering only the edit, following the composition and path-selection instructions in `references/refresh/commit.md`, and update the verified bookmark and open PR through the authorized `ce-commit-push-pr` flow. If the user chose "don't commit", leave the edits uncommitted alongside the rest.
