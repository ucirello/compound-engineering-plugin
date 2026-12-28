# Recover source-session evidence

For an interactive Full handoff, use the parent-supplied source ID. For compaction recovery in the source session itself, read `OPENCODE_SESSION_ID` in the shell. Do not replace a supplied source ID with the worker's ID. The worker's own transcript is excluded; the source transcript is required evidence.

From the absolute `jj workspace root`, save the supported OpenCode session export in private, ignored workspace-local scratch. Use the running session's supported server connection if required. A supported message API is also valid: use `opencode api get "/api/session/$source_session_id/message"`, page all source messages when paginated, and save the response(s) in the same scratch directory. Never read OpenCode's internal database or storage.

```bash
(
  umask 077
  cd "$workspace_root" || exit 1
  for path in .tmp .tmp/rocketclaw .tmp/rocketclaw/ce-compound; do
    [ ! -L "$path" ] || { printf 'Unsafe scratch directory: %s\n' "$path" >&2; exit 1; }
  done
  mkdir -p .tmp/rocketclaw/ce-compound || exit 1
  scratch=$(mktemp -d "$workspace_root/.tmp/rocketclaw/ce-compound/source-XXXXXX") || exit 1
  opencode session export --sanitize "$source_session_id" > "$scratch/source.json" || exit 1
  python3 "$SKILL_DIR/scripts/session-history/extract-opencode.py" \
    "$source_session_id" < "$scratch/source.json" > "$scratch/source.txt" || exit 1
  printf '%s\n' "$scratch/source.txt"
)
```

Read the reduced transcript in focused slices: visible message text, tool names and short results only. Inspect specific source message/tool results when a truncated excerpt omits necessary evidence. Do not copy secrets, reasoning parts, or full tool dumps. Use the source conversation to establish the problem, failed attempts, verification and durable lesson; distinguish any prior compounding from unrelated work.

If a handoff's source cannot be read through either supported route, return `Documentation skipped` with the access failure, before editing any project file. For in-session compaction recovery, an unlocated result or reason is unknown; continue only where the available evidence still establishes the verified solution, and mark the missing detail as not recovered.
