# Pipeline-Mode Server Orchestration

Read and follow this file only when invoked with `mode:pipeline` (LFG or another automated runner). It overrides visibility prompts, free-port selection, and dev-server startup. It does not change browser-driver selection. In pipeline mode you run unattended — never block on a question.

The run's report, either the summary or the preflight blocker that stopped testing, is the last thing this skill writes. It ends this skill, not the turn. The caller runs in this same session, and its next step follows the report.

## 1. No visibility question

Unattended execution does not mean hidden execution. Do not ask a visibility question:

- When a host-native integrated browser is selected, keep its normal integrated surface visible and non-blocking so the user can watch progress without interrupting the run. Do not repeatedly steal focus.
- When the fallback `agent-browser` driver is selected, run it headless without passing `--headed`.

## 2. Claim a free port and start the server

Multiple agents may run on the same machine, so never assume the resolved port is free: `scripts/resolve-port.sh --free` in this skill's directory resolves the port and scans upward to the first port with no listener, printing it alone on stdout.

Run the whole thing as **one** OpenCode shell call with the absolute tested workspace root as its working directory. Shell variables do not survive separate calls, so port resolution, the free scan, and startup happen inside this block. Add the explicit port as a second argument when the user gave `--port N` or your in-context project instructions state the dev-server port.

```bash
SKILL_DIR="<absolute path of the directory containing the SKILL.md you just read>"
mkdir -p .tmp/rocketclaw/ce-test-browser || exit 1
RUN_DIR=$(mktemp -d "$PWD/.tmp/rocketclaw/ce-test-browser/run.XXXXXX") || exit 1
LOG="$RUN_DIR/dev-server.log"
PORT=$(bash "$SKILL_DIR/scripts/resolve-port.sh" --free) || exit 1
echo "Using dev server port: $PORT"
echo "Evidence directory: $RUN_DIR"

echo "Starting dev server on port ${PORT}..."
if [ -f "bin/dev" ]; then
  PORT="$PORT" bin/dev > "$LOG" 2>&1 &
elif [ -f "bin/rails" ]; then
  bin/rails server -p "$PORT" > "$LOG" 2>&1 &
elif [ -f "package.json" ]; then
  PORT="$PORT" npm run dev > "$LOG" 2>&1 &
else
  echo "No supported dev-server launch command found."
  exit 1
fi
server_pid=$!
for i in $(seq 1 30); do
  kill -0 "$server_pid" 2>/dev/null || break
  lsof -i ":${PORT}" -sTCP:LISTEN -t >/dev/null 2>&1 && break
  sleep 1
done
if ! kill -0 "$server_pid" 2>/dev/null || ! lsof -i ":${PORT}" -sTCP:LISTEN -t >/dev/null 2>&1; then
  echo "Server exited or did not start in 30s. Last output:"
  tail -20 "$LOG" 2>/dev/null
  exit 1
fi
```

The scan may land on a different port than the resolved one, and `$PORT` does not survive into later shell calls. Use the printed port in every browser navigation and the printed evidence directory for local screenshots. Check the startup log and the served root before trusting the listener: a concurrent launch can claim the port between the scan and startup. Report a preflight blocker if you cannot confirm the server belongs to this run. Continue with the main workflow's root check and then test each route.
