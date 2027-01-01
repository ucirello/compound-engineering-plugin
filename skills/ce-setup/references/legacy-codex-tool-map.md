# Diagnose the retired Codex tool map

The old Bun installer could insert a block in `${CODEX_HOME:-$HOME/.codex}/AGENTS.md`.
The first word of the marker is `COMPOUND`; the remaining words are `CODEX TOOL MAP`.
Require standalone HTML comment lines with `BEGIN` and `END` before those words.
The block affects older Codex setups and has no role in OpenCode's native delegation.

If the health check finds both markers in that order, report the global file and
the obsolete instruction it may contain. A user still maintaining their Codex
environment can remove the complete marked block and preserve the rest of that
file. RocketClaw setup does not edit the global file or a project `AGENTS.md` to
clean up these markers.
