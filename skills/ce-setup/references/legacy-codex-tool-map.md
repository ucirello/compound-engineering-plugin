# Remove the retired Compound Codex tool map

The Bun-era `convert` / `install --to codex` path inserted a managed block into the global Codex instructions file:

`<!-- BEGIN COMPOUND CODEX TOOL MAP -->` … `<!-- END COMPOUND CODEX TOOL MAP -->`

in `${CODEX_HOME:-$HOME/.codex}/AGENTS.md`. That obsolete map told Codex to collapse subagent dispatch onto the main thread. OpenCode installation does not add it.

## Removal

For manual cleanup, tell the user to remove the managed block from that file: the line `<!-- BEGIN COMPOUND CODEX TOOL MAP -->` through the next line `<!-- END COMPOUND CODEX TOOL MAP -->`. An unmatched marker is insufficient evidence.

Leave the rest of the file untouched and do not add a replacement map. The setup skill reports the finding; it does not edit home-directory instructions.
