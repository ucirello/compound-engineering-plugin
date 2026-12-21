# Session history

## Delegated Full: read the primary source before capture

The source ID in the handoff identifies the session that did the work. Use that source as the conversation for the solved-and-verified gate, classification, and draft. Verify the supplied workspace root with `jj workspace root`, run any further JJ commands from that absolute root, and inspect any existing learning path from the handoff before selecting a destination. Exclude only this delegated run's own session (read its exact `$OPENCODE_SESSION_ID` with shell); the parent's session must remain eligible even though it launched this run.

From the supplied workspace root, create a private run directory under its local `.tmp/` as in `references/research.md`. In the examples below, `$run_dir` is that absolute directory and `$source_id` is the exact ID from the handoff. Use `opencode session export "$source_id"` or the authenticated `opencode api get "/api/session/$source_id/message"` interface and redirect the response to a file in that directory. Apply the same local storage rule to errors and fallback files. Never inspect OpenCode's SQLite database or other internal storage.

Before opening the transcript, reduce the saved JSON mechanically in the shell. Confirm the response shape using keys/types only; an export uses a `messages` array with message `info` and `parts` (the API may wrap its message list). Preserve chronological user/assistant text parts, tool names and bounded result/error excerpts (up to 300 characters per result). Skip reasoning, metadata, raw tool inputs, file blobs and other part types. Write and read the reduced transcript from the run directory, in chunks if needed. An invalid, inaccessible, or empty primary source is a blocker: report it with `Documentation skipped` rather than inferring a verified lesson from the topic hint.

For the normal export shape, the shell can do this without printing the raw session:

```bash
(cd "$workspace_root" && opencode session export "$source_id") \
  > "$run_dir/source.json" 2> "$run_dir/export-error.txt" || exit 1
python3 - "$run_dir/source.json" > "$run_dir/source.txt" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    messages = json.load(source)["messages"]
if not isinstance(messages, list):
    raise SystemExit("Expected a message list")
text_parts = 0
for message in messages:
    role = message["info"]["role"]
    if role not in {"user", "assistant"}:
        continue
    for part in message["parts"]:
        if part["type"] == "text" and not part.get("synthetic") and not part.get("ignored"):
            text = part.get("text", "")
            if text.strip():
                print(f"{role}: {text}")
                text_parts += 1
        elif part["type"] == "tool":
            state = part.get("state", {})
            result = state.get("output") or state.get("error") or ""
            excerpt = " ".join(result[:300].split()) if isinstance(result, str) else ""
            print(f"tool: {part.get('tool', 'unknown')} — {excerpt}")
if not text_parts:
    raise SystemExit("Source session contains no usable conversation text")
PY
```

If the command fails, do not consume partial output. If using the authenticated message API instead, adapt only the response envelope after checking its shape. Use equivalent local processing if Python is unavailable.

## Full Phase 1: optional prior-session synthesis

After dispatching the Related Docs Finder, probe for related prior sessions while drafting. Use `opencode session list --format json` from the absolute workspace root, initially limiting to recent sessions within seven days unless the evidence spans longer. Use recorded workspace metadata when present to reject unrelated checkouts. Exclude the session executing capture; for delegated Full, the source already read above is primary evidence and need not be fetched twice.

Rank recent candidates by verified matching bookmark when recorded, then title/topic matches and recency. Derive 2–4 search terms from the one-sentence problem. Retain at most five candidates and escalate only for a verified matching bookmark or at least two topic-keyword matches. If none clears the bar, record `no relevant prior sessions` and continue. If discovery fails, report degraded session-history coverage and continue, using the primary evidence already read in a delegated run.

If relevant legacy session logs are available, the bundled mechanical readers under `scripts/session-history/` can supplement prior-session research: run `discover-sessions.sh` with the repo basename, day window, and `--cwd` absolute root, then pass candidates to `extract-metadata.py --cwd-filter <absolute-root> --keyword K1,K2,...`. Use the same relevance gate and shared five-session cap. Extract selected logs with `extract-skeleton.py` and, when useful, `extract-errors.py` into the local run directory. These readers do not read OpenCode sessions and cannot stand in for the primary source export.

For qualifying sessions, export by exact ID via the supported interface and reduce to scratch files as above. Dispatch one native generic subagent with the contents of `references/agents/session-historian.md`, the topic, the executing capture session ID, reduced paths and available metadata, and the run directory. Ask it to surface findings directly relevant to the problem only, under **What was tried before**, **What didn't work**, **Key decisions**, and **Related context**. Follow the delegation, model, and depth rules in `references/modes.md`. If synthesis cannot run, report that gap and continue; do not count it as completed.

The historian writes findings to `{run_dir}/session-history.md` and returns only its verified path. If the write fails, it returns the complete prose inline. Treat its findings as a Phase 1 input; proceed to form choice without an intervening question or summary.
