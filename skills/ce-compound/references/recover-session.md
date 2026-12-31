# Recover missing current-session evidence

Read `OPENCODE_SESSION_ID` in the shell. Use the source recovery procedure in `references/session-history.md` with that exact ID and the absolute current workspace. If an external source ID was supplied for delegated capture, use the supplied ID instead. Keep reduced evidence under workspace-local `.tmp/`; do not query OpenCode's database.

Recover only enough evidence to establish the result or explain the failure. If neither supported OpenCode interface can recover it, report the gap and omit unsupported claims. If the remaining evidence cannot establish that the lesson qualifies, end with `Documentation skipped` and give the reason. Retrying uses the same evidence session ID and retains any explicit `depth:` token.
